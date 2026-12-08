# wacai-jz-export

导出「挖财记账」网页端（`jz.wacaijizhang.com`）个人流水数据的命令行工具。

一条命令，把你在网页端能看到的全部流水、分类、账户、成员、项目、交易对象
导出成结构化文件（CSV + JSON），并附带**字段解释、文件索引与数据质量报告**，
方便直接接入本地数据集或其他记账软件。

![wacai-jz-export](docs/images/poster.png)

<p align="center">
  <a href="https://github.com/uzipi/wacai_export">
    <img src="docs/images/qrcode.png" width="150" alt="扫码访问项目仓库" />
  </a>
  <br />
  <sub>扫码访问 <a href="https://github.com/uzipi/wacai_export">github.com/uzipi/wacai_export</a></sub>
</p>

> English summary: A dependency-free Python CLI that exports your own bookkeeping
> records from the Wacai web app into CSV/JSON, complete with ID→name mappings,
> a field dictionary, a file index and a data-quality report.

---

## 特性

- **零依赖**：只用 Python 标准库，无需 `pip install`。
- **一次登录，长期复用**：只需提供 `x-access-token`，无需账号密码，不触发图形验证码。
- **全量自动发现**：自动列出全部账本、逐年探测有数据的年份、自动分页、按 `(账本ID, 流水ID)` 去重。
- **ID 与中文并存**：每笔流水同时保留分类/账户/成员/项目/交易对象的 ID 与中文名，另有独立映射表。
- **自带文档**：导出目录内含 `FIELD_DICTIONARY.md`（字段解释）、`INDEX.md`（文件索引）、`data_quality.json`（覆盖率校验）。
- **稳**：强制 gzip（实测提速约 5 倍）、瞬时错误自动退避重试、鉴权失败立即提示、可选保存原始响应以便追溯。

---

## 快速开始

### 1. 环境

- Python 3.8+（标准库即可，无需安装任何第三方包）
  - 已实测通过：3.8 / 3.9 / 3.10 / 3.11 / 3.12 / 3.13，Windows / macOS / Linux
  - 3.8 与 3.9 已停止维护，仅为兼容老环境保留；日常使用建议 3.11 及以上

### 2. 获取 token

见 [docs/HOW_TO_GET_TOKEN.md](docs/HOW_TO_GET_TOKEN.md)。一句话版本：
浏览器登录网页端 → `F12` → Network → 刷新 → 点开任一 `flow/list/web` 请求 →
复制 Request Headers 里的 `x-access-token`。

### 3. 运行

```bash
# 推荐：token 走环境变量，避免写进命令历史
export WACAI_TOKEN='你的x-access-token'
python -m wacai_export --out output

# Windows PowerShell
$env:WACAI_TOKEN='你的x-access-token'
python -m wacai_export --out output

# 或者直接传参
python -m wacai_export --token '你的x-access-token' --out output
```

想先看看有哪些账本（不抓数据）：

```bash
python -m wacai_export --list-books
```

### 4. 结果

终端会打印摘要，输出目录结构如下：

```
output/
├── flows.csv              # 明细：一行一笔，39 列，含 ID 与中文解释
├── flows_raw.json         # 明细：接口原始字段全量保留
├── categories.csv         # 分类树（账本/分类ID/名称/父级/层级/收支方向）
├── accounts.csv           # 账户 ID 与中文名、币种、分组、余额
├── books.csv              # 账本基础信息
├── members.csv            # 账本成员
├── projects.csv           # 项目/标签
├── trade_targets.csv      # 交易对象（商家/往来对象）
├── mappings.csv           # 所有维度 ID→中文解释合并表（含类型编码）
├── data_quality.json      # 映射覆盖率、未映射 ID 清单、金额与时间统计
├── export_stats.json      # 各账本各年份声明条数 vs 实抓条数、请求次数
├── index.json             # 文件清单：行数、字节数、SHA256、运行参数（token 已脱敏）
├── INDEX.md               # 人读版索引 + 用法示例
├── FIELD_DICTIONARY.md    # 字段解释（CSV 列 / 原始字段 / 类型编码 / 接口参数）
├── field_dictionary.csv   # 字段解释的机器可读版
└── raw/                   # 每次接口调用的原始响应（可用 --no-raw 关闭）
```

