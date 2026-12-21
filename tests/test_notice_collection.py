"""Regression for Windows packaging/licenses/__pycache__ collection failure."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import collect_notices as notices
from package_release import inventory

class NoticeTests(unittest.TestCase):
    def test_filter(self):
        for item in ("packaging/licenses/__pycache__/__init__.cpython-312.pyc",
                     "packaging/licenses/__init__.py", "packaging/licenses/_spdx.py",
                     "package/licenses/example.dll", "package/licenses/other.pyo"):
            self.assertFalse(notices.is_notice(item), item)
        for item in ("packaging-1.dist-info/licenses/LICENSE",
                     "packaging-1.dist-info/licenses/LICENSE.APACHE",
                     "package/licenses/zlib.txt", "LICENSE.txt", "license.terms"):
            self.assertTrue(notices.is_notice(item), item)

    def test_rebuild_removes_stale_cache_and_preserves_notice(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            app = root/"LocalCut-Studio"
            out = app/"ThirdPartyNotices"
            old = out/"packaging/packaging/licenses/__pycache__/__init__.cpython-312.pyc"
            old.parent.mkdir(parents=True)
            old.write_bytes(b"cache")
            (out/"installed-packages.json").write_text("[]")
            (out/"REVIEW_REQUIRED.txt").write_text("generated")
            wheel = root/"wheel"
            items = ["packaging/licenses/__pycache__/__init__.cpython-312.pyc",
                     "packaging/licenses/__init__.py",
                     "packaging-1.dist-info/licenses/LICENSE.APACHE"]
            for item in items:
                target = wheel/item
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("fixture")
            dist = SimpleNamespace(metadata={"Name":"packaging", "License":"test"},
                                   version="1", files=items,
                                   locate_file=lambda item:wheel/item)
            with patch.object(notices.md,"distributions",return_value=[dist]), patch.object(notices.sys,"base_prefix",str(root/"fake-python")):
                notices.collect(out)
            self.assertFalse(old.exists())
            self.assertTrue((out/"packaging/packaging-1.dist-info/licenses/LICENSE.APACHE").is_file())
            results = inventory(app)
            self.assertTrue(all("__pycache__" not in row["path"] for row in results))
            self.assertEqual(len(json.loads((out/"installed-packages.json").read_text())[0]["notice_files"]),1)
            self.assertFalse(any(app.glob(".localcut-notices-*")))

    def test_unrecognized_directory_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"ThirdPartyNotices"
            out.mkdir()
            keep = out/"user.txt";keep.write_text("keep")
            with self.assertRaises(ValueError):
                notices.collect(out)
            self.assertEqual(keep.read_text(),"keep")
