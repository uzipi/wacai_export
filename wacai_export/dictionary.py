"""字段字典：所有输出文件的列含义、原始字段、类型编码与接口参数。

这里是「字段解释」的唯一数据源：程序运行时会把它渲染成
``FIELD_DICTIONARY.md`` 与 ``field_dictionary.csv`` 写入输出目录，
保证文档与实际导出内容不会脱节。
"""

from __future__ import annotations

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# flows.csv 列说明
# ---------------------------------------------------------------------------

#: 每项：列名 / 来源字段 / 数据类型 / 含义
FLOW_COLUMN_DOCS: List[Dict[str, str]] = [
    {"column": "账本ID", "source": "_bkId / bkId", "type": "整数", "meaning": "账本 ID，与 books.csv 的 ID 对应"},
    {"column": "账本名称", "source": "books.name", "type": "文本", "meaning": "账本中文名，如「家庭账本」"},
    {"column": "流水ID", "source": "id", "type": "整数", "meaning": "流水主键。导出时按 (账本ID, 流水ID) 去重"},
    {"column": "bizId", "source": "bizId", "type": "文本", "meaning": "业务 UUID，可作为跨系统唯一键"},
    {"column": "记账时间", "source": "bizTime", "type": "时间", "meaning": "本地时间（默认 UTC+8），格式 yyyy-MM-dd HH:mm:ss"},
    {"column": "时间戳(ms)", "source": "bizTime", "type": "整数", "meaning": "原始毫秒时间戳，便于精确排序与二次计算"},
    {"column": "收支类型", "source": "recType", "type": "整数", "meaning": "1=支出 2=收入 3=转账 4=借贷 5=收款/还款"},
    {"column": "收支类型说明", "source": "recType", "type": "文本", "meaning": "上一列的中文说明"},
    {"column": "记录子类型", "source": "recSubtype", "type": "整数", "meaning": "借贷与收款/还款的细分方向"},
    {"column": "子类型说明", "source": "recType + recSubtype", "type": "文本", "meaning": "4:1=借出 4:0=借入；5:1=还款 5:0=收款"},
    {"column": "金额(分)", "source": "amount", "type": "整数", "meaning": "接口原始金额，单位为分"},
    {"column": "金额(元)", "source": "amount / 100", "type": "数值", "meaning": "换算为元后的金额（恒为非负）"},
    {"column": "带符号金额(元)", "source": "amount + recType", "type": "数值", "meaning": "支出为负、收入为正；转账/借贷/收款还款为 0，可直接求和"},
    {"column": "币种代码", "source": "currencyShortName", "type": "文本", "meaning": "如 CNY"},
    {"column": "币种名称", "source": "currencyName", "type": "文本", "meaning": "如 人民币"},
    {"column": "币种符号", "source": "currencyFlag", "type": "文本", "meaning": "如 ¥"},
    {"column": "分类ID", "source": "categoryId", "type": "文本", "meaning": "末级分类 ID，与 categories.csv 对应"},
    {"column": "分类名称", "source": "categoryName / categories.name", "type": "文本", "meaning": "末级分类中文名，如「午餐」"},
    {"column": "一级分类ID", "source": "categories.parentId", "type": "文本", "meaning": "父分类 ID，如「餐饮」对应的 10"},
    {"column": "一级分类名称", "source": "categories.parentName", "type": "文本", "meaning": "父分类中文名"},
    {"column": "账户ID", "source": "accountId", "type": "文本", "meaning": "账户 ID，与 accounts.csv 对应"},
    {"column": "账户名称", "source": "accountName / accounts.name", "type": "文本", "meaning": "账户中文名；账户已被删除时为空"},
    {"column": "交易对象ID", "source": "tradetgtId / targetId", "type": "文本", "meaning": "商家或往来对象 ID"},
    {"column": "交易对象名称", "source": "tradetgtName / targetName / trade_targets.name", "type": "文本", "meaning": "商家或往来对象中文名"},
    {"column": "项目ID", "source": "projectId", "type": "文本", "meaning": "项目/标签 ID，与 projects.csv 对应"},
    {"column": "项目名称", "source": "projectName / projects.name", "type": "文本", "meaning": "项目中文名，如「日常」"},
    {"column": "成员ID列表", "source": "memberIdList", "type": "文本", "meaning": "成员 ID，逗号分隔"},
    {"column": "成员姓名", "source": "members[].name", "type": "文本", "meaning": "成员姓名，顿号分隔"},
    {"column": "备注", "source": "comment", "type": "文本", "meaning": "用户备注；原始换行已替换为句号"},
    {"column": "标签", "source": "tags[].name", "type": "文本", "meaning": "标签名，空格分隔，统一加 # 前缀"},
    {"column": "来源系统", "source": "sourceSystem", "type": "整数", "meaning": "数据来源编码，官方未公开含义；实际出现的取值见 mappings.csv 的「来源系统(sourceSystem)」"},
    {"column": "记录类型", "source": "type", "type": "文本", "meaning": "接口观测值（NOTMP、MP、family 等）；已知含义见 mappings.csv 的「记录类型(type)」"},
    {"column": "退款类型", "source": "refundType", "type": "文本", "meaning": "1 转为「是」，其余为「否」"},
    {"column": "报销状态", "source": "reimburse", "type": "文本", "meaning": "1 转为「是」，其余为「否」"},
    {"column": "结算状态", "source": "settleStatus", "type": "整数", "meaning": "原始值，未做映射"},
    {"column": "是否手工", "source": "isManual", "type": "文本", "meaning": "原始值，接口常返回空"},
    {"column": "附件数", "source": "attachments", "type": "整数", "meaning": "附件数量（图片凭证）"},
    {"column": "纬度", "source": "latitude", "type": "数值", "meaning": "GPS 纬度，0 表示未记录"},
    {"column": "经度", "source": "longitude", "type": "数值", "meaning": "GPS 经度，0 表示未记录"},
]

