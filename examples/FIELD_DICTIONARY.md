# 字段字典

本文件由 `wacai_export.dictionary` 自动生成，与导出内容保持一致。

## 1. 输出文件一览

| 文件 | 类型 | 说明 |
| --- | --- | --- |
| flows.csv | CSV | 一行一笔流水，含 ID 与中文解释、金额、时间。UTF-8 BOM，Excel 可直接打开 |
| flows_raw.json | JSON | 接口原始流水对象数组，保留全部字段，供程序化处理 |
| categories.csv | CSV | 分类树展开表：账本、分类ID、名称、父级、层级、收支方向 |
| accounts.csv | CSV | 账户 ID、中文名、币种、分组、余额 |
| books.csv | CSV | 账本 ID、UUID、名称、类型、创建时间 |
| members.csv | CSV | 账本成员 ID 与姓名 |
| projects.csv | CSV | 项目/标签 ID 与名称 |
| trade_targets.csv | CSV | 交易对象（商家/往来对象）ID 与名称 |
| mappings.csv | CSV | 所有维度的 ID→中文解释合并表，含类型编码表 |
| data_quality.json | JSON | 映射覆盖率、未映射 ID 清单与出现次数、金额与时间范围统计 |
| export_stats.json | JSON | 各账本各年份的接口声明条数、实际抓取条数与页数 |
| index.json | JSON | 文件清单：行数、字节数、SHA256、用途说明、运行参数（token 已脱敏） |
| INDEX.md | Markdown | 人读版文件索引与常见用法示例 |
| FIELD_DICTIONARY.md | Markdown | 字段解释：CSV 列、原始字段、类型编码、接口参数 |
| field_dictionary.csv | CSV | 字段解释的机器可读版本 |
| raw/ | 目录 | 每次接口调用的原始响应，可用 --no-raw 关闭 |

## 2. flows.csv 列说明

| 列名 | 来源字段 | 类型 | 含义 |
| --- | --- | --- | --- |
| 账本ID | _bkId / bkId | 整数 | 账本 ID，与 books.csv 的 ID 对应 |
| 账本名称 | books.name | 文本 | 账本中文名，如「家庭账本」 |
| 流水ID | id | 整数 | 流水主键。导出时按 (账本ID, 流水ID) 去重 |
| bizId | bizId | 文本 | 业务 UUID，可作为跨系统唯一键 |
| 记账时间 | bizTime | 时间 | 本地时间（默认 UTC+8），格式 yyyy-MM-dd HH:mm:ss |
| 时间戳(ms) | bizTime | 整数 | 原始毫秒时间戳，便于精确排序与二次计算 |
| 收支类型 | recType | 整数 | 1=支出 2=收入 3=转账 4=借贷 5=收款/还款 |
| 收支类型说明 | recType | 文本 | 上一列的中文说明 |
| 记录子类型 | recSubtype | 整数 | 借贷与收款/还款的细分方向 |
| 子类型说明 | recType + recSubtype | 文本 | 4:1=借出 4:0=借入；5:1=还款 5:0=收款 |
| 金额(分) | amount | 整数 | 接口原始金额，单位为分 |
| 金额(元) | amount / 100 | 数值 | 换算为元后的金额（恒为非负） |
| 带符号金额(元) | amount + recType | 数值 | 支出为负、收入为正；转账/借贷/收款还款为 0，可直接求和 |
| 币种代码 | currencyShortName | 文本 | 如 CNY |
| 币种名称 | currencyName | 文本 | 如 人民币 |
| 币种符号 | currencyFlag | 文本 | 如 ¥ |
| 分类ID | categoryId | 文本 | 末级分类 ID，与 categories.csv 对应 |
| 分类名称 | categoryName / categories.name | 文本 | 末级分类中文名，如「午餐」 |
| 一级分类ID | categories.parentId | 文本 | 父分类 ID，如「餐饮」对应的 10 |
| 一级分类名称 | categories.parentName | 文本 | 父分类中文名 |
| 账户ID | accountId | 文本 | 账户 ID，与 accounts.csv 对应 |
| 账户名称 | accountName / accounts.name | 文本 | 账户中文名；账户已被删除时为空 |
| 交易对象ID | tradetgtId / targetId | 文本 | 商家或往来对象 ID |
| 交易对象名称 | tradetgtName / targetName / trade_targets.name | 文本 | 商家或往来对象中文名 |
| 项目ID | projectId | 文本 | 项目/标签 ID，与 projects.csv 对应 |
| 项目名称 | projectName / projects.name | 文本 | 项目中文名，如「日常」 |
| 成员ID列表 | memberIdList | 文本 | 成员 ID，逗号分隔 |
| 成员姓名 | members[].name | 文本 | 成员姓名，顿号分隔 |
| 备注 | comment | 文本 | 用户备注；原始换行已替换为句号 |
| 标签 | tags[].name | 文本 | 标签名，空格分隔，统一加 # 前缀 |
| 来源系统 | sourceSystem | 整数 | 数据来源编码，官方未公开含义；实际出现的取值见 mappings.csv 的「来源系统(sourceSystem)」 |
| 记录类型 | type | 文本 | 接口观测值（NOTMP、MP、family 等）；已知含义见 mappings.csv 的「记录类型(type)」 |
| 退款类型 | refundType | 文本 | 1 转为「是」，其余为「否」 |
| 报销状态 | reimburse | 文本 | 1 转为「是」，其余为「否」 |
| 结算状态 | settleStatus | 整数 | 原始值，未做映射 |
| 是否手工 | isManual | 文本 | 原始值，接口常返回空 |
| 附件数 | attachments | 整数 | 附件数量（图片凭证） |
| 纬度 | latitude | 数值 | GPS 纬度，0 表示未记录 |
| 经度 | longitude | 数值 | GPS 经度，0 表示未记录 |

