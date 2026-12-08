"""生成脱敏的示例输出，用于文档展示与自检。

示例数据完全合成（人名、金额、备注均为虚构），不包含任何真实账目。
生成结果写入 ``examples/``，与真实导出目录结构一致，便于使用者
在拿到自己的数据前先看懂每个文件。

运行::

    python tools/make_sample.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from wacai_export import config  # noqa: E402
from wacai_export.cli import write_all_outputs  # noqa: E402
from wacai_export.transform import Lookups  # noqa: E402
from wacai_export.writers import OutputWriter  # noqa: E402

BOOK_ID = 9000001
BOOK_NAME = "示例账本"

# 2026-01-01 09:00:00 UTC+8 起的若干时间戳
BASE_MS = 1767238800000
HOUR = 3600 * 1000


def build_lookups() -> Lookups:
    lookups = Lookups()
    lookups.books[str(BOOK_ID)] = {
        "name": BOOK_NAME,
        "uuid": str(BOOK_ID),
        "type": "NOTMP",
        "currency": 0,
        "startDay": 1,
        "createdTime": BASE_MS - 365 * 24 * HOUR,
    }
    lookups.accounts["1"] = {
        "name": "现金（CNY）",
        "currency": "CNY",
        "moneyTypeId": "0",
        "group": "现金",
        "balance": 123456,
        "source": "account/index",
    }
    categories = [
        ("10", "餐饮", None, "", 1, "支出", 3),
        ("1002", "午餐", "10", "餐饮", 2, "支出", 1),
        ("1003", "晚餐", "10", "餐饮", 2, "支出", 1),
        ("11", "交通", None, "", 1, "支出", 3),
        ("1101", "公共交通", "11", "交通", 2, "支出", 1),
        ("1", "工资薪水", None, "", 1, "收入", 2),
        ("19", "红包", None, "", 1, "收入", 2),
    ]
    for cid, name, parent_id, parent_name, level, direction, category_type in categories:
        lookups.categories[(str(BOOK_ID), cid)] = {
            "categoryId": cid,
            "name": name,
            "parentId": parent_id,
            "parentName": parent_name,
            "level": level,
            "direction": direction,
            "categoryType": category_type,
        }
    lookups.members[(str(BOOK_ID), "5001")] = {"name": "示例成员A"}
    lookups.members[(str(BOOK_ID), "5002")] = {"name": "示例成员B"}
    lookups.projects[(str(BOOK_ID), "1")] = {"name": "日常"}
    lookups.targets[(str(BOOK_ID), "T001")] = {"name": "示例商家"}
    return lookups


def build_flows() -> list:
    def flow(**kwargs):
        base = {
            "id": 0,
            "bizId": "00000000-0000-0000-0000-000000000000",
            "bkId": BOOK_ID,
            "bookId": str(BOOK_ID),
            "uid": 1000001,
            "accountId": "1",
            "accountName": None,
            "categoryId": "1002",
            "categoryName": "午餐",
            "tradetgtId": None,
            "targetId": None,
            "tradetgtName": None,
            "targetName": None,
            "projectId": "1",
            "projectName": None,
            "comment": "",
            "amount": 0,
            "bizTime": BASE_MS,
            "recType": 1,
            "recSubtype": 0,
            "type": "NOTMP",
            "currency": 0,
            "currencyName": "人民币",
            "currencyShortName": "CNY",
            "currencyFlag": "¥",
            "sourceSystem": 30000,
            "reimburse": 0,
            "refundType": 0,
            "settleStatus": 0,
            "isManual": None,
            "latitude": 0,
            "longitude": 0,
            "attachments": None,
            "memberIdList": ["5001"],
            "members": [{"memberId": "5001", "name": "示例成员A", "amount": 0}],
            "tags": [],
            "_bkId": BOOK_ID,
            "_year": 2026,
        }
        base.update(kwargs)
        base["members"] = [
            {"memberId": mid, "name": name, "amount": base["amount"]}
            for mid, name in zip(
                base["memberIdList"], ["示例成员A", "示例成员B"][: len(base["memberIdList"])]
            )
        ]
        return base

    return [
        flow(id=1, bizId="11111111-1111-1111-1111-111111111111", amount=3500,
             bizTime=BASE_MS, comment="工作餐", tags=[{"tagId": "1", "name": "日常"}]),
        flow(id=2, bizId="22222222-2222-2222-2222-222222222222", amount=1200,
             bizTime=BASE_MS + HOUR, categoryId="1101", categoryName="公共交通",
             comment="地铁", projectId=None, memberIdList=["5002"]),
        flow(id=3, bizId="33333333-3333-3333-3333-333333333333", amount=8800,
             bizTime=BASE_MS + 2 * HOUR, categoryId="1003", categoryName="晚餐",
             tradetgtId="T001", tradetgtName="示例商家", comment="聚餐",
             attachments=[{"url": "https://example.com/a.jpg"}]),
        flow(id=4, bizId="44444444-4444-4444-4444-444444444444", amount=1500000,
             bizTime=BASE_MS + 3 * HOUR, recType=2, categoryId="1", categoryName="工资薪水",
             comment="月薪", projectId=None),
        flow(id=5, bizId="55555555-5555-5555-5555-555555555555", amount=20000,
             bizTime=BASE_MS + 4 * HOUR, recType=2, categoryId="19", categoryName="红包",
             comment="节日红包", projectId=None),
        flow(id=6, bizId="66666666-6666-6666-6666-666666666666", amount=50000,
             bizTime=BASE_MS + 5 * HOUR, recType=3, categoryId=None, categoryName=None,
             comment="账户间转账", projectId=None, targetId="1", targetName="现金（CNY）"),
        flow(id=7, bizId="77777777-7777-7777-7777-777777777777", amount=100000,
             bizTime=BASE_MS + 6 * HOUR, recType=4, recSubtype=1, categoryId=None,
             categoryName=None, comment="借给朋友", projectId=None),
        flow(id=8, bizId="88888888-8888-8888-8888-888888888888", amount=100000,
             bizTime=BASE_MS + 7 * HOUR, recType=5, recSubtype=1, categoryId=None,
             categoryName=None, comment="还款", projectId=None),
        flow(id=9, bizId="99999999-9999-9999-9999-999999999999", amount=9900,
             bizTime=BASE_MS + 8 * HOUR, accountId="9999", categoryId="1002",
             categoryName="午餐", comment="已删除账户示例（账户名称为空）", projectId=None),
    ]


def main() -> int:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(root, "examples")
    writer = OutputWriter(out_dir=out_dir, save_raw=False, path_label="examples")
    lookups = build_lookups()
    flows = build_flows()
    books = [{"id": BOOK_ID, "name": BOOK_NAME, "uuid": str(BOOK_ID), "type": "NOTMP"}]
    year_stats = [
        {
            "bookId": BOOK_ID,
            "bookName": BOOK_NAME,
            "year": 2026,
            "expected": len(flows),
            "fetched": len(flows),
            "pages": 1,
        }
    ]
    run_params = {
        "token": "***（示例数据，未调用接口）",
        "base_url": config.DEFAULT_BASE_URL,
        "账本ID": str(BOOK_ID),
        "年份范围": "2026-2026",
        "page_size": config.DEFAULT_PAGE_SIZE,
        "tz_offset": config.DEFAULT_TZ_OFFSET,
        "保存原始响应": False,
        "说明": "本目录为 tools/make_sample.py 生成的合成示例，不含真实账目",
    }
    write_all_outputs(
        writer=writer,
        books=books,
        lookups=lookups,
        flows=flows,
        year_stats=year_stats,
        tz_offset=config.DEFAULT_TZ_OFFSET,
        request_count=0,
        run_params=run_params,
        generated_at="2026-01-01T00:00:00+08:00",
    )
    print(f"示例已生成：{out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
