"""数据质量校验：映射覆盖率、未映射 ID 清单、区间与金额统计。

导出结束后把结果写入 ``data_quality.json``，让使用者能立刻判断
「这份数据能不能直接用」，而不是等到导入本地数据集才发现缺字段。
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Tuple

from . import config
from .transform import REC_TYPE_NAMES, Lookups, format_timestamp

#: 需要校验映射覆盖率的维度
DIMENSIONS = ("分类", "账户", "项目", "交易对象", "成员")


def _id_of(flow: Dict[str, Any], dimension: str) -> List[Any]:
    """返回某条流水在指定维度上的 ID（成员可能多个）。"""
    if dimension == "分类":
        return [flow.get("categoryId")]
    if dimension == "账户":
        return [flow.get("accountId")]
    if dimension == "项目":
        return [flow.get("projectId")]
    if dimension == "交易对象":
        return [flow.get("tradetgtId") or flow.get("targetId")]
    if dimension == "成员":
        return list(flow.get("memberIdList") or [])
    return []


def _is_empty(value: Any) -> bool:
    return value in (None, "", "null")


def _is_mapped(lookups: Lookups, dimension: str, book_id: Any, item_id: Any) -> bool:
    if dimension == "分类":
        return bool(lookups.category(book_id, item_id))
    if dimension == "账户":
        return bool(lookups.account_name(item_id))
    if dimension == "项目":
        return bool(lookups.project_name(book_id, item_id))
    if dimension == "交易对象":
        return bool(lookups.target_name(book_id, item_id))
    if dimension == "成员":
        return bool(lookups.member_name(book_id, item_id))
    return False


def build_quality_report(
    flows: List[Dict[str, Any]],
    lookups: Lookups,
    year_stats: Optional[List[Dict[str, Any]]] = None,
    tz_offset: float = config.DEFAULT_TZ_OFFSET,
) -> Dict[str, Any]:
    """生成数据质量报告。"""
    coverage: Dict[str, Any] = {}
    warnings: List[str] = []

    for dimension in DIMENSIONS:
        total = 0
        mapped = 0
        unmapped_counter: Counter = Counter()
        unmapped_samples: Dict[str, List[Any]] = defaultdict(list)

        for flow in flows:
            book_id = flow.get("_bkId") or flow.get("bkId")
            for item_id in _id_of(flow, dimension):
                if _is_empty(item_id):
                    continue
                total += 1
                if _is_mapped(lookups, dimension, book_id, item_id):
                    mapped += 1
                else:
                    key = f"{book_id}:{item_id}"
                    unmapped_counter[key] += 1
                    if len(unmapped_samples[key]) < 3:
                        unmapped_samples[key].append(flow.get("id"))

        unmapped = total - mapped
        coverage[dimension] = {
            "有ID的记录数": total,
            "已映射": mapped,
            "未映射": unmapped,
            "覆盖率": round(mapped / total, 4) if total else 1.0,
            "未映射ID": [
                {
                    "账本ID": key.split(":", 1)[0],
                    "ID": key.split(":", 1)[1],
                    "出现次数": count,
                    "示例流水ID": unmapped_samples[key],
                }
                for key, count in unmapped_counter.most_common()
            ],
        }
        if unmapped:
            warnings.append(
                f"{dimension}有 {unmapped} 处未映射到中文名"
                "（可能是已删除的历史数据，或转账/借贷的对手方账户），原始 ID 已保留。"
            )

    # 时间与金额概览
    timestamps = [f.get("bizTime") for f in flows if f.get("bizTime")]
    amount_by_type: Dict[str, Dict[str, Any]] = {}
    grouped: Dict[Any, List[int]] = defaultdict(list)
    for flow in flows:
        grouped[flow.get("recType")].append(flow.get("amount") or 0)
    for rec_type, amounts in grouped.items():
        name = REC_TYPE_NAMES.get(rec_type, f"未知({rec_type})")
        amount_by_type[str(rec_type)] = {
            "说明": name,
            "笔数": len(amounts),
            "合计(元)": round(sum(amounts) / config.AMOUNT_UNIT, 2),
        }

    # 年份抓取一致性
    year_check: List[Dict[str, Any]] = []
    for stat in year_stats or []:
        expected = stat.get("expected", 0)
        fetched = stat.get("fetched", 0)
        ok = expected == fetched
        year_check.append({**stat, "一致": ok})
        if not ok:
            warnings.append(
                f"账本 {stat.get('bookId')} {stat.get('year')} 年接口声明 {expected} 条，"
                f"实际抓取 {fetched} 条，请复查。"
            )

    return {
        "流水总数": len(flows),
        "时间范围": {
            "最早": format_timestamp(min(timestamps), tz_offset) if timestamps else "",
            "最晚": format_timestamp(max(timestamps), tz_offset) if timestamps else "",
        },
        "按收支类型统计": amount_by_type,
        "映射覆盖率": coverage,
        "年份抓取一致性": year_check,
        "提示": warnings,
    }


def summarize_coverage(report: Dict[str, Any]) -> List[Tuple[str, str]]:
    """把覆盖率压成便于命令行展示的 (维度, 文本) 列表。"""
    result = []
    for dimension, info in (report.get("映射覆盖率") or {}).items():
        text = "{}/{} ({:.2%})".format(
            info["已映射"], info["有ID的记录数"], info["覆盖率"]
        )
        result.append((dimension, text))
    return result
