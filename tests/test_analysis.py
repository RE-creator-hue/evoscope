"""用已知数值独立检查配对、阈值、空样本和输入隔离。"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from evoscope.analysis import analyze, diff, match, scan, summarize


def item(name, score, signature="sig", path="sample.py"):
    return dict(id=path + "::" + name, path=path, kind="function",
                complexity=score, body_hash=signature, has_docstring=False, lineno=1)


def snapshot(version, functions, name="demo"):
    return dict(project=name, version=version, functions=functions, files=1, errors=[])


class EvolutionTests(unittest.TestCase):
    def test_threshold_and_nearest_rank(self):
        s = snapshot("1", [item(str(i), i) for i in range(1, 11)])
        row = summarize(s, 10)
        self.assertEqual((row["high"], row["high_pct"], row["p90"]), (1, 10.0, 9))
        self.assertEqual((row["median"], row["decisions"]), (5.5, 45))

    def test_empty(self):
        row = summarize(snapshot("1", []), 10)
        self.assertIsNone(row["high_pct"])
        self.assertIsNone(row["median"])
        self.assertEqual(row["high"], 0)

    def test_pairing_conserves_high_count(self):
        left = snapshot("a", [item("a", 9, "a"), item("b", 17, "b"), item("c", 13, "c")])
        right = snapshot("b", [item("a", 10, "d"), item("b", 3, "e"),
                               item("d", 14, "f"), item("e", 11, "g")])
        stats, rows = diff(left, right, 10)
        self.assertEqual((stats["matched"], stats["enter"], stats["exit"]), (2, 1, 1))
        self.assertEqual((stats["high_left"], stats["high_right"]), (1, 2))
        self.assertEqual(sum(r["high_delta"] for r in rows), 1)
        self.assertEqual([r["delta"] for r in rows], [1, -14, None, None, None])

    def test_rename_is_conservative(self):
        a, b = item("a", 1), item("b", 1)
        self.assertEqual(list(match([a], [b]))[0][2], "rename_candidate")
        for left, right in [([a, item("x", 1)], [b]), ([a], [b, item("x", 1)]),
                            ([a], [item("b", 1, path="other.py")])]:
            self.assertFalse(any(x and y for x, y, _ in match(left, right)))

    def test_duplicate_id(self):
        a = item("x", 2)
        with self.assertRaises(ValueError):
            list(match([a, a], []))

    def test_interleaved_projects(self):
        data = analyze([snapshot("v1", []), snapshot("v1", [], "else"),
                        snapshot("v2", [])], 7)
        self.assertEqual(len(data["changes"]), 1)
        self.assertEqual(len(data["sensitivity"]), 12)
        with self.assertRaises(ValueError):
            analyze([snapshot("1", []), snapshot("1", [])], 10)
        with self.assertRaises(ValueError):
            diff(snapshot("1", []), snapshot("2", [], "other"), 10)

    def test_declared_encoding_and_broken_source(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "ok.py").write_bytes(b"# coding: latin-1\ndef x(): return 'caf\\xe9'\n".replace(b"\\xe9", bytes([233])))
            (root / "bad.py").write_text("def broken(:", encoding="utf-8")
            (root / ".venv").mkdir()
            (root / ".venv" / "skip.py").write_text("def skipped(): pass")
            data = scan("demo", "1", root)
            self.assertEqual(data["files"], 2)
            self.assertEqual(data["functions"][0]["id"], "ok.py::x")
            self.assertEqual(data["errors"][0]["path"], "bad.py")
