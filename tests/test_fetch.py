"""用内存归档和临时目录检验采集逻辑，单测不依赖网络。"""

import hashlib
import io
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import fetch


def make_archive(*extra):
    stream = io.BytesIO()
    with tarfile.open(mode="w:gz", fileobj=stream) as tar:
        names = ("pkg/__init__.py", "pkg/sub/core.py", "tests/test_pkg.py", "pkg/meta.txt")
        for path in names + extra:
            item = tarfile.TarInfo("demo-1.0.0/" + path)
            if path == "pkg/link.py":
                item.type = tarfile.SYMTYPE
                item.linkname = "../outside.py"
                tar.addfile(item)
            else:
                code = b"raise RuntimeError('must not execute')\n"
                item.size = len(code)
                tar.addfile(item, io.BytesIO(code))
    return stream.getvalue()


class FetchTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.data = make_archive()
        self.source = dict(
            project="Demo", version="1.0.0", date="2026-01-02",
            prefix="demo-1.0.0/pkg", root=".cache/Demo/1.0.0/demo",
            url="https://files.pythonhosted.org/packages/demo-1.0.0.tar.gz",
            sha256=hashlib.sha256(self.data).hexdigest(),
        )
        self.root = self.base / self.source["root"]

    def test_extract_package_only_and_reuse_cache(self):
        with patch.object(fetch, "download", return_value=self.data) as network:
            self.assertEqual(fetch.restore(self.source, self.base), 2)
            self.assertTrue((self.root / "sub/core.py").exists())
            self.assertFalse((self.root / "meta.txt").exists())
            self.assertEqual(fetch.restore(self.source, self.base, offline=True), 2)
            network.assert_called_once()

    def test_offline_missing(self):
        with patch.object(fetch, "download") as network, self.assertRaises(FileNotFoundError):
            fetch.restore(self.source, self.base, offline=True)
        network.assert_not_called()

    def test_wrong_digest_stops_before_writing(self):
        with patch.object(fetch, "download", return_value=b"bad"), self.assertRaises(ValueError):
            fetch.restore(self.source, self.base)
        self.assertFalse(self.root.exists())
        self.assertFalse((self.base / ".cache/archives/demo-1.0.0.tar.gz").exists())

    def test_extra_or_changed_files_stop_reuse(self):
        with patch.object(fetch, "download", return_value=self.data):
            fetch.restore(self.source, self.base)
        for path in ["sub/core.py", "other.py"]:
            with self.subTest(path=path):
                target = self.root / path
                original = target.read_bytes() if target.exists() else None
                target.write_bytes(b"local")
                with self.assertRaises(ValueError):
                    fetch.restore(self.source, self.base, offline=True)
                self.assertEqual(target.read_bytes(), b"local")
                if original is not None:
                    target.write_bytes(original)

    def test_reject_invalid_members(self):
        for path in ["../escape.py", "link.py", "sub/CORE.py", "AUX.py", "a\\b.py", "/abs.py"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                fetch.package_files(make_archive("pkg/" + path), self.source["prefix"])

    def test_manifest_cannot_redirect_writes(self):
        with self.assertRaises(ValueError):
            fetch.restore(dict(self.source, root="../demo"), self.base, offline=True)

    def test_check_release_date(self):
        file = dict(packagetype="sdist", url=self.source["url"],
                    digests={"sha256": self.source["sha256"]},
                    upload_time_iso_8601="2026-01-02T01:00:00Z")
        with patch.object(fetch, "download", return_value=json.dumps({"urls": [file]})):
            fetch.check_index(self.source)
            with self.assertRaises(ValueError):
                fetch.check_index(dict(self.source, date="2026-01-03"))


if __name__ == "__main__":
    unittest.main()