# ---------------------------------------------------------------------------
# flows_raw.json 关键字段
# ---------------------------------------------------------------------------

RAW_FIELD_DOCS: List[Dict[str, str]] = [
    {"column": "id", "source": "接口原字段", "type": "整数", "meaning": "流水主键"},
    {"column": "bizId", "source": "接口原字段", "type": "文本", "meaning": "业务 UUID"},
    {"column": "bkId / bookId", "source": "接口原字段", "type": "整数/文本", "meaning": "所属账本 ID"},
    {"column": "uid", "source": "接口原字段", "type": "整数", "meaning": "用户 ID"},
    {"column": "bizTime", "source": "接口原字段", "type": "整数", "meaning": "记账时间，毫秒时间戳"},
    {"column": "amount", "source": "接口原字段", "type": "整数", "meaning": "金额，单位分"},
    {"column": "targetAmount", "source": "接口原字段", "type": "整数", "meaning": "转入/对手方金额，单位分"},
    {"column": "recType / recSubtype", "source": "接口原字段", "type": "整数", "meaning": "收支类型与子类型"},
    {"column": "type", "source": "接口原字段", "type": "文本", "meaning": "记录类型，NOTMP/MP"},
    {"column": "categoryId / categoryName", "source": "接口原字段", "type": "文本", "meaning": "末级分类 ID 与中文名"},
    {"column": "accountId / accountName", "source": "接口原字段", "type": "文本", "meaning": "账户 ID 与中文名（名称常为空）"},
    {"column": "tradetgtId / tradetgtName", "source": "接口原字段", "type": "文本", "meaning": "交易对象 ID 与中文名"},
    {"column": "targetId / targetName / targetType", "source": "接口原字段", "type": "文本/整数", "meaning": "转账或借贷对手方信息"},
    {"column": "projectId / projectName", "source": "接口原字段", "type": "文本", "meaning": "项目 ID 与中文名"},
    {"column": "memberIdList / members", "source": "接口原字段", "type": "数组", "meaning": "成员 ID 列表与成员详情（含分摊金额）"},
    {"column": "tags", "source": "接口原字段", "type": "数组", "meaning": "标签数组，元素含 tagId 与 name"},
    {"column": "attachments", "source": "接口原字段", "type": "数组", "meaning": "附件数组"},
    {"column": "currency / currencyName / currencyShortName / currencyFlag", "source": "接口原字段", "type": "混合", "meaning": "币种编码、名称、缩写与符号"},
    {"column": "sourceSystem", "source": "接口原字段", "type": "整数", "meaning": "来源系统编码"},
    {"column": "flag / settleStatus / isManual", "source": "接口原字段", "type": "整数", "meaning": "状态类字段，含义未公开"},
    {"column": "reimburse / refundType", "source": "接口原字段", "type": "整数", "meaning": "报销状态与退款类型"},
    {"column": "transferId / mainFlowId / incomeOutgoId", "source": "接口原字段", "type": "文本", "meaning": "关联流水 ID，用于转账/退款串联"},
    {"column": "profitAmount / loanRepaymentDate", "source": "接口原字段", "type": "数值/时间", "meaning": "收益金额与还款日期"},
    {"column": "latitude / longitude", "source": "接口原字段", "type": "数值", "meaning": "GPS 坐标"},
    {"column": "operateAuth", "source": "接口原字段", "type": "对象", "meaning": "当前会话的编辑/删除权限"},
    {"column": "accountMoneyTypeId / targetMoneyTypeId", "source": "接口原字段", "type": "文本", "meaning": "账户与对手方的币种类型 ID"},
    {"column": "_bkId", "source": "程序附加", "type": "整数", "meaning": "抓取时使用的账本 ID（冗余字段，便于校验）"},
    {"column": "_year", "source": "程序附加", "type": "整数", "meaning": "该记录所属的抓取年份分段"},
]

