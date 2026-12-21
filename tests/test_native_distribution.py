"""Hermetic tests for the version-specific notice and external-CRT pipeline."""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

import native_notices as n
import prepare_windows_distribution as prep


def tar_bytes(root, docs, mode="w:gz"):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode=mode) as tf:
        for name, data in docs.items():
            info = tarfile.TarInfo(root + "/" + name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


LICENSE = b"Copyright Test fixture. Permission to use this fixture.\n"
HACL_HEADER = (b"/* MIT License\n * Copyright (c) Test fixture\n"
               b" * Permission is hereby granted to use this fixture.\n"
               b" * The above copyright notice must remain.\n"
               b" * THE SOFTWARE IS PROVIDED AS IS; no author is LIABLE.\n */\n")
HACL_DOCS = {"Modules/_hacl/"+name: HACL_HEADER+b"int main(void) {return 0;}\n"
             for name in n.HACL_REQUIRED}


class NativeNoticeTests(unittest.TestCase):
    def test_read_only_safe_archive_members(self):
        data = tar_bytes("source-1", {"LICENSE.txt": LICENSE,
                         "libtommath/LICENSE": LICENSE,
                         "evil/../../LICENSE": b"should never copy",
                         "LICENSE.exe": b"not a real license",
                         "src/main.c": b"int main(void){return 0;}"})
        root, docs = n.dep_docs(data)
        self.assertEqual(root, "source-1")
        self.assertEqual(set(docs), {"LICENSE.txt", "libtommath/LICENSE"})

    def test_no_license_fails(self):
        with self.assertRaisesRegex(ValueError, "No license"):
            n.dep_docs(tar_bytes("source", {"AUTHORS": LICENSE}))

    def test_mpdecimal_copyright_contains_bsd_terms(self):
        # Synthetic structural fixture: COPYRIGHT.txt is not named LICENSE.
        # Cover whitespace wrapping and Windows line endings.
        bsd = (
            b"Copyright fixture.\r\n"
            b"Redistribution and use in source and binary forms, with\r\n"
            b"or without modification, are permitted.\r\n"
            b"Redistributions of source code: retain the notice.\r\n"
            b"Redistributions in binary form: include the disclaimer.\r\n"
            b"No warranties are offered. Authors are not liable.\r\n"
        )
        root, docs = n.dep_docs(tar_bytes("cpython-source-deps-mpdecimal-4.0.0",
                                 {"COPYRIGHT.txt": bsd, "AUTHORS": LICENSE}))
        self.assertEqual(root, "cpython-source-deps-mpdecimal-4.0.0")
        self.assertEqual(docs["COPYRIGHT.txt"], bsd)

    def test_bare_copyright_is_not_a_license(self):
        with self.assertRaisesRegex(ValueError, "No license.*COPYRIGHT.txt"):
            n.dep_docs(tar_bytes("source", {"COPYRIGHT.txt": b"Copyright fixture. All rights reserved."}))

    def test_collect_and_verify_all_sources(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"ThirdPartyNotices"
            out.mkdir()
            (out/"installed-packages.json").write_text("[]")
            py = tar_bytes("Python-3.14.11", {"LICENSE": LICENSE, "Doc/license.rst": LICENSE,
                                             "Modules/expat/COPYING": LICENSE, **HACL_DOCS})
            dep = tar_bytes("source-1", {"LICENSE": LICENSE})
            sha = n.digest(py)
            bsd = (b"Copyright fixture. Redistribution and use in source and binary forms are permitted. "
                   b"Redistributions of source code and redistributions in binary form retain this disclaimer. "
                   b"No warranties, authors not liable.")
            mp = tar_bytes("mpdecimal-4.0.0", {"COPYRIGHT.txt": bsd})
            ps = {"mpdecimal": ("mpdecimal-test", "https://github.com/example/mpdecimal", n.digest(mp)),
                  "openssl": ("openssl-test", "https://github.com/example/source", n.digest(dep)),
                  "tcl": ("tcl-test", "https://github.com/example/tcl", n.digest(dep))}
            def fake(url, cache, expected_sha=None):
                raw = py if url == n.PYTHON_SOURCE_URL else (mp if url.endswith("/mpdecimal") else dep)
                return raw, {"url": url, "sha256": n.digest(raw), "published_sha256_verified": True}
            with patch.object(n, "PYTHON_SOURCE_SHA",sha), patch.object(n, "DEP_SOURCES",ps):
                report = n.collect(out, Path(d)/"cache", fetcher=fake)
                self.assertEqual(n.verify(out), report)
                self.assertEqual((out/"NativeSources/mpdecimal/COPYRIGHT.txt").read_bytes(), bsd)
                path = out/"NativeSources/openssl/LICENSE"
                self.assertEqual(path.read_bytes(), LICENSE)
                path.write_bytes(b"tampering")
                with self.assertRaisesRegex(ValueError, "file mismatch"):
                    n.verify(out)

    def test_hacl_header_collection_and_fail_closed(self):
        docs = {"LICENSE": LICENSE, "Doc/license.rst": LICENSE, **HACL_DOCS}
        result = n.python_docs(tar_bytes("Python-3.14.11", docs))
        for key in HACL_DOCS:
            self.assertEqual(result[key+".LICENSE.txt"], HACL_HEADER)
            self.assertNotIn(b"int main", result[key+".LICENSE.txt"])
        docs.pop(next(iter(HACL_DOCS)))
        with self.assertRaisesRegex(ValueError, "Missing complete vendored HACL"):
            n.python_docs(tar_bytes("Python-3.14.11", docs))

    def test_bad_source_hash_does_not_commit(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"ThirdPartyNotices"
            out.mkdir()
            (out/"installed-packages.json").write_text("[]")
            def fake(*a, **kw):
                return b"incorrect", {}
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                n.collect(out, Path(d)/"cache", fetcher=fake)
            self.assertFalse((out/"NativeSources").exists())

    def test_official_source_urls_and_gzip_404_xz_fallback(self):
        self.assertEqual(n.PYTHON_SOURCE_URL,
                         "https://www.python.org/ftp/python/3.14.11/Python-3.14.11.tgz")
        self.assertEqual(n.PYTHON_SOURCE_XZ_URL,
                         "https://www.python.org/ftp/python/3.14.11/Python-3.14.11.tar.xz")
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "ThirdPartyNotices"
            out.mkdir()
            (out / "installed-packages.json").write_text("[]")
            py = tar_bytes("Python-3.14.11", {"LICENSE": LICENSE, "Doc/license.rst": LICENSE, **HACL_DOCS}, mode="w:xz")
            calls = []
            def fake(url, cache, expected_sha=None):
                calls.append(url)
                if url == n.PYTHON_SOURCE_URL:
                    raise HTTPError(url, 404, "Not found", None, None)
                self.assertEqual(expected_sha, n.digest(py))
                return py, {"url": url, "sha256": n.digest(py), "published_sha256_verified": True}
            with patch.object(n, "PYTHON_SOURCE_XZ_SHA", n.digest(py)), patch.object(n, "DEP_SOURCES", {}):
                report = n.collect(out, Path(d)/"cache", fetcher=fake)
                self.assertEqual(n.verify(out), report)
                self.assertEqual(calls, [n.PYTHON_SOURCE_URL, n.PYTHON_SOURCE_XZ_URL])
                self.assertEqual(report["sources"][0]["sha256"], n.digest(py))

    def test_source_checksum_failure_never_falls_back(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "ThirdPartyNotices"
            out.mkdir()
            (out / "installed-packages.json").write_text("[]")
            calls = []
            def fail(url, cache, expected_sha=None):
                calls.append(url)
                raise ValueError("Published source SHA-256 mismatch")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                n.collect(out, Path(d)/"cache", fetcher=fail)
            self.assertEqual(calls, [n.PYTHON_SOURCE_URL])
            self.assertFalse((out/"NativeSources").exists())

    def test_reject_unapproved_urls(self):
        self.assertFalse(n.approved_url("http://www.python.org/source"))
        self.assertFalse(n.approved_url("https://github.com.evil.example/file"))
        self.assertFalse(n.approved_url("https://user@github.com/foo"))
        self.assertTrue(n.approved_url(n.PYTHON_SOURCE_URL))


class ExternalRuntimeTests(unittest.TestCase):
    def test_crt_removal_does_not_remove_other_native_files(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"app"
            internal=root/"_internal"
            internal.mkdir(parents=True)
            (root/"LocalCut-Studio.exe").write_bytes(b"fixture")
            for f in ["python314.dll", "VCRUNTIME140.dll", "vcruntime140_1.dll", "MSVCP140.dll", "libcrypto-3.dll"]:
                (internal/f).write_bytes(f.encode())
            outside=Path(d)/"VCRUNTIME140.dll"
            outside.write_bytes(b"keep")
            removed=prep.remove_app_local_crt(root)
            self.assertEqual(len(removed),3)
            self.assertEqual({p.name for p in internal.iterdir()},{"python314.dll","libcrypto-3.dll"})
            self.assertEqual(outside.read_bytes(),b"keep")
            self.assertEqual(prep.remove_app_local_crt(root),[])

    def test_unrecognized_folder_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"_internal"
            p.mkdir()
            (p/"vcruntime140.dll").write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError,"freshly built"):
                prep.remove_app_local_crt(Path(d))
            self.assertTrue((p/"vcruntime140.dll").exists())


if __name__ == "__main__":
    unittest.main()
