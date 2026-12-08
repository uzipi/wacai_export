# 输出文件使用指南

本文说明导出目录里每个文件**装什么、怎么关联、怎么用**。
字段逐列解释见导出目录内的 `FIELD_DICTIONARY.md`（或仓库里的
[`examples/FIELD_DICTIONARY.md`](../examples/FIELD_DICTIONARY.md)）。

---

## 1. 文件角色速查

| 我想做的事 | 用哪个文件 |
| --- | --- |
| 在 Excel 里看每一笔账 | `flows.csv` |
| 做统计、画图、写脚本 | `flows.csv`（够用）或 `flows_raw.json`（要原始字段时） |
| 补分类的中文名/层级 | `categories.csv` |
| 补账户、成员、项目、商家的中文名 | `accounts.csv` / `members.csv` / `projects.csv` / `trade_targets.csv` |
| 一张表查所有 ID 的中文含义 | `mappings.csv` |
| 确认数据是否完整、有没有缺名 | `data_quality.json` + `export_stats.json` |
| 确认文件没被改动 | `index.json` 里的 SHA256 |
| 查某个字段什么意思 | `FIELD_DICTIONARY.md` / `field_dictionary.csv` |
| 复核接口原始返回 | `raw/` |

---

## 2. `flows.csv` 的列分组

| 分组 | 列 | 说明 |
| --- | --- | --- |
| 定位 | `账本ID`、`账本名称`、`流水ID`、`bizId` | 去重键是 `(账本ID, 流水ID)` |
| 时间 | `记账时间`、`时间戳(ms)` | 前者已按 UTC+8 格式化，后者可精确排序 |
| 类型 | `收支类型`、`收支类型说明`、`记录子类型`、`子类型说明` | 1=支出 2=收入 3=转账 4=借贷 5=收款/还款 |
| 金额 | `金额(分)`、`金额(元)`、`带符号金额(元)` | `金额(元)` 恒非负；带符号列支出为负、收入为正 |
| 分类 | `分类ID`、`分类名称`、`一级分类ID`、`一级分类名称` | 已带父级，无需再 join |
| 账户 | `账户ID`、`账户名称` | 账户被删除时名称为空 |
| 交易对象 | `交易对象ID`、`交易对象名称` | 商家/往来对象 |
| 项目 | `项目ID`、`项目名称` | 项目/标签 |
| 成员 | `成员ID列表`、`成员姓名` | 多人分摊时可能多个 |
| 备注 | `备注`、`标签` | 标签统一带 `#` 前缀 |
| 状态 | `来源系统`、`记录类型`、`退款类型`、`报销状态`、`结算状态`、`是否手工`、`附件数`、`纬度`、`经度` | 多为原始值或简单映射 |

---

## 3. 关联规则（重要）

- **分类 / 成员 / 项目 / 交易对象的 ID 按账本隔离**。跨账本关联时必须同时带上 `账本ID`，
  否则不同账本的同一个 ID 会串在一起。
- `flows.csv` 已经把常用维度（分类父子级、账户名、成员名、项目名、商家名）**展开成列**，
  大多数场景不需要再 join。
- 需要补全或核对时，用 `mappings.csv`（合并表）或各维度单独文件。
- `mappings.csv` 的 `映射类型` 取值：`账本`、`账户`、`分类`、`成员`、`项目`、`交易对象`、
  `币种`、`收支类型(recType)`、`记录子类型(recSubtype)`、`记录类型(type)`、`来源系统(sourceSystem)`。

---

## 4. pandas 常用配方

```python
import pandas as pd

flows = pd.read_csv('output/flows.csv')
flows['记账时间'] = pd.to_datetime(flows['记账时间'])
flows['月份'] = flows['记账时间'].dt.to_period('M')
```

### 4.1 月度收支净额

```python
monthly = flows.groupby(['月份', '收支类型说明'])['带符号金额(元)'].sum().unstack()
print(monthly)
```

