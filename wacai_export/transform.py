"""数据加工层：去重、扁平化、ID→中文映射。

输入是 :mod:`wacai_export.fetch` 返回的原始记录，输出是可直接落盘的
「行」结构（``dict``），由 :mod:`wacai_export.writers` 负责写文件。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

from . import config

# ---------------------------------------------------------------------------
# 编码表
# ---------------------------------------------------------------------------

#: recType → 中文。1/2/3/4/5 的含义来自前端 JS 的分支逻辑与实测数据
REC_TYPE_NAMES: Dict[int, str] = {
    1: "支出",
    2: "收入",
    3: "转账",
    4: "借贷",
    5: "收款/还款",
}

#: (recType, recSubtype) → 中文
SUB_TYPE_NAMES: Dict[Tuple[int, int], str] = {
    (4, 1): "借出",
    (4, 0): "借入",
    (5, 1): "还款",
    (5, 0): "收款",
}

#: 记录类型（type 字段）观测值
FLOW_TYPE_NAMES: Dict[str, str] = {
    "NOTMP": "普通",
    "MP": "多人",
}


# ---------------------------------------------------------------------------
# 维度数据容器
# ---------------------------------------------------------------------------


@dataclass
class Lookups:
    """所有 ID → 中文解释的查找表。

    ``categories`` / ``members`` / ``projects`` / ``targets`` 的键均为
    ``(账本ID, 物项ID)``，因为不同账本可能复用同一 ID。
    """

    books: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    accounts: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    categories: Dict[Tuple[str, str], Dict[str, Any]] = field(default_factory=dict)
    members: Dict[Tuple[str, str], Dict[str, Any]] = field(default_factory=dict)
    projects: Dict[Tuple[str, str], Dict[str, Any]] = field(default_factory=dict)
    targets: Dict[Tuple[str, str], Dict[str, Any]] = field(default_factory=dict)

    def book_name(self, book_id: Any) -> str:
        return (self.books.get(str(book_id)) or {}).get("name") or ""

    def account_name(self, account_id: Any) -> str:
        if account_id in (None, "", "null"):
            return ""
        return (self.accounts.get(str(account_id)) or {}).get("name") or ""

    def _scoped(self, table: Dict[Tuple[str, str], Dict[str, Any]], book_id: Any, item_id: Any) -> str:
        if item_id in (None, "", "null"):
            return ""
        return (table.get((str(book_id), str(item_id))) or {}).get("name") or ""

    def category(self, book_id: Any, category_id: Any) -> Dict[str, Any]:
        if category_id in (None, "", "null"):
            return {}
        return self.categories.get((str(book_id), str(category_id))) or {}

    def member_name(self, book_id: Any, member_id: Any) -> str:
        return self._scoped(self.members, book_id, member_id)

    def project_name(self, book_id: Any, project_id: Any) -> str:
        return self._scoped(self.projects, book_id, project_id)

    def target_name(self, book_id: Any, target_id: Any) -> str:
        return self._scoped(self.targets, book_id, target_id)


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def format_timestamp(ms: Any, tz_offset: float = config.DEFAULT_TZ_OFFSET) -> str:
    """毫秒时间戳 → 本地时间字符串；无法解析时原样返回。"""
    if ms in (None, "", 0):
        return ""
    try:
        tz = timezone(timedelta(hours=tz_offset))
        return datetime.fromtimestamp(int(ms) / 1000, tz=tz).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        return str(ms)


def signed_amount(flow: Dict[str, Any]) -> float:
    """带符号金额（元）：支出为负、收入为正，其余类型为 0。

    转账、借贷、收款/还款的金额方向由业务语义决定，混在同一个求和里
    会失真，因此统一置 0，需要时用「金额(元)」+「收支类型」自行计算。
    """
    amount = flow.get("amount") or 0
    rec_type = flow.get("recType")
    if rec_type == 1:
        return -abs(amount) / config.AMOUNT_UNIT
    if rec_type == 2:
        return abs(amount) / config.AMOUNT_UNIT
    return 0.0


def sub_type_name(flow: Dict[str, Any]) -> str:
    key = (flow.get("recType"), flow.get("recSubtype"))
    return SUB_TYPE_NAMES.get(key, "")


def dedupe_flows(flows: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """按 ``(账本ID, 流水ID)`` 去重并按记账时间升序排序。

    跨年份分段抓取时，边界处可能出现重复记录，因此必须去重。
    """
    seen = set()
    result: List[Dict[str, Any]] = []
    for flow in flows:
        key = (str(flow.get("_bkId") or flow.get("bkId")), str(flow.get("id")))
        if key in seen:
            continue
        seen.add(key)
        result.append(flow)
    result.sort(key=lambda item: (item.get("bizTime") or 0, item.get("id") or 0))
    return result


# ---------------------------------------------------------------------------
# 扁平化
# ---------------------------------------------------------------------------

#: flows.csv 的列顺序。顺序即阅读顺序：定位 → 时间 → 类型 → 金额 → 维度 → 备注
FLOW_COLUMNS: List[str] = [
    "账本ID",
    "账本名称",
    "流水ID",
    "bizId",
    "记账时间",
    "时间戳(ms)",
    "收支类型",
    "收支类型说明",
    "记录子类型",
    "子类型说明",
    "金额(分)",
    "金额(元)",
    "带符号金额(元)",
    "币种代码",
    "币种名称",
    "币种符号",
    "分类ID",
    "分类名称",
    "一级分类ID",
    "一级分类名称",
    "账户ID",
    "账户名称",
    "交易对象ID",
    "交易对象名称",
    "项目ID",
    "项目名称",
    "成员ID列表",
    "成员姓名",
    "备注",
    "标签",
    "来源系统",
    "记录类型",
    "退款类型",
    "报销状态",
    "结算状态",
    "是否手工",
    "附件数",
    "纬度",
    "经度",
]


def flatten_flow(
    flow: Dict[str, Any],
    lookups: Lookups,
    tz_offset: float = config.DEFAULT_TZ_OFFSET,
) -> Dict[str, Any]:
    """把一条原始流水转换成 flows.csv 的一行。"""
    book_id = flow.get("_bkId") or flow.get("bkId")
    category = lookups.category(book_id, flow.get("categoryId"))
    members = flow.get("members") or []
    tags = flow.get("tags") or []
    attachments = flow.get("attachments") or []
    rec_type = flow.get("recType")
    amount = flow.get("amount") or 0
    target_id = flow.get("tradetgtId") or flow.get("targetId")

    return {
        "账本ID": book_id,
        "账本名称": lookups.book_name(book_id) or flow.get("bookName") or "",
        "流水ID": flow.get("id"),
        "bizId": flow.get("bizId"),
        "记账时间": format_timestamp(flow.get("bizTime"), tz_offset),
        "时间戳(ms)": flow.get("bizTime"),
        "收支类型": rec_type,
        "收支类型说明": REC_TYPE_NAMES.get(rec_type, ""),
        "记录子类型": flow.get("recSubtype"),
        "子类型说明": sub_type_name(flow),
        "金额(分)": amount,
        "金额(元)": amount / config.AMOUNT_UNIT,
        "带符号金额(元)": signed_amount(flow),
        "币种代码": flow.get("currencyShortName"),
        "币种名称": flow.get("currencyName"),
        "币种符号": flow.get("currencyFlag"),
        "分类ID": flow.get("categoryId"),
        "分类名称": flow.get("categoryName") or category.get("name") or "",
        "一级分类ID": category.get("parentId") or "",
        "一级分类名称": category.get("parentName") or "",
        "账户ID": flow.get("accountId"),
        "账户名称": flow.get("accountName") or lookups.account_name(flow.get("accountId")),
        "交易对象ID": target_id,
        "交易对象名称": flow.get("tradetgtName")
        or flow.get("targetName")
        or lookups.target_name(book_id, target_id),
        "项目ID": flow.get("projectId"),
        "项目名称": flow.get("projectName") or lookups.project_name(book_id, flow.get("projectId")),
        "成员ID列表": ",".join(str(x) for x in (flow.get("memberIdList") or [])),
        "成员姓名": "、".join((x.get("name") or "") for x in members),
        "备注": (flow.get("comment") or "").replace("\n", "。"),
        "标签": " ".join("#" + (x.get("name") or "") for x in tags),
        "来源系统": flow.get("sourceSystem"),
        "记录类型": flow.get("type"),
        "退款类型": "是" if flow.get("refundType") == 1 else "否",
        "报销状态": "是" if flow.get("reimburse") == 1 else "否",
        "结算状态": flow.get("settleStatus"),
        "是否手工": flow.get("isManual"),
        "附件数": len(attachments),
        "纬度": flow.get("latitude"),
        "经度": flow.get("longitude"),
    }


# ---------------------------------------------------------------------------
# 映射表
# ---------------------------------------------------------------------------

MAPPING_COLUMNS: List[str] = [
    "映射类型",
    "账本ID",
    "ID",
    "中文名称",
    "父级ID",
    "父级名称",
    "说明",
]


def build_mapping_rows(
    lookups: Lookups, flows: Optional[List[Dict[str, Any]]] = None
) -> List[Dict[str, Any]]:
    """构建统一的 ID → 中文解释表（mappings.csv）。"""
    rows: List[Dict[str, Any]] = []

    def add(kind: str, book_id: Any, ident: Any, name: Any, parent_id: Any = "", parent_name: Any = "", note: Any = "") -> None:
        rows.append(
            {
                "映射类型": kind,
                "账本ID": "" if book_id in (None, "") else book_id,
                "ID": ident,
                "中文名称": name or "",
                "父级ID": parent_id or "",
                "父级名称": parent_name or "",
                "说明": note or "",
            }
        )

    for book_id, info in lookups.books.items():
        add("账本", "", book_id, info.get("name"), note=f"uuid={info.get('uuid')}")

    for account_id, info in lookups.accounts.items():
        note_parts = [p for p in [info.get("currency"), info.get("group")] if p]
        add("账户", "", account_id, info.get("name"), note=" / ".join(str(p) for p in note_parts))

    for (book_id, category_id), info in lookups.categories.items():
        add(
            "分类",
            book_id,
            category_id,
            info.get("name"),
            info.get("parentId"),
            info.get("parentName"),
            note=f"{info.get('direction', '')} 第{info.get('level', '')}级",
        )

    for kind, table in (
        ("成员", lookups.members),
        ("项目", lookups.projects),
        ("交易对象", lookups.targets),
    ):
        for (book_id, ident), info in table.items():
            add(kind, book_id, ident, info.get("name"))

    for code, name in REC_TYPE_NAMES.items():
        add("收支类型(recType)", "", code, name)
    for (rec_type, sub), name in SUB_TYPE_NAMES.items():
        add("记录子类型(recSubtype)", "", f"{rec_type}.{sub}", name, note=f"recType={rec_type}")
    for code, name in FLOW_TYPE_NAMES.items():
        add("记录类型(type)", "", code, name)

    # 把实际出现过的编码补进映射表，含义未公开的明确标注为「观测值」
    seen_types = set()
    seen_sources = set()
    for flow in flows or []:
        flow_type = flow.get("type")
        if flow_type and flow_type not in FLOW_TYPE_NAMES and flow_type not in seen_types:
            seen_types.add(flow_type)
            add("记录类型(type)", "", flow_type, "", note="接口观测值，含义未公开")
        source = flow.get("sourceSystem")
        if source is not None and source not in seen_sources:
            seen_sources.add(source)
            add(
                "来源系统(sourceSystem)",
                "",
                source,
                "",
                note="接口观测值，含义未公开",
            )

    for flow in flows or []:
        currency = flow.get("currency")
        if currency is None:
            continue
        if any(r["映射类型"] == "币种" and str(r["ID"]) == str(currency) for r in rows):
            continue
        add(
            "币种",
            "",
            currency,
            flow.get("currencyName"),
            note=f"{flow.get('currencyShortName') or ''} {flow.get('currencyFlag') or ''}".strip(),
        )

    return rows