# ---------------------------------------------------------------------------
# 流水接口请求参数
# ---------------------------------------------------------------------------

REQUEST_PARAM_DOCS: List[Dict[str, str]] = [
    {"column": "bkId", "source": "请求体", "type": "整数", "meaning": "账本 ID"},
    {"column": "startTime / endTime", "source": "请求体", "type": "整数", "meaning": "时间区间，毫秒时间戳，闭区间"},
    {"column": "pageSize / pageIndex", "source": "请求体", "type": "整数", "meaning": "分页大小与页码（从 1 开始）"},
    {"column": "queryFlowCount", "source": "请求体", "type": "布尔", "meaning": "是否返回区间总条数 flowCount"},
    {"column": "queryTagName", "source": "请求体", "type": "布尔", "meaning": "是否返回标签名称"},
    {"column": "recTypeList", "source": "请求体", "type": "数组", "meaning": "按收支类型筛选，null 表示全部"},
    {"column": "mainTypeIdList / subTypeIdList", "source": "请求体", "type": "数组", "meaning": "按一级/二级分类筛选"},
    {"column": "accountIdList / projectIdList / tradetgtIdList / memberIdList", "source": "请求体", "type": "数组", "meaning": "按账户/项目/交易对象/成员筛选"},
    {"column": "comment / amountStart / amountEnd / reimburseList", "source": "请求体", "type": "混合", "meaning": "备注关键字、金额区间、报销状态筛选"},
]

# ---------------------------------------------------------------------------
# 输出文件说明
# ---------------------------------------------------------------------------

FILE_DOCS: List[Dict[str, str]] = [
    {"column": "flows.csv", "source": "明细", "type": "CSV", "meaning": "一行一笔流水，含 ID 与中文解释、金额、时间。UTF-8 BOM，Excel 可直接打开"},
    {"column": "flows_raw.json", "source": "明细", "type": "JSON", "meaning": "接口原始流水对象数组，保留全部字段，供程序化处理"},
    {"column": "categories.csv", "source": "分类", "type": "CSV", "meaning": "分类树展开表：账本、分类ID、名称、父级、层级、收支方向"},
    {"column": "accounts.csv", "source": "维度", "type": "CSV", "meaning": "账户 ID、中文名、币种、分组、余额"},
    {"column": "books.csv", "source": "维度", "type": "CSV", "meaning": "账本 ID、UUID、名称、类型、创建时间"},
    {"column": "members.csv", "source": "维度", "type": "CSV", "meaning": "账本成员 ID 与姓名"},
    {"column": "projects.csv", "source": "维度", "type": "CSV", "meaning": "项目/标签 ID 与名称"},
    {"column": "trade_targets.csv", "source": "维度", "type": "CSV", "meaning": "交易对象（商家/往来对象）ID 与名称"},
    {"column": "mappings.csv", "source": "索引", "type": "CSV", "meaning": "所有维度的 ID→中文解释合并表，含类型编码表"},
    {"column": "data_quality.json", "source": "校验", "type": "JSON", "meaning": "映射覆盖率、未映射 ID 清单与出现次数、金额与时间范围统计"},
    {"column": "export_stats.json", "source": "校验", "type": "JSON", "meaning": "各账本各年份的接口声明条数、实际抓取条数与页数"},
    {"column": "index.json", "source": "索引", "type": "JSON", "meaning": "文件清单：行数、字节数、SHA256、用途说明、运行参数（token 已脱敏）"},
    {"column": "INDEX.md", "source": "索引", "type": "Markdown", "meaning": "人读版文件索引与常见用法示例"},
    {"column": "FIELD_DICTIONARY.md", "source": "文档", "type": "Markdown", "meaning": "字段解释：CSV 列、原始字段、类型编码、接口参数"},
    {"column": "field_dictionary.csv", "source": "文档", "type": "CSV", "meaning": "字段解释的机器可读版本"},
    {"column": "raw/", "source": "追溯", "type": "目录", "meaning": "每次接口调用的原始响应，可用 --no-raw 关闭"},
]