## 3. flows_raw.json 关键字段

| 字段 | 来源 | 类型 | 含义 |
| --- | --- | --- | --- |
| id | 接口原字段 | 整数 | 流水主键 |
| bizId | 接口原字段 | 文本 | 业务 UUID |
| bkId / bookId | 接口原字段 | 整数/文本 | 所属账本 ID |
| uid | 接口原字段 | 整数 | 用户 ID |
| bizTime | 接口原字段 | 整数 | 记账时间，毫秒时间戳 |
| amount | 接口原字段 | 整数 | 金额，单位分 |
| targetAmount | 接口原字段 | 整数 | 转入/对手方金额，单位分 |
| recType / recSubtype | 接口原字段 | 整数 | 收支类型与子类型 |
| type | 接口原字段 | 文本 | 记录类型，NOTMP/MP |
| categoryId / categoryName | 接口原字段 | 文本 | 末级分类 ID 与中文名 |
| accountId / accountName | 接口原字段 | 文本 | 账户 ID 与中文名（名称常为空） |
| tradetgtId / tradetgtName | 接口原字段 | 文本 | 交易对象 ID 与中文名 |
| targetId / targetName / targetType | 接口原字段 | 文本/整数 | 转账或借贷对手方信息 |
| projectId / projectName | 接口原字段 | 文本 | 项目 ID 与中文名 |
| memberIdList / members | 接口原字段 | 数组 | 成员 ID 列表与成员详情（含分摊金额） |
| tags | 接口原字段 | 数组 | 标签数组，元素含 tagId 与 name |
| attachments | 接口原字段 | 数组 | 附件数组 |
| currency / currencyName / currencyShortName / currencyFlag | 接口原字段 | 混合 | 币种编码、名称、缩写与符号 |
| sourceSystem | 接口原字段 | 整数 | 来源系统编码 |
| flag / settleStatus / isManual | 接口原字段 | 整数 | 状态类字段，含义未公开 |
| reimburse / refundType | 接口原字段 | 整数 | 报销状态与退款类型 |
| transferId / mainFlowId / incomeOutgoId | 接口原字段 | 文本 | 关联流水 ID，用于转账/退款串联 |
| profitAmount / loanRepaymentDate | 接口原字段 | 数值/时间 | 收益金额与还款日期 |
| latitude / longitude | 接口原字段 | 数值 | GPS 坐标 |
| operateAuth | 接口原字段 | 对象 | 当前会话的编辑/删除权限 |
| accountMoneyTypeId / targetMoneyTypeId | 接口原字段 | 文本 | 账户与对手方的币种类型 ID |
| _bkId | 程序附加 | 整数 | 抓取时使用的账本 ID（冗余字段，便于校验） |
| _year | 程序附加 | 整数 | 该记录所属的抓取年份分段 |

## 4. 类型编码

| 编码 | 类型 | 含义 |
| --- | --- | --- |
| recType=1 | 整数 | 支出 |
| recType=2 | 整数 | 收入 |
| recType=3 | 整数 | 转账 |
| recType=4 | 整数 | 借贷（recSubtype=1 借出，0 借入） |
| recType=5 | 整数 | 收款/还款（recSubtype=1 还款，0 收款） |
| type=NOTMP | 文本 | 普通记录（观测值） |
| type=MP | 文本 | 多人记录（观测值） |
| type / sourceSystem 其他取值 | 混合 | 导出时会把实际出现的取值写入 mappings.csv；含义未公开的统一标注为「接口观测值」 |

## 5. 流水接口请求参数

| 参数 | 位置 | 类型 | 含义 |
| --- | --- | --- | --- |
| bkId | 请求体 | 整数 | 账本 ID |
| startTime / endTime | 请求体 | 整数 | 时间区间，毫秒时间戳，闭区间 |
| pageSize / pageIndex | 请求体 | 整数 | 分页大小与页码（从 1 开始） |
| queryFlowCount | 请求体 | 布尔 | 是否返回区间总条数 flowCount |
| queryTagName | 请求体 | 布尔 | 是否返回标签名称 |
| recTypeList | 请求体 | 数组 | 按收支类型筛选，null 表示全部 |
| mainTypeIdList / subTypeIdList | 请求体 | 数组 | 按一级/二级分类筛选 |
| accountIdList / projectIdList / tradetgtIdList / memberIdList | 请求体 | 数组 | 按账户/项目/交易对象/成员筛选 |
| comment / amountStart / amountEnd / reimburseList | 请求体 | 混合 | 备注关键字、金额区间、报销状态筛选 |

## 6. 约定

- 时间统一按 `--tz-offset`（默认 UTC+8）转换，同时保留原始毫秒时间戳。
- 金额原始单位为「分」，`金额(元) = 金额(分) / 100`。
- 分类、成员、项目、交易对象的 ID 按账本隔离，跨账本可能重复。
- 全量抓取按自然年分段，最终按 `(账本ID, 流水ID)` 去重并按时间升序排列。
- 已被删除的历史账户，接口不再返回名称，`账户名称` 会留空，原始 `账户ID` 保留。
