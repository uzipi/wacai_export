"""输出层测试：CSV/JSON 写出、索引与 SHA256 校验。

运行::

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import csv
import json
import os
import tempfile
import unittest

from wacai_export.writers import OutputWriter, sha256_file


class TestOutputWriter(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.out_dir = self._tmp.name
        self.writer = OutputWriter(out_dir=self.out_dir, save_raw=True)

    def tearDown(self):
        self._tmp.cleanup()

    def test_csv_has_bom_and_header(self):
        path = self.writer.csv(
            "demo.csv",
            ["列A", "列B"],
            [{"列A": "中文", "列B": 1}],
            "测试用",
        )
        with open(path, "rb") as fh:
            self.assertTrue(fh.read(3) == b"\xef\xbb\xbf")
        with open(path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(rows[0]["列A"], "中文")
        self.assertEqual(rows[0]["列B"], "1")

    def test_json_keeps_chinese(self):
        path = self.writer.json("demo.json", {"名称": "午餐"}, "测试用")
        with open(path, encoding="utf-8") as fh:
            content = fh.read()
        self.assertIn("午餐", content)

    def test_raw_sink_writes_file(self):
        self.writer.raw("sample.json", {"code": 0})
        self.assertTrue(os.path.exists(os.path.join(self.out_dir, "raw", "sample.json")))
        self.assertEqual(self.writer.raw_count, 1)

    def test_index_contains_checksums(self):
        path = self.writer.csv("demo.csv", ["A"], [{"A": 1}], "测试用")
        self.writer.write_index({"token": "***"}, {"流水总数": 1})
        with open(os.path.join(self.out_dir, "index.json"), encoding="utf-8") as fh:
            index = json.load(fh)
        entry = index["文件清单"][0]
        self.assertEqual(entry["文件"], "demo.csv")
        self.assertEqual(entry["行数"], 1)
        self.assertEqual(entry["SHA256"], sha256_file(path))
        self.assertEqual(index["运行参数"]["token"], "***")

    def test_index_md_lists_files(self):
        self.writer.text("README_DEMO.md", "# 标题", "测试用")
        self.writer.write_index({}, {"流水总数": 0})
        with open(os.path.join(self.out_dir, "INDEX.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("README_DEMO.md", text)
        self.assertIn("怎么用这些文件", text)

    def test_no_raw_mode(self):
        writer = OutputWriter(out_dir=os.path.join(self.out_dir, "sub"), save_raw=False)
        writer.raw("x.json", {"code": 0})
        self.assertFalse(os.path.exists(os.path.join(self.out_dir, "sub", "raw")))


if __name__ == "__main__":
    unittest.main()
