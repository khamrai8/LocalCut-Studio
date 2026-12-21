import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest
from zipfile import ZipFile
import source_release


class SourceReleaseTests(unittest.TestCase):
    def test_only_explicit_allowlisted_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/"source"
            root.mkdir()
            (root/"LICENSE").write_text("license fixture")
            (root/"private.mp4").write_bytes(b"private")
            (root/"private.exe").write_bytes(b"runtime")
            with patch.object(source_release, "FILES", ["LICENSE"]):
                zip_path, checksum = source_release.build(root, Path(d)/"output")
            with ZipFile(zip_path) as z:
                self.assertEqual(z.namelist(), ["LocalCut-Studio/LICENSE"])
            self.assertIn(zip_path.name, checksum.read_text())

    def test_source_audit_version_gate(self):
        import json
        from release_guard import validate_source_audit
        with tempfile.TemporaryDirectory() as d:
            report = Path(d)/"audit.json"
            report.write_text(json.dumps({"dependencies": [
                {"name": "pillow", "version": "13.0.0", "vulns": []}
            ]}))
            validate_source_audit(report, [("Pillow", "13.0.0")])
            with self.assertRaisesRegex(ValueError, "changed since audit"):
                validate_source_audit(report, [("Pillow", "13.0.1")])
            report.write_text(json.dumps({"dependencies": [
                {"name": "pillow", "version": "13.0.0", "vulns": [{"id": "fixture"}]}
            ]}))
            with self.assertRaisesRegex(ValueError, "Vulnerable"):
                validate_source_audit(report, [("Pillow", "13.0.0")])
