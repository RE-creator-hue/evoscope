"""固定样本回归测试。对随仓库保存的记录进行复算，不下载、安装第三方库。"""

import json
from pathlib import Path
import unittest

from evoscope.analysis import analyze

BASE = Path(__file__).resolve().parents[1]


class ReferenceStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((BASE / "results/snapshots.json").read_bytes())
        cls.samples = data["snapshots"]
        cls.tables = analyze(cls.samples, 10)

    def test_sample_counts(self):
        rows = self.tables["summary"]
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(s["files"] for s in rows), 197)
        self.assertFalse(any(s["errors"] for s in rows))
        self.assertEqual(sum(s["functions"] for s in rows), 2789)
        self.assertEqual([s["high"] for s in rows], [14, 15, 15, 14, 15, 14, 13, 12, 11, 11])

    def test_function_arithmetic(self):
        names = ("branch", "loop", "handler", "boolean", "comprehension", "case")
        for s in self.samples:
            self.assertEqual(len(s["functions"]), len({f["id"] for f in s["functions"]}))
            for f in s["functions"]:
                self.assertEqual(f["complexity"], 1 + sum(f[name] for name in names))
                self.assertEqual(f["span"], f["end_lineno"] - f["lineno"] + 1)

    def test_flow_balance(self):
        counts = {(s["project"], s["version"]): s for s in self.tables["summary"]}
        self.assertEqual(len(self.tables["changes"]), 8)
        for t in self.tables["changes"]:
            old = counts[t["project"], t["previous"]]
            new = counts[t["project"], t["version"]]
            self.assertEqual(t["matched"] + t["left_only"], old["functions"])
            self.assertEqual(t["matched"] + t["right_only"], new["functions"])
            self.assertEqual(new["high"] - old["high"],
                             t["enter"] - t["exit"] + t["high_right"] - t["high_left"])

    def test_case_studies(self):
        rows = self.tables["transitions"]
        for name, version, v1, v2 in [
            ("models.py::Response.iter_lines", "2.28.2", 10, 9),
            ("helpers.py::send_file", "2.0.3", 31, 1),
            ("blueprints.py::Blueprint.register", "2.0.3", 6, 23),
        ]:
            row, = [r for r in rows if r["new_id"] == name and r["version"] == version]
            self.assertEqual((row["before"], row["after"]), (v1, v2))

    def test_threshold_sensitivity(self):
        for cutoff, high in [(8, [22, 17]), (10, [14, 11]), (12, [8, 10])]:
            self.assertEqual([s["high"] for s in self.tables["sensitivity"]
                              if s["project"] == "Flask" and s["threshold"] == cutoff
                              and s["version"] in ("1.0.4", "3.0.3")], high)
