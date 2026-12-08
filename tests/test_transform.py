"""加工层单元测试：不需要网络，使用合成数据。

运行::

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest

from wacai_export import dictionary
from wacai_export.quality import build_quality_report
from wacai_export.transform import (
    FLOW_COLUMNS,
    REC_TYPE_NAMES,
    Lookups,
    build_mapping_rows,
    dedupe_flows,
    flatten_flow,
    format_timestamp,
    signed_amount,
    sub_type_name,
)


def make_lookups() -> Lookups:
    lookups = Lookups()
    lookups.books["9000001"] = {"name": "家庭账本", "uuid": "9000001"}
    lookups.accounts["1"] = {"name": "现金（CNY）", "currency": "CNY"}
    lookups.categories[("9000001", "10")] = {
        "categoryId": "10",
        "name": "餐饮",
        "parentId": None,
        "parentName": "",
        "level": 1,
        "direction": "支出",
        "categoryType": 3,
    }
    lookups.categories[("9000001", "1002")] = {
        "categoryId": "1002",
        "name": "午餐",
        "parentId": "10",
        "parentName": "餐饮",
        "level": 2,
        "direction": "支出",
        "categoryType": 1,
    }
    lookups.members[("9000001", "5001")] = {"name": "示例成员A"}
    lookups.projects[("9000001", "1")] = {"name": "日常"}
    lookups.targets[("9000001", "T001")] = {"name": "示例商家"}
    return lookups


def make_flow(**overrides):
    flow = {
        "id": 6912497476,
        "bizId": "292df4891d28451a840589368e1a20c1",
        "bkId": 9000001,
        "bookId": "9000001",
        "accountId": "1",
        "accountName": None,
        "categoryId": "1002",
        "categoryName": "午餐",
        "tradetgtId": None,
        "targetId": None,
        "projectId": "1",
        "projectName": None,
        "comment": "示例备注",
        "amount": 1400,
        "bizTime": 1796617886000,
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
        "members": [{"memberId": "5001", "name": "示例成员A", "amount": 1400}],
        "tags": [],
        "_bkId": 9000001,
        "_year": 2026,
    }
    flow.update(overrides)
    return flow


class TestHelpers(unittest.TestCase):
    def test_format_timestamp(self):
        self.assertEqual(format_timestamp(1796617886000), "2026-12-07 12:31:26")
        self.assertEqual(format_timestamp(0), "")
        self.assertEqual(format_timestamp(None), "")
        self.assertEqual(format_timestamp("abc"), "abc")

    def test_signed_amount(self):
        self.assertEqual(signed_amount({"amount": 1400, "recType": 1}), -14.0)
        self.assertEqual(signed_amount({"amount": 1400, "recType": 2}), 14.0)
        self.assertEqual(signed_amount({"amount": 1400, "recType": 3}), 0.0)
        self.assertEqual(signed_amount({"amount": 0, "recType": 1}), 0.0)

    def test_sub_type_name(self):
        self.assertEqual(sub_type_name({"recType": 4, "recSubtype": 1}), "借出")
        self.assertEqual(sub_type_name({"recType": 4, "recSubtype": 0}), "借入")
        self.assertEqual(sub_type_name({"recType": 5, "recSubtype": 1}), "还款")
        self.assertEqual(sub_type_name({"recType": 5, "recSubtype": 0}), "收款")
        self.assertEqual(sub_type_name({"recType": 1, "recSubtype": 0}), "")

    def test_rec_type_names_complete(self):
        self.assertEqual(set(REC_TYPE_NAMES), {1, 2, 3, 4, 5})


class TestDedupe(unittest.TestCase):
    def test_dedupe_and_sort(self):
        flows = [
            make_flow(id=2, bizTime=200),
            make_flow(id=1, bizTime=100),
            make_flow(id=2, bizTime=200),  # 重复
        ]
        result = dedupe_flows(flows)
        self.assertEqual([f["id"] for f in result], [1, 2])

    def test_dedupe_is_scoped_by_book(self):
        flows = [make_flow(id=1, _bkId=1), make_flow(id=1, _bkId=2)]
        self.assertEqual(len(dedupe_flows(flows)), 2)


class TestFlatten(unittest.TestCase):
    def setUp(self):
        self.lookups = make_lookups()

    def test_flatten_basic(self):
        row = flatten_flow(make_flow(), self.lookups)
        self.assertEqual(row["账本名称"], "家庭账本")
        self.assertEqual(row["分类名称"], "午餐")
        self.assertEqual(row["一级分类ID"], "10")
        self.assertEqual(row["一级分类名称"], "餐饮")
        self.assertEqual(row["账户名称"], "现金（CNY）")
        self.assertEqual(row["项目名称"], "日常")
        self.assertEqual(row["成员姓名"], "示例成员A")
        self.assertEqual(row["金额(元)"], 14.0)
        self.assertEqual(row["带符号金额(元)"], -14.0)
        self.assertEqual(row["收支类型说明"], "支出")
        self.assertEqual(row["附件数"], 0)

    def test_flatten_columns_match_contract(self):
        row = flatten_flow(make_flow(), self.lookups)
        self.assertEqual(list(row.keys()), FLOW_COLUMNS)

    def test_flatten_missing_lookups(self):
        row = flatten_flow(make_flow(accountId="999", categoryId="9999"), self.lookups)
        self.assertEqual(row["账户名称"], "")
        self.assertEqual(row["分类名称"], "午餐")  # 接口自带 categoryName 优先
        self.assertEqual(row["一级分类名称"], "")

    def test_flatten_tags_and_comment(self):
        flow = make_flow(
            comment="第一行\n第二行",
            tags=[{"name": "日常"}, {"name": "通勤"}],
            attachments=[{"url": "a"}, {"url": "b"}],
        )
        row = flatten_flow(flow, self.lookups)
        self.assertEqual(row["备注"], "第一行。第二行")
        self.assertEqual(row["标签"], "#日常 #通勤")
        self.assertEqual(row["附件数"], 2)

    def test_flatten_trade_target_fallback(self):
        row = flatten_flow(make_flow(tradetgtId="T001"), self.lookups)
        self.assertEqual(row["交易对象名称"], "示例商家")

    def test_income_signed_amount(self):
        row = flatten_flow(make_flow(recType=2, amount=500000), self.lookups)
        self.assertEqual(row["收支类型说明"], "收入")
        self.assertEqual(row["带符号金额(元)"], 5000.0)


class TestMappings(unittest.TestCase):
    def test_mapping_rows_contain_codes(self):
        rows = build_mapping_rows(make_lookups(), [make_flow()])
        kinds = {r["映射类型"] for r in rows}
        self.assertIn("分类", kinds)
        self.assertIn("账户", kinds)
        self.assertIn("收支类型(recType)", kinds)
        self.assertIn("币种", kinds)
        rec_codes = {str(r["ID"]) for r in rows if r["映射类型"] == "收支类型(recType)"}
        self.assertEqual(rec_codes, {"1", "2", "3", "4", "5"})

    def test_observed_codes_are_recorded(self):
        rows = build_mapping_rows(make_lookups(), [make_flow(type="family", sourceSystem=30000)])
        types = {str(r["ID"]) for r in rows if r["映射类型"] == "记录类型(type)"}
        self.assertIn("family", types)
        sources = {str(r["ID"]) for r in rows if r["映射类型"] == "来源系统(sourceSystem)"}
        self.assertIn("30000", sources)
        family_row = next(r for r in rows if r["映射类型"] == "记录类型(type)" and r["ID"] == "family")
        self.assertIn("观测值", family_row["说明"])


class TestQuality(unittest.TestCase):
    def test_coverage_detects_unmapped(self):
        flows = [make_flow(), make_flow(id=2, accountId="999")]
        report = build_quality_report(flows, make_lookups(), [])
        account = report["映射覆盖率"]["账户"]
        self.assertEqual(account["有ID的记录数"], 2)
        self.assertEqual(account["未映射"], 1)
        self.assertEqual(account["未映射ID"][0]["ID"], "999")
        self.assertTrue(any("账户" in note for note in report["提示"]))

    def test_year_stats_mismatch_warning(self):
        stats = [{"bookId": 1, "year": 2026, "expected": 10, "fetched": 8, "pages": 1}]
        report = build_quality_report([make_flow()], make_lookups(), stats)
        self.assertFalse(report["年份抓取一致性"][0]["一致"])
        self.assertTrue(any("2026" in note for note in report["提示"]))


class TestDictionary(unittest.TestCase):
    def test_dictionary_covers_all_csv_columns(self):
        documented = {d["column"] for d in dictionary.FLOW_COLUMN_DOCS}
        self.assertEqual(documented, set(FLOW_COLUMNS))

    def test_render_markdown_has_sections(self):
        text = dictionary.render_field_dictionary_md()
        for section in ("输出文件一览", "flows.csv 列说明", "类型编码", "流水接口请求参数"):
            self.assertIn(section, text)

    def test_field_dictionary_rows(self):
        rows = dictionary.field_dictionary_rows()
        self.assertGreater(len(rows), len(FLOW_COLUMNS))
        self.assertEqual(
            set(rows[0].keys()),
            {"文件/范围", "字段", "来源", "类型", "含义"},
        )


if __name__ == "__main__":
    unittest.main()
