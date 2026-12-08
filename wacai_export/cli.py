"""命令行入口：参数解析 + 抓取编排 + 结果汇总。

用法示例::

    # 最简：token 走环境变量，导出全部账本
    export WACAI_TOKEN='你的x-access-token'
    python -m wacai_export --out output

    # 只导出指定账本与年份
    python -m wacai_export --token 'xxx' --book-id 9000001 --start-year 2020

    # 先看看有哪些账本（不抓数据）
    python -m wacai_export --token 'xxx' --list-books
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from . import __version__, config
from .api import ApiError, AuthError, WacaiClient
from .dictionary import field_dictionary_rows, render_field_dictionary_md
from .fetch import Fetcher
from .quality import build_quality_report, summarize_coverage
from .transform import (
    FLOW_COLUMNS,
    MAPPING_COLUMNS,
    Lookups,
    build_mapping_rows,
    dedupe_flows,
    flatten_flow,
    format_timestamp,
)
from .writers import OutputWriter

CATEGORY_COLUMNS = [
    "账本ID",
    "账本名称",
    "分类ID",
    "分类名称",
    "父级ID",
    "父级名称",
    "层级",
    "收支方向",
    "categoryType",
]
ACCOUNT_COLUMNS = ["账户ID", "账户名称", "币种", "币种类型ID", "分组", "余额(分)", "余额(元)", "来源"]
BOOK_COLUMNS = ["账本ID", "UUID", "账本名称", "类型", "币种", "起始日", "创建时间"]
MEMBER_COLUMNS = ["账本ID", "账本名称", "成员ID", "成员姓名"]
PROJECT_COLUMNS = ["账本ID", "账本名称", "项目ID", "项目名称"]
TARGET_COLUMNS = ["账本ID", "账本名称", "交易对象ID", "交易对象名称"]
FIELD_DICTIONARY_COLUMNS = ["文件/范围", "字段", "来源", "类型", "含义"]


# ---------------------------------------------------------------------------
# 参数
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wacai-jz-export",
        description="导出挖财记账网页端（jz.wacaijizhang.com）的个人流水与维度数据。",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--token",
        default=None,
        help=f"已登录会话的 x-access-token；也可用环境变量 {config.TOKEN_ENV}",
    )
    parser.add_argument("--out", default=config.DEFAULT_OUT_DIR, help="输出目录")
    parser.add_argument("--base-url", default=config.DEFAULT_BASE_URL, help="API 根路径")
    parser.add_argument(
        "--book-id",
        type=int,
        action="append",
        dest="book_ids",
        help="只导出指定账本 ID，可重复传入；默认导出全部账本",
    )
    parser.add_argument(
        "--start-year",
        type=int,
        default=config.DEFAULT_START_YEAR,
        help="探测起始年份（逐年探测，无数据的年份自动跳过）",
    )
    parser.add_argument(
        "--end-year",
        type=int,
        default=datetime.now().year,
        help="探测结束年份",
    )
    parser.add_argument("--page-size", type=int, default=config.DEFAULT_PAGE_SIZE, help="单页流水条数")
    parser.add_argument("--tz-offset", type=float, default=config.DEFAULT_TZ_OFFSET, help="时区偏移（小时）")
    parser.add_argument("--timeout", type=int, default=config.DEFAULT_TIMEOUT, help="单次请求超时（秒）")
    parser.add_argument("--retries", type=int, default=config.DEFAULT_RETRIES, help="最大尝试次数（含首次）")
    parser.add_argument("--no-raw", action="store_true", help="不保存接口原始响应到 raw/")
    parser.add_argument("--list-books", action="store_true", help="只列出账本并退出，不抓取数据")
    parser.add_argument("--quiet", action="store_true", help="只输出结果摘要")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def resolve_token(args: argparse.Namespace) -> str:
    token = args.token or os.environ.get(config.TOKEN_ENV) or ""
    if not token.strip():
        raise SystemExit(
            "缺少 token：请使用 --token 或设置环境变量 "
            f"{config.TOKEN_ENV}。\n获取方式见 docs/HOW_TO_GET_TOKEN.md"
        )
    return token.strip()


# ---------------------------------------------------------------------------
# 写出全部结果（与网络无关，便于 tools/make_sample.py 复用）
# ---------------------------------------------------------------------------


def write_all_outputs(
    writer: OutputWriter,
    books: List[Dict[str, Any]],
    lookups: Lookups,
    flows: List[Dict[str, Any]],
    year_stats: List[Dict[str, Any]],
    tz_offset: float,
    request_count: int,
    run_params: Dict[str, Any],
    generated_at: Optional[str] = None,
) -> None:
    """把抓取结果写成全套交付文件并生成索引。

    ``generated_at`` 仅用于生成可复现的示例输出（固定时间戳），
    正常导出时留空即可。
    """
    if generated_at:
        try:
            writer.generated_at = datetime.fromisoformat(generated_at)
        except ValueError:
            generated_at = None
    stats_time = generated_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    book_names = {str(b.get("id")): b.get("name") for b in books}

    # ---- 明细 ----
    writer.json(
        "flows_raw.json",
        flows,
        "接口原始流水对象数组，保留全部字段",
        rows=len(flows),
    )
    flat_rows = [flatten_flow(flow, lookups, tz_offset) for flow in flows]
    writer.csv("flows.csv", FLOW_COLUMNS, flat_rows, "一行一笔流水，含 ID 与中文解释")

    # ---- 分类 ----
    category_rows = [
        {
            "账本ID": book_id,
            "账本名称": book_names.get(str(book_id), ""),
            "分类ID": info.get("categoryId"),
            "分类名称": info.get("name"),
            "父级ID": info.get("parentId") or "",
            "父级名称": info.get("parentName") or "",
            "层级": info.get("level"),
            "收支方向": info.get("direction"),
            "categoryType": info.get("categoryType"),
        }
        for (book_id, _category_id), info in sorted(lookups.categories.items())
    ]
    writer.csv("categories.csv", CATEGORY_COLUMNS, category_rows, "分类树展开表")

    # ---- 账户 ----
    account_rows = [
        {
            "账户ID": account_id,
            "账户名称": info.get("name"),
            "币种": info.get("currency") or "",
            "币种类型ID": info.get("moneyTypeId") or "",
            "分组": info.get("group") or "",
            "余额(分)": info.get("balance"),
            "余额(元)": None
            if info.get("balance") is None
            else info.get("balance") / config.AMOUNT_UNIT,
            "来源": info.get("source") or "",
        }
        for account_id, info in sorted(lookups.accounts.items())
    ]
    writer.csv("accounts.csv", ACCOUNT_COLUMNS, account_rows, "账户 ID 与中文名")

    # ---- 账本 ----
    book_rows = [
        {
            "账本ID": book_id,
            "UUID": info.get("uuid"),
            "账本名称": info.get("name"),
            "类型": info.get("type"),
            "币种": info.get("currency"),
            "起始日": info.get("startDay"),
            "创建时间": format_timestamp(info.get("createdTime"), tz_offset),
        }
        for book_id, info in sorted(lookups.books.items())
    ]
    writer.csv("books.csv", BOOK_COLUMNS, book_rows, "账本基础信息")

    # ---- 成员 / 项目 / 交易对象 ----
    writer.csv(
        "members.csv",
        MEMBER_COLUMNS,
        [
            {
                "账本ID": book_id,
                "账本名称": book_names.get(str(book_id), ""),
                "成员ID": item_id,
                "成员姓名": info.get("name"),
            }
            for (book_id, item_id), info in sorted(lookups.members.items())
        ],
        "账本成员 ID 与姓名",
    )
    writer.csv(
        "projects.csv",
        PROJECT_COLUMNS,
        [
            {
                "账本ID": book_id,
                "账本名称": book_names.get(str(book_id), ""),
                "项目ID": item_id,
                "项目名称": info.get("name"),
            }
            for (book_id, item_id), info in sorted(lookups.projects.items())
        ],
        "项目/标签 ID 与名称",
    )
    writer.csv(
        "trade_targets.csv",
        TARGET_COLUMNS,
        [
            {
                "账本ID": book_id,
                "账本名称": book_names.get(str(book_id), ""),
                "交易对象ID": item_id,
                "交易对象名称": info.get("name"),
            }
            for (book_id, item_id), info in sorted(lookups.targets.items())
        ],
        "交易对象（商家/往来对象）ID 与名称",
    )

    # ---- 合并映射 ----
    writer.csv(
        "mappings.csv",
        MAPPING_COLUMNS,
        build_mapping_rows(lookups, flows),
        "所有维度 ID→中文解释合并表（含类型编码）",
    )

    # ---- 校验与统计 ----
    quality = build_quality_report(flows, lookups, year_stats, tz_offset)
    writer.json("data_quality.json", quality, "映射覆盖率、未映射 ID 与统计校验")

    stats = {
        "工具版本": __version__,
        "生成时间": stats_time,
        "账本": [{"账本ID": b.get("id"), "账本名称": b.get("name")} for b in books],
        "年份统计": year_stats,
        "接口声明条数合计": sum(item.get("expected", 0) for item in year_stats),
        "实际抓取条数合计": sum(item.get("fetched", 0) for item in year_stats),
        "去重后条数": len(flows),
        "请求次数": request_count,
    }
    writer.json("export_stats.json", stats, "各账本各年份条数与请求次数")

    # ---- 文档 ----
    writer.text(
        "FIELD_DICTIONARY.md",
        render_field_dictionary_md(),
        "字段解释：CSV 列、原始字段、类型编码、接口参数",
    )
    writer.csv(
        "field_dictionary.csv",
        FIELD_DICTIONARY_COLUMNS,
        field_dictionary_rows(),
        "字段解释的机器可读版本",
    )

    # ---- 索引 ----
    timestamps = [f.get("bizTime") for f in flows if f.get("bizTime")]
    summary = {
        "流水总数": len(flows),
        "账本": [f"{b.get('name')}({b.get('id')})" for b in books],
        "最早": format_timestamp(min(timestamps), tz_offset) if timestamps else "",
        "最晚": format_timestamp(max(timestamps), tz_offset) if timestamps else "",
    }
    writer.write_index(run_params, summary)


# ---------------------------------------------------------------------------
# 编排
# ---------------------------------------------------------------------------


class Exporter:
    """把抓取、加工、写出串起来的编排器。"""

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self._quiet = args.quiet
        self.client = WacaiClient(
            token=resolve_token(args),
            base_url=args.base_url,
            timeout=args.timeout,
            retries=args.retries,
            logger=self.log,
        )
        self.writer = OutputWriter(
            out_dir=args.out,
            save_raw=not args.no_raw,
            tz_offset=args.tz_offset,
        )
        self.fetcher = Fetcher(
            client=self.client,
            page_size=args.page_size,
            tz_offset=args.tz_offset,
            logger=self.log,
            raw_sink=self.writer.raw,
        )

    # ------------------------------------------------------------------
    def log(self, message: str) -> None:
        if not self._quiet:
            print(message, file=sys.stderr, flush=True)

    # ------------------------------------------------------------------
    def run(self) -> int:
        started = time.time()
        books = self.fetcher.books()
        self.log(f"发现 {len(books)} 个账本")

        if self.args.list_books:
            self._print_books(books)
            return 0

        selected = self._select_books(books)
        if not selected:
            raise SystemExit("没有匹配的账本，请检查 --book-id")

        lookups = Lookups()
        self._load_lookups(selected, lookups)

        flows, year_stats = self._load_flows(selected)
        flows = dedupe_flows(flows)
        self.log(f"去重后流水 {len(flows)} 笔")

        run_params = {
            "token": "***（已脱敏，未写入文件）",
            "base_url": self.args.base_url,
            "账本ID": ",".join(str(b.get("id")) for b in selected),
            "年份范围": f"{self.args.start_year}-{self.args.end_year}",
            "page_size": self.args.page_size,
            "tz_offset": self.args.tz_offset,
            "保存原始响应": not self.args.no_raw,
        }
        self.log("写出结果文件...")
        write_all_outputs(
            writer=self.writer,
            books=selected,
            lookups=lookups,
            flows=flows,
            year_stats=year_stats,
            tz_offset=self.args.tz_offset,
            request_count=self.client.request_count,
            run_params=run_params,
        )
        self._print_summary(flows, year_stats, started)
        return 0

    # ------------------------------------------------------------------
    def _print_books(self, books: List[Dict[str, Any]]) -> None:
        print("账本ID\t账本名称\t类型\t创建时间")
        for book in books:
            print(
                "{}\t{}\t{}\t{}".format(
                    book.get("id"),
                    book.get("name"),
                    book.get("type"),
                    format_timestamp(book.get("createdTime"), self.args.tz_offset),
                )
            )

    def _select_books(self, books: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not self.args.book_ids:
            return books
        wanted = {str(x) for x in self.args.book_ids}
        selected = [b for b in books if str(b.get("id")) in wanted]
        missing = wanted - {str(b.get("id")) for b in selected}
        if missing:
            self.log(f"警告：以下账本 ID 不存在，已忽略：{', '.join(sorted(missing))}")
        return selected

    def _load_lookups(self, books: List[Dict[str, Any]], lookups: Lookups) -> None:
        self.log("抓取维度数据（账户/分类/成员/项目/交易对象）...")
        for book in books:
            book_id = book.get("id")
            lookups.books[str(book_id)] = {
                "name": book.get("name"),
                "uuid": book.get("uuid"),
                "type": book.get("type"),
                "currency": book.get("currency"),
                "startDay": book.get("startDay"),
                "createdTime": book.get("createdTime"),
            }

        lookups.accounts = self.fetcher.accounts()

        for book in books:
            book_id = book.get("id")
            for row in self.fetcher.categories(book_id):
                lookups.categories[(str(book_id), str(row["categoryId"]))] = {
                    "categoryId": row["categoryId"],
                    "name": row["name"],
                    "parentId": row["parentId"],
                    "parentName": row["parentName"],
                    "level": row["level"],
                    "direction": row["direction"],
                    "categoryType": row["categoryType"],
                }
            lookups.members.update(
                {
                    (str(book_id), key): value
                    for key, value in self.fetcher.members(book_id).items()
                }
            )
            lookups.projects.update(
                {
                    (str(book_id), key): value
                    for key, value in self.fetcher.projects(book_id).items()
                }
            )
            lookups.targets.update(
                {
                    (str(book_id), key): value
                    for key, value in self.fetcher.targets(book_id).items()
                }
            )

    def _load_flows(
        self, books: List[Dict[str, Any]]
    ) -> "tuple[List[Dict[str, Any]], List[Dict[str, Any]]]":
        flows: List[Dict[str, Any]] = []
        year_stats: List[Dict[str, Any]] = []

        for book in books:
            book_id = book.get("id")
            book_name = book.get("name")
            self.log(f"探测账本「{book_name}」({book_id}) 的年份分布...")
            for year in range(self.args.start_year, self.args.end_year + 1):
                expected = self.fetcher.probe_year(book_id, year)
                if expected <= 0:
                    continue
                self.log(f"  {year} 年：{expected} 条，开始抓取")
                batch, pages = self.fetcher.flows(book_id, year, expected)
                flows.extend(batch)
                year_stats.append(
                    {
                        "bookId": book_id,
                        "bookName": book_name,
                        "year": year,
                        "expected": expected,
                        "fetched": len(batch),
                        "pages": pages,
                    }
                )
                self.log(f"  {year} 年：抓到 {len(batch)} 条（{pages} 页）")
        return flows, year_stats

    # ------------------------------------------------------------------
    def _print_summary(
        self, flows: List[Dict[str, Any]], year_stats: List[Dict[str, Any]], started: float
    ) -> None:
        elapsed = time.time() - started
        print("")
        print("=" * 56)
        print(f"导出完成：{len(flows)} 笔流水，用时 {elapsed:.1f}s，请求 {self.client.request_count} 次")
        print(f"输出目录：{self.writer.out_dir}")
        print("-" * 56)
        try:
            with open(self.writer.path("data_quality.json"), encoding="utf-8") as fh:
                report = json.load(fh)
            print("映射覆盖率：")
            for dimension, text in summarize_coverage(report):
                print(f"  {dimension}: {text}")
            for note in report.get("提示") or []:
                print(f"  提示: {note}")
        except (OSError, ValueError):
            pass
        mismatched = [s for s in year_stats if s.get("expected") != s.get("fetched")]
        if mismatched:
            print("年份条数不一致：")
            for stat in mismatched:
                print(
                    f"  账本{stat['bookId']} {stat['year']}年 "
                    f"声明{stat['expected']} 实抓{stat['fetched']}"
                )
        print("=" * 56)


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return Exporter(args).run()
    except AuthError as exc:
        print(f"[鉴权失败] {exc}", file=sys.stderr)
        return 2
    except ApiError as exc:
        print(f"[接口错误] {exc}", file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print("已中断", file=sys.stderr)
        return 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
