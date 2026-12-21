"""Test release packaging with synthetic placeholder files, not a Windows build."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import package_release as pkg


class PackageTests(unittest.TestCase):
    def setUp(self):
        # Source archive validation has separate hermetic tests; these fixtures
        # contain no real upstream license archives or runtime executables.
        mock = patch.object(pkg, "verify_native_notices", return_value={})
        mock.start()
        self.addCleanup(mock.stop)
        notices = patch.object(pkg, "license_review", return_value={"status": "fixture"})
        notices.start()
        self.addCleanup(notices.stop)

    def fixture(self, root, mode="core"):
        root.mkdir()
        (root/"_internal").mkdir()
        (root/"ThirdPartyNotices").mkdir()
        for name in ("LocalCut-Studio.exe", "LICENSE", "PORTABLE.md", "THIRD_PARTY.md", "DISTRIBUTION_REVIEW.md", "START_LOCALCUT.bat", "WINDOWS_RUNTIME_TERMS.md", "WINDOWS_BINARY_TERMS.txt", "THIRD_PARTY_CREDITS.md",
                     "_internal/python314.dll"):
            (root/name).write_bytes(b"test placeholder")
        (root/"ThirdPartyNotices/NativeSources").mkdir()
        (root/"ThirdPartyNotices/NativeSources/manifest.json").write_text("{}")
        (root/"ThirdPartyNotices/installed-packages.json").write_text('[{"package":"Pillow","version":"13.0.0"}]')
        (root/"ThirdPartyNotices/dependency-audit.json").write_text('{"dependencies":[{"name":"pillow","version":"13.0.0","vulns":[]}]}')
        native = [{"path": name, "sha256": hashlib.sha256((root/name).read_bytes()).hexdigest()}
                  for name in ("LocalCut-Studio.exe", "_internal/python314.dll")]
        (root/"ThirdPartyNotices/windows-runtime-evidence.json").write_text(
            json.dumps({"policy": "external Microsoft VC++ Redistributable x64", "native": native}))
        if mode == "full":
            (root/"_internal/av").mkdir()
            (root/"_internal/av/avcodec.dll").write_bytes(b"native placeholder")

    def test_package_checksum_and_review(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d)/"app", Path(d)/"output"
            self.fixture(root)
            archive, checksum, review = pkg.package(root, out, "core")
            self.assertIn("Standard-CANDIDATE", archive.name)
            self.assertEqual(checksum.read_text().split()[0], hashlib.sha256(archive.read_bytes()).hexdigest())
            with ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("LocalCut-Studio/LocalCut-Studio.exe", z.namelist())
                self.assertIn("LocalCut-Studio/_internal/python314.dll", z.namelist())
            with ZipFile(review) as z:
                self.assertNotIn("LocalCut-Studio.exe", z.namelist())
                report = json.loads(z.read("binary-inventory.json"))
                self.assertEqual(report["build"]["release_status"], "review-required")
                self.assertTrue(any(f["path"] == "_internal/python314.dll" for f in report["files"]))
            from verify_release import verify
            self.assertEqual(verify(archive, review)["sha256"], checksum.read_text().split()[0])
            with self.assertRaisesRegex(ValueError, "checksum"):
                archive.write_bytes(archive.read_bytes()+b"changed")
                verify(archive, review)
            self.assertFalse((out/"archive.tmp").exists())

    def test_audit_rejects_mismatched_or_vulnerable_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d)/"app", Path(d)/"output"
            self.fixture(root)
            audit=root/"ThirdPartyNotices/dependency-audit.json"
            audit.write_text('{"dependencies":[{"name":"pillow","version":"12.0.0","vulns":[]}]}')
            with self.assertRaisesRegex(ValueError,"inventory differ"):
                pkg.package(root,out,"core")
            audit.write_text('{"dependencies":[{"name":"pillow","version":"13.0.0","vulns":[{"id":"test"}]}]}')
            with self.assertRaisesRegex(ValueError,"Vulnerable"):
                pkg.package(root,out,"core")
            self.assertFalse(out.exists())

    def test_ai_and_guardrails(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d)/"app", Path(d)/"output"
            self.fixture(root, "full")
            with self.assertRaisesRegex(ValueError,"unexpectedly bundled"):
                pkg.package(root, out, "core")
            with self.assertRaisesRegex(ValueError,"retired"):
                pkg.package(root,out,"full")
            (root/"_internal/av/avcodec.dll").unlink()
            (root/"_internal/av").rmdir()
            (root/"_internal/ffmpeg.exe").write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError,"Unexpected external"):
                pkg.package(root, out, "core")
            (root/"_internal/ffmpeg.exe").unlink()
            (root/"private-project.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"Unexpected build-root"):
                pkg.package(root, out, "core")
            with self.assertRaisesRegex(ValueError,"outside"):
                pkg.package(root, root/"output", "core")

    def test_external_crt_and_provenance_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d)/"app", Path(d)/"output"
            self.fixture(root)
            crt=root/"_internal/VCRUNTIME140.dll"
            crt.write_bytes(b"placeholder")
            with self.assertRaisesRegex(ValueError,"Microsoft app-local runtime"):
                pkg.package(root,out,"core")
            crt.unlink()
            (root/"_internal/python314.dll").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"provenance inventory differs"):
                pkg.package(root,out,"core")
            self.assertFalse(out.exists())

    def test_pyav_metadata_cache_omitted_without_deleting(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d)/"app", Path(d)/"output"
            self.fixture(root, "full")
            rel = "_internal/av-15.1.0.dist-info/licenses/__pycache__/AUTHORS.cpython-312.pyc"
            cached = root/rel
            cached.parent.mkdir(parents=True)
            cached.write_bytes(b"fixture bytecode")
            license_path = cached.parent.parent/"LICENSE.txt"
            license_path.write_text("license fixture")
            actual_source = root/"_internal/av/example.py"
            actual_source.write_text("x=1")
            runtime_cache = actual_source.parent/"__pycache__"/"example.cpython-312.pyc"
            runtime_cache.parent.mkdir()
            runtime_cache.write_bytes(b"fixture bytecode")
            excluded=[]
            files=pkg.inventory(root,excluded)
            paths={f["path"] for f in files}
            self.assertTrue(cached.is_file())
            self.assertTrue(runtime_cache.is_file())
            self.assertNotIn(rel,paths)
            self.assertNotIn(runtime_cache.relative_to(root).as_posix(),paths)
            self.assertIn(license_path.relative_to(root).as_posix(),paths)
            self.assertIn(actual_source.relative_to(root).as_posix(),paths)
            self.assertCountEqual(excluded,[rel,runtime_cache.relative_to(root).as_posix()])
            (cached.parent/"unexpected.txt").write_text("not cached bytecode")
            with self.assertRaisesRegex(ValueError,"Unexpected cache"):
                pkg.inventory(root)

    def test_orphan_runtime_cache_and_private_cache_still_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/"app"
            self.fixture(root,"full")
            orphan = root/"_internal/av/__pycache__/orphan.cpython-312.pyc"
            orphan.parent.mkdir()
            orphan.write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError,"Unexpected cache"):
                pkg.inventory(root)
            orphan.unlink()
            private = root/"_internal/ai_cache/av-15.1.0.dist-info/licenses/__pycache__/AUTHORS.cpython-312.pyc"
            private.parent.mkdir(parents=True)
            private.write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError,"Unexpected cache"):
                pkg.inventory(root)
