"""Dependency discovery, checks and portable entrypoint smoke tests."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import portable_runtime as rt


class PortableTests(unittest.TestCase):
    def test_explicit_override(self):
        with patch.dict(os.environ,{"LOCALCUT_FFMPEG":"/my/ffmpeg"}),patch.object(rt.shutil,"which",return_value="/my/ffmpeg"):
            self.assertEqual(rt.find_ffmpeg(),str(Path("/my/ffmpeg").resolve()))
        with patch.dict(os.environ,{"LOCALCUT_FFMPEG":"/bad"}),patch.object(rt.shutil,"which",return_value=None):
            with self.assertRaises(RuntimeError):rt.find_ffmpeg()

    def test_saved_manual_selection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"selected.exe";p.write_bytes(b"test fixture")
            with patch.object(rt,"runtime_config",return_value=Path(d)/"settings"/"runtime.json"),patch.dict(os.environ,{"LOCALCUT_FFMPEG":""}),patch.object(rt,"FROZEN",True):
                rt.save_ffmpeg(p)
                self.assertEqual(rt.saved_ffmpeg(),str(p.resolve()))
                self.assertEqual(rt.find_ffmpeg(),str(p.resolve()))

    def test_frozen_external_or_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/("ffmpeg.exe" if os.name=="nt" else "ffmpeg");p.write_bytes(b"fixture")
            with patch.object(rt,"APP_DIR",Path(d)),patch.object(rt,"FROZEN",True),patch.object(rt,"saved_ffmpeg",return_value=""),patch.dict(os.environ,{"LOCALCUT_FFMPEG":""}):
                self.assertEqual(rt.find_ffmpeg(),str(p.resolve()))
                p.unlink()
                # Windows might discover genuine WinGet installations; isolate candidates.
                with patch.dict(os.environ,{"LOCALAPPDATA":d,"ProgramFiles":d}),patch.object(rt.shutil,"which",return_value=None):
                    with self.assertRaises(RuntimeError):rt.find_ffmpeg()

    def test_winget_unpacked_package_discovery(self):
        with tempfile.TemporaryDirectory() as d:
            local = Path(d)/"Local"
            program = Path(d)/"Programs"
            exe = local/"Microsoft"/"WinGet"/"Packages"/"Gyan.FFmpeg_fixture"/"ffmpeg-release"/"bin"/"ffmpeg.exe"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"fixture")
            unrelated = local/"Microsoft"/"WinGet"/"Packages"/"Other.FFmpeg_fixture"/"bin"/"ffmpeg.exe"
            unrelated.parent.mkdir(parents=True); unrelated.touch()
            paths = list(rt.windows_install_candidates(local, program, "ffmpeg.exe"))
            self.assertIn(exe, paths)
            self.assertNotIn(unrelated, paths)

    def test_compatible_fallback_and_override(self):
        with patch.object(rt, "ffmpeg_candidates", return_value=iter(["old", "valid"])), patch.object(rt, "validate_ffmpeg", side_effect=[RuntimeError("incompatible"), "valid"]):
            self.assertEqual(rt.find_compatible_ffmpeg(), "valid")
        with patch.object(rt, "ffmpeg_candidates", return_value=iter(["old"])), patch.object(rt, "validate_ffmpeg", side_effect=RuntimeError("incompatible")):
            with self.assertRaisesRegex(RuntimeError, "incompatible"):
                rt.find_compatible_ffmpeg()

    def test_edition_names(self):
        with patch.object(rt, "FROZEN", False):
            self.assertEqual(rt.edition_label(), "Source Edition")
        with patch.object(rt, "FROZEN", True):
            with patch.object(rt, "ai_engine_available", return_value=False):
                self.assertEqual(rt.edition_label(), "Standard + optional AI")
            with patch.object(rt, "ai_engine_available", return_value=True):
                self.assertEqual(rt.edition_label(), "Standard + optional AI")

    def test_required_encoders(self):
        result=subprocess.CompletedProcess([],0," V..... libx264 H.264\n A..... aac AAC\n","")
        with patch.object(rt.subprocess,"run",return_value=result):
            self.assertEqual(rt.validate_ffmpeg("ffmpeg"),"ffmpeg")
        result=subprocess.CompletedProcess([],0," V..... h264_other\n A..... aac AAC\n","")
        with patch.object(rt.subprocess,"run",return_value=result):
            with self.assertRaisesRegex(RuntimeError,"libx264"):rt.validate_ffmpeg("ffmpeg")

    def test_real_ffmpeg_encoders(self):
        self.assertTrue(rt.validate_ffmpeg(rt.find_ffmpeg()))


if __name__=="__main__":unittest.main()