### 4.2 支出分类排行

```python
expense = flows[flows['收支类型'] == 1]
print(expense.groupby(['一级分类名称', '分类名称'])['金额(元)']
      .agg(['sum', 'count'])
      .sort_values('sum', ascending=False)
      .head(20))
```

### 4.3 成员分摊

```python
members = flows.assign(成员=flows['成员姓名'].str.split('、')).explode('成员')
print(members.groupby('成员')['金额(元)'].sum())
```

### 4.4 商家消费分析

```python
shops = flows[flows['交易对象名称'].notna() & (flows['收支类型'] == 1)]
print(shops.groupby('交易对象名称')['金额(元)'].agg(['sum', 'count'])
      .sort_values('sum', ascending=False).head(20))
```

### 4.5 账户余额核对

```python
accounts = pd.read_csv('output/accounts.csv')
print(accounts[['账户ID', '账户名称', '币种', '余额(元)']])
```

---

## 5. Excel 使用提示

- `flows.csv` 为 **UTF-8 BOM** 编码，双击即可正确显示中文。
- 建议先「数据 → 从文本/CSV」导入并勾选「表格」，再插入数据透视表：
  - 行：`一级分类名称` / `分类名称`
  - 值：`金额(元)` 求和
  - 筛选：`收支类型 = 1`（只算支出）
- `带符号金额(元)` 可以直接求和得到净额，不必再区分收支方向。

---

## 6. 导入其他记账软件

多数记账软件的导入模板需要这些字段，可从 `flows.csv` 映射：

| 模板常见字段 | 取值来源 |
| --- | --- |
| 收支类型 | `收支类型说明`（支出/收入/转账…） |
| 金额 | `金额(元)` |
| 分类 | `一级分类名称` + `分类名称` |
| 账户 | `账户名称`（空则留空或填「未知账户」） |
| 记账日期 | `记账时间` |
| 备注 | `备注` + `标签` |
| 成员 | `成员姓名` |

导出后建议先在目标软件导入 10 笔样本验证映射，再全量导入。

---

## 7. 完整性校验清单

1. **条数**：`export_stats.json` 的 `接口声明条数合计` 应等于 `实际抓取条数合计`；
   若 `去重后条数` 略小，说明跨年边界有重复被去掉，属正常。
2. **逐年**：`年份统计` 中每项 `expected == fetched`；不一致会出现在 `data_quality.json` 的 `提示`。
3. **映射**：`data_quality.json` → `映射覆盖率`，关注覆盖率低于 100% 的维度，
   `未映射ID` 列出具体 ID、出现次数与示例流水 ID。
4. **文件**：`index.json` 的 SHA256 可校验文件是否被改动：
   ```bash
   python - <<'PY'
   import hashlib, json
   idx = json.load(open('output/index.json', encoding='utf-8'))
   for f in idx['文件清单']:
       h = hashlib.sha256(open('output/' + f['文件'], 'rb').read()).hexdigest()
       print(f['文件'], 'OK' if h == f['SHA256'] else 'MISMATCH')
   PY
   ```

---

## 8. 常见坑

- **`带符号金额(元)` 里转账/借贷/收款还款为 0**：这是刻意设计，避免污染收支合计。
  需要单独统计时用 `金额(元)` 搭配 `收支类型`。
- **`账户名称` 为空**：账户已被删除，接口不再返回名称；用 `账户ID` 在本地补名。
- **`来源系统` / `记录类型` 含义未公开**：程序只记录实际取值并在 `mappings.csv` 标注「接口观测值」，
  不做猜测。
- **分类只有两级**：接口仅返回一级分类与其 `outgoSubTypes`。
- **时间**：统一按 `--tz-offset`（默认 UTC+8）转换，同时保留 `时间戳(ms)` 便于精确计算。
- **附件**：只统计数量，未下载图片。
