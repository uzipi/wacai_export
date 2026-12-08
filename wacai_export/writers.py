"""输出层：写 CSV/JSON/Markdown，并生成文件索引与校验和。

统一由 :class:`OutputWriter` 记录每个文件的行数、字节数与 SHA256，
最后写出 ``index.json`` 与 ``INDEX.md``，使用者无需翻代码就知道
「哪个文件装什么、能不能信任」。
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from . import __version__, config


def sha256_file(path: str) -> str:
    """计算文件 SHA256，用于校验导出结果是否被改动。"""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class OutputWriter:
    """输出目录管理器。"""

    def __init__(
        self,
        out_dir: str,
        save_raw: bool = True,
        tz_offset: float = config.DEFAULT_TZ_OFFSET,
        generated_at: Optional[datetime] = None,
        path_label: Optional[str] = None,
    ) -> None:
        self.out_dir = os.path.abspath(out_dir)
        self.raw_dir = os.path.join(self.out_dir, "raw")
        self.save_raw = save_raw
        self.tz_offset = tz_offset
        #: 固定生成时间（用于生成可复现的示例）；为 None 时取当前时间
        self.generated_at = generated_at
        #: 索引中记录的输出目录；为 None 时记录绝对路径
        self.path_label = path_label
        self.files: List[Dict[str, Any]] = []
        self.raw_count = 0
        os.makedirs(self.out_dir, exist_ok=True)
        if save_raw:
            os.makedirs(self.raw_dir, exist_ok=True)

    # ------------------------------------------------------------------
    # 基础写入
    # ------------------------------------------------------------------

    def path(self, name: str) -> str:
        return os.path.join(self.out_dir, name)

    def csv(self, name: str, columns: List[str], rows: List[Dict[str, Any]], description: str) -> str:
        """写 CSV。使用 UTF-8 BOM，Excel 双击即可正确显示中文。"""
        target = self.path(name)
        with open(target, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        self._record(name, description, rows=len(rows), kind="CSV")
        return target

    def json(self, name: str, data: Any, description: str, rows: Optional[int] = None) -> str:
        """写 JSON（UTF-8、缩进 2、保留中文）。"""
        target = self.path(name)
        # 固定 LF 换行：否则 Windows 生成 CRLF、Linux 生成 LF，
        # 会导致文件字节数与 SHA256 跨平台不一致，CI 的 examples 校验必然失败
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        if rows is None and isinstance(data, list):
            rows = len(data)
        self._record(name, description, rows=rows, kind="JSON")
        return target

    def text(self, name: str, content: str, description: str) -> str:
        """写纯文本 / Markdown。"""
        target = self.path(name)
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        self._record(name, description, rows=None, kind="Markdown" if name.endswith(".md") else "TXT")
        return target

    def raw(self, name: str, payload: Dict[str, Any]) -> None:
        """保存接口原始响应到 raw/，用于追溯。"""
        if not self.save_raw:
            return
        target = os.path.join(self.raw_dir, name)
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        self.raw_count += 1

    # ------------------------------------------------------------------
    # 索引
    # ------------------------------------------------------------------

    def _record(self, name: str, description: str, rows: Optional[int], kind: str) -> None:
        target = self.path(name)
        self.files.append(
            {
                "文件": name,
                "类型": kind,
                "行数": rows,
                "字节数": os.path.getsize(target),
                "SHA256": sha256_file(target),
                "说明": description,
            }
        )

    def build_index(self, params: Dict[str, Any], summary: Dict[str, Any]) -> Dict[str, Any]:
        """构建 index.json 的内容。"""
        tz = timezone(timedelta(hours=self.tz_offset))
        generated = self.generated_at or datetime.now(tz)
        return {
            "工具": "wacai-jz-export",
            "版本": __version__,
            "生成时间": generated.isoformat(),
            "输出目录": self.path_label or self.out_dir,
            "运行参数": params,
            "数据概览": summary,
            "原始响应文件数": self.raw_count if self.save_raw else 0,
            "文件清单": self.files,
        }

    def write_index(self, params: Dict[str, Any], summary: Dict[str, Any]) -> None:
        """写出 index.json 与 INDEX.md。"""
        index = self.build_index(params, summary)
        target = self.path("index.json")
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(index, fh, ensure_ascii=False, indent=2)
        self.path("INDEX.md")
        with open(self.path("INDEX.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render_index_md(index))


def render_index_md(index: Dict[str, Any]) -> str:
    """把 index.json 渲染成人读版 INDEX.md。"""
    summary = index.get("数据概览") or {}
    params = index.get("运行参数") or {}

    lines: List[str] = [
        "# 导出结果索引",
        "",
        f"- 工具：`{index.get('工具')}` v{index.get('版本')}",
        f"- 生成时间：{index.get('生成时间')}",
        f"- 流水总数：**{summary.get('流水总数', 0)}** 笔",
        f"- 账本：{', '.join(summary.get('账本') or []) or '（无）'}",
        f"- 时间范围：{summary.get('最早', '')} ~ {summary.get('最晚', '')}",
        "",
        "## 文件清单",
        "",
        "| 文件 | 类型 | 行数 | 字节数 | 说明 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in index.get("文件清单") or []:
        rows = "—" if item.get("行数") is None else str(item.get("行数"))
        lines.append(
            "| `{file}` | {kind} | {rows} | {size} | {desc} |".format(
                file=item.get("文件"),
                kind=item.get("类型"),
                rows=rows,
                size=item.get("字节数"),
                desc=item.get("说明"),
            )
        )
    if index.get("原始响应文件数"):
        lines.append(
            f"| `raw/` | 目录 | {index['原始响应文件数']} | — | 接口原始响应，用于追溯 |"
        )

    lines += [
        "",
        "## 怎么用这些文件",
        "",
        "1. **看数据**：用 Excel 直接打开 `flows.csv`（UTF-8 BOM，中文不乱码）。",
        "2. **做分析**：用 pandas 读 `flows.csv`，金额列已换算为元。",
        "3. **补维度**：拿 `flows.csv` 的 ID 列去 `categories.csv` / `accounts.csv` /"
        " `members.csv` / `projects.csv` / `trade_targets.csv` 关联中文名。",
        "4. **查字段**：打开 `FIELD_DICTIONARY.md`，或读 `field_dictionary.csv`。",
        "5. **验完整性**：看 `data_quality.json` 的映射覆盖率与提示；"
        "用 `index.json` 里的 SHA256 校验文件是否被改动。",
        "6. **要原始字段**：读 `flows_raw.json`，它保留接口返回的全部字段。",
        "",
        "### pandas 示例",
        "",
        "```python",
        "import pandas as pd",
        "",
        "flows = pd.read_csv('flows.csv')",
        "print(flows.groupby('收支类型说明')['带符号金额(元)'].sum())",
        "print(flows.groupby(['一级分类名称', '分类名称'])['金额(元)'].sum().sort_values(ascending=False).head(20))",
        "```",
        "",
        "### 常见口径提醒",
        "",
        "- `金额(元)` 恒为非负，方向看 `收支类型`；`带符号金额(元)` 已按支出为负、收入为正处理。",
        "- 转账、借贷、收款/还款的 `带符号金额(元)` 为 0，避免污染收支合计。",
        "- 分类、成员、项目、交易对象的 ID 按账本隔离，跨账本关联时务必带上 `账本ID`。",
        "",
        "## 运行参数",
        "",
        "| 参数 | 值 |",
        "| --- | --- |",
    ]
    for key, value in params.items():
        lines.append(f"| {key} | {value} |")

    lines += [
        "",
        "> 提示：`index.json` 中的 token 已脱敏；导出目录内不包含任何凭据。",
        "",
    ]
    return "\n".join(lines)
