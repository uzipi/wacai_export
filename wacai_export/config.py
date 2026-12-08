"""默认配置与常量。

所有值都可以通过命令行参数覆盖，这里的值只是「开箱即用」的默认值。
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 站点相关
# ---------------------------------------------------------------------------

#: 挖财记账 PC 端 API 根路径
DEFAULT_BASE_URL = "https://jz.wacaijizhang.com/jz-pc"

#: 网页端页面地址（用于 Referer / Origin 头）
DEFAULT_PAGE_URL = "https://jz.wacaijizhang.com/jz-pc/flow"
DEFAULT_ORIGIN = "https://jz.wacaijizhang.com"

#: 读取 token 的环境变量名
TOKEN_ENV = "WACAI_TOKEN"

# ---------------------------------------------------------------------------
# 抓取行为
# ---------------------------------------------------------------------------

#: 单页流水条数。接口上限未公开，1000 为实测稳定值
DEFAULT_PAGE_SIZE = 1000

#: 探测起始年份。程序会逐年探测，只抓取 flowCount > 0 的年份
DEFAULT_START_YEAR = 2005

#: 单次请求超时（秒）
DEFAULT_TIMEOUT = 90

#: 最大尝试次数（含首次）。仅对可重试错误生效
DEFAULT_RETRIES = 4

#: 可重试的 HTTP 状态码
RETRYABLE_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})

#: 接口返回「服务异常」等文案时视为可重试
RETRYABLE_KEYWORDS = ("服务异常", "请稍后重试", "timeout", "temporarily")

#: 判定为鉴权失败的关键字（不重试，直接提示更换 token）
AUTH_KEYWORDS = ("未登录", "登录", "token", "鉴权", "权限", "unauthorized", "forbidden")

# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

#: 默认输出目录
DEFAULT_OUT_DIR = "output"

#: 时区偏移（小时）。挖财数据均为北京时间，固定 +8 即可
DEFAULT_TZ_OFFSET = 8.0

#: 金额单位换算：接口单位为「分」
AMOUNT_UNIT = 100

#: User-Agent，便于站点侧识别来源
USER_AGENT = "wacai-jz-export/1.0 (personal data export; stdlib only)"
