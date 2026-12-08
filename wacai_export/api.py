"""HTTP 客户端：封装 gzip 压缩、鉴权头、错误分类与自动重试。

设计要点
--------
1. **必须启用 gzip**：实测未压缩时 1000 条流水约 1.2 MB、传输 30 秒以上；
   启用 gzip 后约 100 KB、6 秒内完成，整体提速约 5 倍。
2. **只对可重试错误退避重试**：网络异常、429/5xx、接口「服务异常」会重试；
   鉴权失败立即抛出并提示更换 token，避免无意义等待。
3. **凭据不落盘、不打印**：日志与异常信息中的 token 一律脱敏。
"""

from __future__ import annotations

import gzip
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from typing import Any, Callable, Dict, Optional

from . import config


class ApiError(RuntimeError):
    """接口调用失败（已耗尽重试次数，或属于不可重试错误）。"""


class RetryableError(ApiError):
    """可重试的临时错误（服务端繁忙、限流等）。"""


class AuthError(ApiError):
    """鉴权失败：token 缺失、过期或被服务端拒绝。不重试。"""


def redact(text: str, token: str) -> str:
    """把 token 从任意文本中抹掉，避免异常信息泄露凭据。"""
    if token and token in text:
        return text.replace(token, "***")
    return text


class WacaiClient:
    """挖财 PC 端接口的最小客户端。

    Parameters
    ----------
    token:
        已登录会话的 ``x-access-token``。
    base_url:
        API 根路径，默认 :data:`config.DEFAULT_BASE_URL`。
    timeout:
        单次请求超时（秒）。
    retries:
        最大尝试次数（含首次）。
    logger:
        可选的日志函数，签名为 ``logger(str)``。
    """

    def __init__(
        self,
        token: str,
        base_url: str = config.DEFAULT_BASE_URL,
        timeout: int = config.DEFAULT_TIMEOUT,
        retries: int = config.DEFAULT_RETRIES,
        logger: Optional[Callable[[str], None]] = None,
    ) -> None:
        if not token or not token.strip():
            raise AuthError(
                "缺少 x-access-token。请通过 --token 或环境变量 "
                f"{config.TOKEN_ENV} 提供；获取方式见 docs/HOW_TO_GET_TOKEN.md"
            )
        self._token = token.strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = max(1, int(retries))
        self._log = logger or (lambda _msg: None)
        self.request_count = 0

    # ------------------------------------------------------------------
    # 对外方法
    # ------------------------------------------------------------------

    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """发起 GET 请求并返回解析后的 JSON。"""
        return self.request("GET", path, params=params)

    def post(
        self,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """发起 POST 请求（JSON body）并返回解析后的 JSON。"""
        return self.request("POST", path, params=params, body=body)

    def request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        body: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """执行请求；可重试错误按 1/2/4 秒退避，最终抛出 :class:`ApiError`。"""
        url = self.base_url + path
        if params:
            url += "?" + urllib.parse.urlencode(params)

        payload_bytes = None
        if body is not None:
            payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")

        last_error = "未知错误"
        for attempt in range(1, self.retries + 1):
            self.request_count += 1
            try:
                request = urllib.request.Request(
                    url, data=payload_bytes, headers=self._headers(), method=method
                )
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    raw = self._read_body(response)
                data = json.loads(raw.decode("utf-8"))
                self._check_payload(data)
                return data
            except AuthError:
                raise
            except RetryableError as exc:
                last_error = redact(str(exc), self._token)
            except urllib.error.HTTPError as exc:
                detail = self._safe_error_body(exc)
                last_error = f"HTTP {exc.code}: {detail}"
                if exc.code in (401, 403):
                    raise AuthError(
                        f"鉴权失败（HTTP {exc.code}）。token 可能已过期，"
                        "请重新登录网页端并复制新的 x-access-token。"
                        f"响应：{redact(detail, self._token)}"
                    ) from None
                if exc.code not in config.RETRYABLE_STATUS:
                    raise ApiError(
                        f"接口调用失败（不可重试）: {method} {path} -> {last_error}"
                    ) from None
            except ApiError:
                raise
            except Exception as exc:  # noqa: BLE001 网络/解析等瞬时错误统一重试
                last_error = redact(repr(exc), self._token)

            if attempt < self.retries:
                delay = 2 ** (attempt - 1)
                self._log(f"  第 {attempt} 次尝试失败，{delay}s 后重试：{last_error}")
                time.sleep(delay)

        raise ApiError(
            f"接口调用失败（已重试 {self.retries} 次）: {method} {path} -> {last_error}"
        )

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _headers(self) -> Dict[str, str]:
        return {
            "accept": "application/json, text/plain, */*",
            "accept-encoding": "gzip, deflate",
            "content-type": "application/json",
            "x-access-token": self._token,
            "x-requested-with": "XMLHttpRequest",
            "origin": config.DEFAULT_ORIGIN,
            "referer": config.DEFAULT_PAGE_URL,
            "user-agent": config.USER_AGENT,
        }

    @staticmethod
    def _read_body(response: Any) -> bytes:
        raw = response.read()
        encoding = (response.headers.get("Content-Encoding") or "").lower()
        if "gzip" in encoding:
            return gzip.decompress(raw)
        if "deflate" in encoding:
            return zlib.decompress(raw)
        return raw

    def _check_payload(self, data: Any) -> None:
        """校验业务返回码；``code == 0`` 视为成功。"""
        if not isinstance(data, dict):
            raise ApiError("响应不是 JSON 对象")
        code = data.get("code")
        if code == 0:
            return
        message = str(data.get("error") or data.get("msg") or "")
        lowered = message.lower()
        if any(key in lowered for key in config.AUTH_KEYWORDS):
            raise AuthError(
                "鉴权失败：服务端返回「{}」。token 可能已过期，请重新获取。".format(
                    redact(message, self._token)
                )
            )
        if any(key in lowered for key in config.RETRYABLE_KEYWORDS):
            raise RetryableError(f"服务端临时错误: {message}")
        raise ApiError(f"接口返回错误 code={code}: {redact(message, self._token)}")

    def _safe_error_body(self, exc: urllib.error.HTTPError) -> str:
        try:
            raw = exc.read()[:500]
        except Exception:  # noqa: BLE001
            return "<无法读取响应体>"
        return raw.decode("utf-8", errors="replace")