完整示例见 [`examples/`](examples/)（合成数据，不含任何真实账目）。

---

## 参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--token` | 环境变量 `WACAI_TOKEN` | 已登录会话的 `x-access-token` |
| `--out` | `output` | 输出目录 |
| `--book-id` | 全部账本 | 只导出指定账本 ID，可重复传入 |
| `--start-year` | `2005` | 探测起始年份（逐年探测，无数据自动跳过） |
| `--end-year` | 当前年份 | 探测结束年份 |
| `--page-size` | `1000` | 单页流水条数 |
| `--tz-offset` | `8.0` | 时区偏移（小时），挖财数据为北京时间 |
| `--timeout` | `90` | 单次请求超时（秒） |
| `--retries` | `4` | 最大尝试次数（含首次），仅对可重试错误生效 |
| `--no-raw` | 关 | 不保存 `raw/` 原始响应 |
| `--list-books` | 关 | 只列出账本并退出 |
| `--quiet` | 关 | 只输出结果摘要 |
| `--base-url` | `https://jz.wacaijizhang.com/jz-pc` | API 根路径（接口迁移时使用） |
| `--version` | — | 打印版本 |

---

## 怎么用导出的文件

详见 [docs/OUTPUT_GUIDE.md](docs/OUTPUT_GUIDE.md)，这里给最常用的三条：

```python
import pandas as pd

flows = pd.read_csv('output/flows.csv')          # UTF-8 BOM，中文不乱码

# 1) 收支净额（支出已为负、收入为正）
print(flows.groupby('收支类型说明')['带符号金额(元)'].sum())

# 2) 分类排行
print(flows[flows['收支类型'] == 1]
      .groupby(['一级分类名称', '分类名称'])['金额(元)'].sum()
      .sort_values(ascending=False).head(20))

# 3) 按成员分摊
print(flows.explode('成员姓名').groupby('成员姓名')['金额(元)'].sum())
```

用 Excel 只需双击 `flows.csv`；需要原始字段时读 `flows_raw.json`。

---

## 工作原理

| 用途 | 接口 | 方法 |
| --- | --- | --- |
| 流水列表 | `/api/v2/flow/list/web` | POST |
| 账本列表 | `/api/v2/book/web/query` | GET |
| 分类树 | `/api/v2/category/web/query?bkId=&categoryType=2\|3` | GET |
| 账本成员 | `/api/v2/book/member/web/query?bkId=` | GET |
| 项目/标签 | `/api/v2/project/web/query?bkId=` | GET |
| 交易对象 | `/api/v2/trade/target/web/query?bkId=` | GET |
| 可记账账户 | `/api/account/web/query?accountOption=2` | GET |
| 账户总表 | `/api/account/index` | POST |

- **鉴权**：所有请求带 `x-access-token` 请求头即可，**不需要 Cookie**。
- **分页**：按「账本 × 自然年」分段，`pageSize=1000`；先用 `pageSize=1` 探测该年 `flowCount`，为 0 则跳过。
- **去重**：跨年边界可能重复，最终按 `(账本ID, 流水ID)` 去重，按 `bizTime` 升序排列。
- **压缩**：请求头固定带 `accept-encoding: gzip, deflate`。实测同一页 1000 条流水，未压缩约 1.2 MB / 30s+，压缩后约 100 KB / 6s。
- **重试**：网络异常、HTTP 429/5xx、接口返回「服务异常」按 1/2/4 秒退避重试；401/403 与鉴权类错误立即失败并提示换 token。