# ---------------------------------------------------------------------------
# 类型编码
# ---------------------------------------------------------------------------

TYPE_CODE_DOCS: List[Dict[str, str]] = [
    {"column": "recType=1", "source": "编码", "type": "整数", "meaning": "支出"},
    {"column": "recType=2", "source": "编码", "type": "整数", "meaning": "收入"},
    {"column": "recType=3", "source": "编码", "type": "整数", "meaning": "转账"},
    {"column": "recType=4", "source": "编码", "type": "整数", "meaning": "借贷（recSubtype=1 借出，0 借入）"},
    {"column": "recType=5", "source": "编码", "type": "整数", "meaning": "收款/还款（recSubtype=1 还款，0 收款）"},
    {"column": "type=NOTMP", "source": "编码", "type": "文本", "meaning": "普通记录（观测值）"},
    {"column": "type=MP", "source": "编码", "type": "文本", "meaning": "多人记录（观测值）"},
    {"column": "type / sourceSystem 其他取值", "source": "编码", "type": "混合", "meaning": "导出时会把实际出现的取值写入 mappings.csv；含义未公开的统一标注为「接口观测值」"},
]


# ---------------------------------------------------------------------------
# 渲染
# ---------------------------------------------------------------------------

FIELD_DICTIONARY_COLUMNS = ["文件/范围", "字段", "来源", "类型", "含义"]


def field_dictionary_rows() -> List[Dict[str, str]]:
    """返回字段字典的扁平行，用于写 field_dictionary.csv。"""
    rows: List[Dict[str, str]] = []

    def extend(scope: str, docs: List[Dict[str, str]]) -> None:
        for doc in docs:
            rows.append(
                {
                    "文件/范围": scope,
                    "字段": doc["column"],
                    "来源": doc["source"],
                    "类型": doc["type"],
                    "含义": doc["meaning"],
                }
            )

    extend("flows.csv", FLOW_COLUMN_DOCS)
    extend("flows_raw.json", RAW_FIELD_DOCS)
    extend("类型编码", TYPE_CODE_DOCS)
    extend("流水接口请求参数", REQUEST_PARAM_DOCS)
    extend("输出文件", FILE_DOCS)
    return rows


def _md_table(headers: List[str], rows: List[List[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        cells = [str(cell).replace("|", "\\|").replace("\n", " ") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def render_field_dictionary_md() -> str:
    """渲染 FIELD_DICTIONARY.md 内容。"""
    parts = [
        "# 字段字典",
        "",
        "本文件由 `wacai_export.dictionary` 自动生成，与导出内容保持一致。",
        "",
        "## 1. 输出文件一览",
        "",
        _md_table(
            ["文件", "类型", "说明"],
            [[d["column"], d["type"], d["meaning"]] for d in FILE_DOCS],
        ),
        "",
        "## 2. flows.csv 列说明",
        "",
        _md_table(
            ["列名", "来源字段", "类型", "含义"],
            [[d["column"], d["source"], d["type"], d["meaning"]] for d in FLOW_COLUMN_DOCS],
        ),
        "",
        "## 3. flows_raw.json 关键字段",
        "",
        _md_table(
            ["字段", "来源", "类型", "含义"],
            [[d["column"], d["source"], d["type"], d["meaning"]] for d in RAW_FIELD_DOCS],
        ),
        "",
        "## 4. 类型编码",
        "",
        _md_table(
            ["编码", "类型", "含义"],
            [[d["column"], d["type"], d["meaning"]] for d in TYPE_CODE_DOCS],
        ),
        "",
        "## 5. 流水接口请求参数",
        "",
        _md_table(
            ["参数", "位置", "类型", "含义"],
            [[d["column"], d["source"], d["type"], d["meaning"]] for d in REQUEST_PARAM_DOCS],
        ),
        "",
        "## 6. 约定",
        "",
        "- 时间统一按 `--tz-offset`（默认 UTC+8）转换，同时保留原始毫秒时间戳。",
        "- 金额原始单位为「分」，`金额(元) = 金额(分) / 100`。",
        "- 分类、成员、项目、交易对象的 ID 按账本隔离，跨账本可能重复。",
        "- 全量抓取按自然年分段，最终按 `(账本ID, 流水ID)` 去重并按时间升序排列。",
        "- 已被删除的历史账户，接口不再返回名称，`账户名称` 会留空，原始 `账户ID` 保留。",
        "",
    ]
    return "\n".join(parts)
