# 导出结果索引

- 工具：`wacai-jz-export` v1.0.0
- 生成时间：2026-01-01T00:00:00+08:00
- 流水总数：**9** 笔
- 账本：示例账本(9000001)
- 时间范围：2026-01-01 11:40:00 ~ 2026-01-01 19:40:00

## 文件清单

| 文件 | 类型 | 行数 | 字节数 | 说明 |
| --- | --- | --- | --- | --- |
| `flows_raw.json` | JSON | 9 | 9957 | 接口原始流水对象数组，保留全部字段 |
| `flows.csv` | CSV | 9 | 2728 | 一行一笔流水，含 ID 与中文解释 |
| `categories.csv` | CSV | 7 | 459 | 分类树展开表 |
| `accounts.csv` | CSV | 1 | 147 | 账户 ID 与中文名 |
| `books.csv` | CSV | 1 | 128 | 账本基础信息 |
| `members.csv` | CSV | 2 | 130 | 账本成员 ID 与姓名 |
| `projects.csv` | CSV | 1 | 79 | 项目/标签 ID 与名称 |
| `trade_targets.csv` | CSV | 1 | 100 | 交易对象（商家/往来对象）ID 与名称 |
| `mappings.csv` | CSV | 26 | 1219 | 所有维度 ID→中文解释合并表（含类型编码） |
| `data_quality.json` | JSON | — | 2333 | 映射覆盖率、未映射 ID 与统计校验 |
| `export_stats.json` | JSON | — | 479 | 各账本各年份条数与请求次数 |
| `FIELD_DICTIONARY.md` | Markdown | — | 9327 | 字段解释：CSV 列、原始字段、类型编码、接口参数 |
| `field_dictionary.csv` | CSV | 100 | 9007 | 字段解释的机器可读版本 |

## 怎么用这些文件

1. **看数据**：用 Excel 直接打开 `flows.csv`（UTF-8 BOM，中文不乱码）。
2. **做分析**：用 pandas 读 `flows.csv`，金额列已换算为元。
3. **补维度**：拿 `flows.csv` 的 ID 列去 `categories.csv` / `accounts.csv` / `members.csv` / `projects.csv` / `trade_targets.csv` 关联中文名。
4. **查字段**：打开 `FIELD_DICTIONARY.md`，或读 `field_dictionary.csv`。
5. **验完整性**：看 `data_quality.json` 的映射覆盖率与提示；用 `index.json` 里的 SHA256 校验文件是否被改动。
6. **要原始字段**：读 `flows_raw.json`，它保留接口返回的全部字段。

### pandas 示例

```python
import pandas as pd

flows = pd.read_csv('flows.csv')
print(flows.groupby('收支类型说明')['带符号金额(元)'].sum())
print(flows.groupby(['一级分类名称', '分类名称'])['金额(元)'].sum().sort_values(ascending=False).head(20))
```

### 常见口径提醒

- `金额(元)` 恒为非负，方向看 `收支类型`；`带符号金额(元)` 已按支出为负、收入为正处理。
- 转账、借贷、收款/还款的 `带符号金额(元)` 为 0，避免污染收支合计。
- 分类、成员、项目、交易对象的 ID 按账本隔离，跨账本关联时务必带上 `账本ID`。

## 运行参数

| 参数 | 值 |
| --- | --- |
| token | ***（示例数据，未调用接口） |
| base_url | https://jz.wacaijizhang.com/jz-pc |
| 账本ID | 9000001 |
| 年份范围 | 2026-2026 |
| page_size | 1000 |
| tz_offset | 8.0 |
| 保存原始响应 | False |
| 说明 | 本目录为 tools/make_sample.py 生成的合成示例，不含真实账目 |

> 提示：`index.json` 中的 token 已脱敏；导出目录内不包含任何凭据。