**实测性能**：单账本单年 1,891 笔约 33 秒；全量 22,107 笔（2 个账本、15 个年份分段）约 10 分钟。

---

## 数据质量与已知限制

- **已删除账户无法补名**：`账户名称` 可能为空（接口不再返回已删除账户），原始 `账户ID` 保留；`data_quality.json` 会列出全部未映射 ID 及出现次数。
- **部分编码含义未公开**：`sourceSystem`、`type` 的部分取值（如 `family`）官方无文档。程序会把实际出现的取值写入 `mappings.csv`，并明确标注为「接口观测值」，不做臆测。
- **分类树只有两级**：接口仅返回一级分类与 `outgoSubTypes` 二级分类。
- **附件只统计数量**：不下载图片凭证。
- **范围仅限流水与维度数据**：不包含预算、资产、图表等模块。
- **依赖网页端接口**：接口或鉴权方式变更会导致失败，届时需更新 `--base-url` 或代码。
- **单线程**：为避免触发风控，未做并发请求。

---

## 安全与合规

- 本工具**只用于导出你自己的账目数据**。请勿用于他人账号，也不要用于绕过网站访问控制。
- token 在有效期内等同于登录态：
  - 程序**不会**把 token 写入任何输出文件，`index.json` 中固定脱敏为 `***`；异常信息中的 token 也会被抹除。
  - 请勿把 token 提交到 Git 仓库、粘贴到公开 Issue 或聊天群。
  - 导出完成后建议在网页端退出登录，使当前 token 失效。
- 本项目与挖财（Wacai）无任何关联，未使用其官方 SDK 或开放平台接口；使用前请自行确认符合网站服务条款与当地法律法规。
- 详见 [SECURITY.md](SECURITY.md)。

---

## 开发

```bash
# 单元测试（无需网络，含本地 mock HTTP 服务）
python -m unittest discover -s tests -v

# 重新生成 examples/ 下的合成示例
python tools/make_sample.py
```

目录结构：

```
wacai_export/
├── __init__.py      # 版本号
├── __main__.py      # python -m wacai_export 入口
├── cli.py           # 参数解析 + 编排 + 写出全部文件
├── api.py           # HTTP 客户端：gzip、重试、错误分类、脱敏
├── fetch.py         # 抓取层：账本/维度/流水
├── transform.py     # 加工层：去重、扁平化、ID→中文映射
├── dictionary.py    # 字段字典（唯一数据源，渲染成文档）
├── quality.py       # 数据质量报告
├── writers.py       # 写 CSV/JSON/MD + 索引与 SHA256
└── config.py        # 默认值与常量
tests/               # 单元测试（33 项）
tools/make_sample.py # 生成合成示例
examples/            # 合成示例输出
docs/                # token 获取、输出文件使用指南
```

设计原则：**抓取（fetch）与加工（transform）分离**、**字段解释只有一个数据源（dictionary）**、
**凭据不落盘**、**失败可追溯（raw/）**。

---

## 常见问题

**Q：提示鉴权失败 / HTTP 401？**
token 已过期。重新登录网页端并复制新的 `x-access-token`（实测 token 至少 24 小时内有效，上限未测）。

**Q：为什么 `账户名称` 是空的？**
该账户已被删除，接口不再返回名称。原始 `账户ID` 保留，可按需在本地补名。

**Q：导出很慢？**
确认未关闭 gzip（程序已默认开启）；也可先用 `--start-year 2024 --end-year 2024` 小范围试跑。

**Q：会不会重复或漏数据？**
`export_stats.json` 记录了每个「账本 × 年份」的接口声明条数与实抓条数，`data_quality.json` 会把不一致项列为提示；跨年重复由去重逻辑处理。

**Q：能只导出一个账本吗？**
可以，`--book-id` 可重复传入，ID 用 `--list-books` 查询。

---

## License

[MIT](LICENSE)
