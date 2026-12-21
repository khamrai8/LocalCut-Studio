"""Offline regression: no package/model downloads or real cloud calls."""
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import ai_runtime as rt
from ai_worker import split_units
import smart_editor as smart
import release_guard as guard

class AddOnTests(unittest.TestCase):
    def test_ready_marker_and_path_validation(self):
        with tempfile.TemporaryDirectory() as d, patch.object(rt,"runtime_root",return_value=Path(d)):
            root=Path(d)
            (root/"active.json").write_text('{"environment":"../other"}')
            self.assertIsNone(rt.active_python())
            env=root/("env-"+"a"*32); p=rt.env_python(env)
            p.parent.mkdir(parents=True);p.touch()
            (root/"active.json").write_text(json.dumps({"environment":env.name}))
            self.assertIsNone(rt.active_python())
            (env/"ready.json").write_text("{}")
            self.assertEqual(rt.active_python(),p)

    def test_install_transaction(self):
        with tempfile.TemporaryDirectory() as d, patch.object(rt,"runtime_root",return_value=Path(d)):
            root=Path(d)
            old=root/("env-"+"a"*32); oldpy=rt.env_python(old)
            oldpy.parent.mkdir(parents=True);oldpy.touch()
            (old/"ready.json").write_text("{}")
            (root/"active.json").write_text(json.dumps({"environment":old.name}))
            calls=[]
            def fake(args,*a,**kw):
                calls.append((args,kw))
                if "venv" in args:
                    folder=Path(args[-1]);p=rt.env_python(folder)
                    p.parent.mkdir(parents=True);p.touch()
                if "--output" in args:
                    Path(args[-1]).write_text('{"dependencies":[{"name":"x","version":"1","vulns":[]}]}')
                return ""
            with patch.object(rt,"external_run",side_effect=fake), patch.object(rt,"run_worker",side_effect=RuntimeError("bad native")):
                with self.assertRaisesRegex(RuntimeError,"bad native"):
                    rt.install(lambda x:None,python=Path(d)/"python.exe")
                self.assertEqual(rt.active_python(),oldpy)
                self.assertEqual(list(root.glob("env-*")),[old])
            with patch.object(rt,"external_run",side_effect=fake), patch.object(rt,"run_worker",return_value={"ok":True}):
                rt.install(lambda x:None,python=Path(d)/"python.exe")
                self.assertNotEqual(rt.active_python(),oldpy)
                self.assertTrue(oldpy.is_file())
                self.assertFalse(list(root.glob("audit-*")))
                self.assertTrue(any("--only-binary=:all:" in args for args,_ in calls))

    def test_offline_env(self):
        with patch.dict(os.environ,{"PYTHONPATH":"bad","PIP_EXTRA_INDEX_URL":"bad","HF_TOKEN":"secret"}):
            env=rt.clean_env()
            self.assertNotIn("PYTHONPATH",env)
            self.assertNotIn("PIP_EXTRA_INDEX_URL",env)
            self.assertNotIn("HF_TOKEN",env)
            self.assertEqual(env["HF_HUB_OFFLINE"],"1")

    def test_model_guard(self):
        with patch.object(smart,"request",side_effect=[{"models":[{"name":"qwen3:4b","size":123}]},{"remote_host":"example.com"}]):
            with self.assertRaisesRegex(ValueError,"Cloud"):
                smart.require_local_model("qwen3:4b")
        with patch.object(smart,"request",side_effect=[{"models":[{"name":"qwen3:4b","size":123}]},{}]):
            smart.require_local_model("qwen3:4b")
        with self.assertRaisesRegex(ValueError,"configured local"):
            smart.require_local_model("cloud")

    def test_worker_units(self):
        seg=SimpleNamespace(words=[SimpleNamespace(start=0,end=.6,word="안녕하세요."),
                                    SimpleNamespace(start=.6,end=1.3,word=" 감사합니다.")],text="")
        units=split_units([seg])
        self.assertEqual([x["text"] for x in units],["안녕하세요."," 감사합니다."])
        self.assertEqual(smart.validate_units(units,1.5),units)
        units[1]["end"]=float("nan")
        with self.assertRaisesRegex(ValueError,"timing"):
            smart.validate_units(units,1.5)

    def test_no_redirect(self):
        with self.assertRaises(Exception):
            smart.NoRedirect().redirect_request(SimpleNamespace(full_url="http://127.0.0.1:11434/api/chat"),None,302,"",{},"https://example.com")

class SecurityTests(unittest.TestCase):
    def test_native_ssl(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"libcrypto-3.dll"
            p.write_bytes(b"\x00OpenSSL 3.0.15 5 Sep 2024\x00")
            with self.assertRaisesRegex(ValueError,"Unsupported"):
                guard.native_ssl_versions(p)
            p.write_bytes(b"\x00OpenSSL 3.5.10 1 Dec 2026\x00")
            self.assertEqual(guard.native_ssl_versions(p),[(3,5,10)])
            ssl=root/"libssl-3.dll";ssl.touch()
            self.assertEqual(guard.native_ssl_versions(ssl),[(3,5,10)])
            old=root/"libcrypto-1_1-x64.dll";old.touch()
            with self.assertRaisesRegex(ValueError,"Legacy"):
                guard.native_ssl_versions(old)
            p.unlink()
            with self.assertRaisesRegex(ValueError,"Unidentified"):
                guard.native_ssl_versions(ssl)

    def test_native_ai_paths(self):
        for p in ("_internal/av.libs/test.dll","_internal/CTranslate2-4.9.dist-info/license","_internal/libx264-165.dll",
                  "_internal/faster_whisper/assets/silero_vad.onnx","_internal/cudnn64_9.dll"):
            self.assertTrue(guard.is_ai_path(p),p)
        self.assertFalse(guard.is_ai_path("_internal/ai_worker.py"))

    def test_audit_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"audit.json"
            for entry in ({"name":"x","version":"1","vulns":[{"id":"CVE-test"}]},
                          {"name":"x","version":"1","skip_reason":"not checked"}):
                p.write_text(json.dumps({"dependencies":[entry]}))
                with self.assertRaisesRegex(ValueError,"Vulnerable"):
                    guard.validate_audit(p)
            p.write_text('{"dependencies":[{"name":"x","version":"1","vulns":[]}]}')
            self.assertIsNotNone(guard.validate_audit(p))

if __name__=="__main__":
    unittest.main()
