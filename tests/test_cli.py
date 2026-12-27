"""在临时目录执行端到端测试，不联网。"""

import csv
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evoscope.__main__ import main


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / "output"

    def cli(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([*args, "--out", str(self.dest)])

    def test_scan_then_offline_replay(self):
        for version, code in [("v1", "return x"), ("v2", "return x if x else 0")]:
            path = self.root / version
            path.mkdir()
            (path / "test.py").write_text(f"raise SystemExit\ndef f(x): {code}")
        self.assertEqual(self.cli("scan", f"v1={self.root/'v1'}", f"v2={self.root/'v2'}"), 0)
        self.assertTrue((self.dest / "index.html").is_file())
        saved = self.dest / "snapshots.json"
        with (self.dest / "changes.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(next(csv.DictReader(f))["enter"], "0")
        self.assertEqual(self.cli("replay", "--input", str(saved), "--threshold", "2"), 0)
        with (self.dest / "changes.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(next(csv.DictReader(f))["enter"], "1")

    def test_invalid_input(self):
        for pair in ["wrong", "=demo", "a=", f"a={self.root}"]:
            self.assertEqual(self.cli("scan", pair), 2)
        self.assertEqual(self.cli("replay", "--threshold", "0"), 2)

    def test_syntax_errors(self):
        (self.root / "x.py").write_text("???")
        self.assertEqual(self.cli("scan", f"v={self.root}", "--strict"), 2)
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.cli("scan", f"v={self.root}"), 0)
        s = json.loads((self.dest / "snapshots.json").read_text(encoding="utf-8"))
        self.assertEqual(len(s["snapshots"][0]["errors"]), 1)
