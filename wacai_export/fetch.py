"""数据抓取层：账本、账户、分类、成员、项目、交易对象与流水。

所有函数都只负责「取数」，不做任何字段加工，加工逻辑集中在
:mod:`wacai_export.transform`。这样便于单独测试与替换数据源。
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import config
from .api import WacaiClient

#: 允许写入原始响应的回调，签名 ``sink(name: str, payload: dict) -> None``
RawSink = Optional[Callable[[str, Dict[str, Any]], None]]

FLOW_LIST_PATH = "/api/v2/flow/list/web"
BOOK_PATH = "/api/v2/book/web/query"
CATEGORY_PATH = "/api/v2/category/web/query"
MEMBER_PATH = "/api/v2/book/member/web/query"
PROJECT_PATH = "/api/v2/project/web/query"
TARGET_PATH = "/api/v2/trade/target/web/query"
ACCOUNT_WEB_PATH = "/api/account/web/query"
ACCOUNT_INDEX_PATH = "/api/account/index"


def year_bounds(year: int, tz_offset: float) -> Tuple[int, int]:
    """返回某个自然年的 [起始毫秒, 结束毫秒] 闭区间。"""
    tz = timezone(timedelta(hours=tz_offset))
    start = int(datetime(year, 1, 1, tzinfo=tz).timestamp() * 1000)
    end = int(datetime(year, 12, 31, 23, 59, 59, tzinfo=tz).timestamp() * 1000)
    return start, end


def flow_query_body(bk_id: Any, start: int, end: int, page: int, page_size: int) -> Dict[str, Any]:
    """构造流水列表接口的请求体。

    字段含义见 docs/FIELD_DICTIONARY.md 的「接口请求参数」一节。
    ``queryFlowCount=True`` 用于拿到区间总数以便分页。
    """
    return {
        "bkId": bk_id,
        "startTime": start,
        "endTime": end,
        "queryFlowCount": True,
        "recTypeList": None,
        "mainTypeIdList": None,
        "subTypeIdList": None,
        "accountIdList": None,
        "projectIdList": None,
        "tradetgtIdList": None,
        "memberIdList": None,
        "reimburseList": None,
        "comment": None,
        "amountStart": None,
        "amountEnd": None,
        "pageSize": page_size,
        "pageIndex": page,
        "queryTagName": True,
    }


class Fetcher:
    """把接口响应整理成「原始记录列表」的数据抓取器。"""

    def __init__(
        self,
        client: WacaiClient,
        page_size: int = config.DEFAULT_PAGE_SIZE,
        tz_offset: float = config.DEFAULT_TZ_OFFSET,
        logger: Optional[Callable[[str], None]] = None,
        raw_sink: RawSink = None,
        request_interval: float = 0.05,
    ) -> None:
        self.client = client
        self.page_size = page_size
        self.tz_offset = tz_offset
        self._log = logger or (lambda _msg: None)
        self._raw_sink = raw_sink
        self.request_interval = request_interval

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    def _save_raw(self, name: str, payload: Dict[str, Any]) -> None:
        if self._raw_sink is not None:
            self._raw_sink(name, payload)

    def _pause(self) -> None:
        if self.request_interval > 0:
            time.sleep(self.request_interval)

    @staticmethod
    def _now_ms() -> int:
        return int(time.time() * 1000)

    # ------------------------------------------------------------------
    # 维度数据
    # ------------------------------------------------------------------

    def books(self) -> List[Dict[str, Any]]:
        """获取全部账本。"""
        payload = self.client.get(BOOK_PATH)
        self._save_raw("books.json", payload)
        result = []
        for book in (payload.get("data") or {}).get("books") or []:
            result.append(
                {
                    "id": book.get("id"),
                    "uuid": book.get("uuid"),
                    "name": book.get("name"),
                    "type": book.get("type"),
                    "currency": book.get("currency"),
                    "startDay": book.get("startDay"),
                    "createdTime": book.get("createdTime"),
                }
            )
        return result

    def accounts(self) -> Dict[str, Dict[str, Any]]:
        """获取账户映射，合并「记账可选账户」与「账户总表」两个来源。

        ``/api/account/web/query`` 只返回当前可记账账户；
        ``/api/account/index`` 返回账户树（含分组与余额），覆盖面更广。
        已删除的历史账户两个接口都不会返回，导出结果中名称会留空。
        """
        accounts: Dict[str, Dict[str, Any]] = {}

        web = self.client.get(ACCOUNT_WEB_PATH, params={"accountOption": 2})
        self._save_raw("accounts_web.json", web)
        for item in (web.get("data") or {}).get("accounts") or []:
            accounts[str(item.get("uuid"))] = {
                "name": item.get("name"),
                "currency": item.get("moneyTypeShortName"),
                "moneyTypeId": item.get("moneyTypeId"),
                "group": None,
                "balance": None,
                "source": "account/web/query",
            }

        index = self.client.post(
            ACCOUNT_INDEX_PATH,
            body={
                "timeZoneId": "Asia/Shanghai",
                "useCompleteSort": True,
                "localTime": self._now_ms(),
            },
        )
        self._save_raw("accounts_index.json", index)
        for group in (index.get("data") or {}).get("accountList") or []:
            for item in group.get("accountData") or []:
                key = str(item.get("uuid"))
                money = item.get("moneyType") or {}
                entry = accounts.get(key, {})
                accounts[key] = {
                    "name": entry.get("name") or item.get("name"),
                    "currency": entry.get("currency") or money.get("shortName"),
                    "moneyTypeId": entry.get("moneyTypeId") or money.get("moneyTypeId"),
                    "group": group.get("groupName"),
                    "balance": item.get("balanceMoney"),
                    "source": entry.get("source") or "account/index",
                }
        return accounts

    def categories(self, bk_id: Any) -> List[Dict[str, Any]]:
        """获取某账本的分类树，展开成「一行一个分类」。

        ``categoryType=2`` 为收入分类，``3`` 为支出分类；
        支出分类下带 ``outgoSubTypes`` 子分类。分类 ID 按账本隔离。
        """
        rows: List[Dict[str, Any]] = []
        for category_type, direction in ((2, "收入"), (3, "支出")):
            payload = self.client.get(
                CATEGORY_PATH, params={"bkId": bk_id, "categoryType": category_type}
            )
            self._save_raw(f"categories_{bk_id}_{category_type}.json", payload)
            for parent in (payload.get("data") or {}).get("bookCategories") or []:
                rows.append(
                    {
                        "bookId": bk_id,
                        "categoryId": parent.get("categoryId"),
                        "name": parent.get("name"),
                        "parentId": parent.get("parentId"),
                        "parentName": "",
                        "level": 1,
                        "direction": direction,
                        "categoryType": parent.get("categoryType"),
                    }
                )
                for sub in parent.get("outgoSubTypes") or []:
                    rows.append(
                        {
                            "bookId": bk_id,
                            "categoryId": sub.get("categoryId"),
                            "name": sub.get("name"),
                            "parentId": parent.get("categoryId"),
                            "parentName": parent.get("name"),
                            "level": 2,
                            "direction": direction,
                            "categoryType": sub.get("categoryType"),
                        }
                    )
            self._pause()
        return rows

    def _simple_map(
        self, path: str, bk_id: Any, list_key: str, raw_name: str
    ) -> Dict[str, Dict[str, Any]]:
        payload = self.client.get(path, params={"bkId": bk_id})
        self._save_raw(raw_name, payload)
        result: Dict[str, Dict[str, Any]] = {}
        for item in (payload.get("data") or {}).get(list_key) or []:
            result[str(item.get("uuid"))] = {"name": item.get("name")}
        self._pause()
        return result

    def members(self, bk_id: Any) -> Dict[str, Dict[str, Any]]:
        """获取账本成员（家庭成员/共同记账人）。"""
        return self._simple_map(
            MEMBER_PATH, bk_id, "bookMembers", f"members_{bk_id}.json"
        )

    def projects(self, bk_id: Any) -> Dict[str, Dict[str, Any]]:
        """获取项目/标签。"""
        return self._simple_map(
            PROJECT_PATH, bk_id, "bookProjects", f"projects_{bk_id}.json"
        )

    def targets(self, bk_id: Any) -> Dict[str, Dict[str, Any]]:
        """获取交易对象（商家/往来对象）。"""
        return self._simple_map(
            TARGET_PATH, bk_id, "bookTradeTargets", f"trade_targets_{bk_id}.json"
        )

    # ------------------------------------------------------------------
    # 流水
    # ------------------------------------------------------------------

    def probe_year(self, bk_id: Any, year: int) -> int:
        """返回某账本某自然年的流水条数（0 表示无数据）。"""
        start, end = year_bounds(year, self.tz_offset)
        payload = self.client.post(
            FLOW_LIST_PATH,
            params={"noStoreTimeStamp": self._now_ms()},
            body=flow_query_body(bk_id, start, end, 1, 1),
        )
        return int((payload.get("data") or {}).get("flowCount") or 0)

    def flows(self, bk_id: Any, year: int, expected: int) -> Tuple[List[Dict[str, Any]], int]:
        """抓取某账本某自然年的全部流水。

        Returns
        -------
        (flows, pages)
            ``flows`` 为原始流水对象列表（附加 ``_bkId`` / ``_year``），
            ``pages`` 为实际请求的页数。
        """
        start, end = year_bounds(year, self.tz_offset)
        collected: List[Dict[str, Any]] = []
        pages = 0
        page = 1
        total_pages = max(1, (expected + self.page_size - 1) // self.page_size)

        while page <= total_pages:
            payload = self.client.post(
                FLOW_LIST_PATH,
                params={"noStoreTimeStamp": self._now_ms()},
                body=flow_query_body(bk_id, start, end, page, self.page_size),
            )
            pages += 1
            self._save_raw(f"flows_{bk_id}_{year}_p{page}.json", payload)

            batch_count = 0
            for day in (payload.get("data") or {}).get("dailyItems") or []:
                for flow in day.get("flowList") or []:
                    item = dict(flow)
                    item["_bkId"] = bk_id
                    item["_year"] = year
                    collected.append(item)
                    batch_count += 1

            if batch_count == 0:
                break
            page += 1
            if page <= total_pages:
                self._pause()

        return collected, pages
