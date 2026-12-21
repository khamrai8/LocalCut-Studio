"""Regression tests for Windows runtime version validation (no native DLL loading)."""
import unittest
from unittest.mock import patch

import release_guard as guard


class RuntimeGuardTests(unittest.TestCase):
    def validate(self, banner, version_info, python_version=(3, 14, 11)):
        with (
            patch.object(guard.sys, "platform", "win32"),
            patch.object(guard.sys, "version_info", python_version),
            patch.object(guard.struct, "calcsize", return_value=8),
            patch.object(guard.platform, "machine", return_value="AMD64"),
            patch.object(guard.platform, "python_version", return_value="3.14.11"),
            patch.object(guard.ssl, "OPENSSL_VERSION", banner),
            patch.object(guard.ssl, "OPENSSL_VERSION_INFO", version_info),
        ):
            return guard.validate_python()

    def test_reported_runtime(self):
        banner = "OpenSSL 3.5.10 1 Dec 2026"
        self.assertEqual(self.validate(banner, (3, 5, 0, 10, 0)),
                         {"python": "3.14.11", "openssl": banner})

    def test_later_patch(self):
        self.assertEqual(self.validate("OpenSSL 3.5.11", (3, 5, 0, 11, 0))["openssl"],
                         "OpenSSL 3.5.11")

    def test_reject_unsupported_versions(self):
        for banner, info in [
            ("OpenSSL 3.5.9 1 Nov 2026", (3, 5, 0, 9, 0)),
            ("OpenSSL 3.0.20", (3, 0, 0, 20, 0)),
            ("OpenSSL 3.6.0", (3, 6, 0, 0, 0)),
            ("OpenSSL 3.5.10-dev", (3, 5, 0, 10, 0)),
            ("OpenSSL 3.5.10-beta1", (3, 5, 0, 10, 0)),
            ("LibreSSL 3.5.10", (3, 5, 10, 0, 0)),
            ("unknown", (3, 5, 10, 0, 0)),
        ]:
            with self.subTest(banner=banner):
                with self.assertRaisesRegex(RuntimeError, "OpenSSL 3.5 LTS"):
                    self.validate(banner, info)

    def test_python_minimum_unchanged(self):
        with self.assertRaisesRegex(RuntimeError, "3.14.11"):
            self.validate("OpenSSL 3.5.10", (3, 5, 0, 10, 0), (3, 14, 10))


if __name__ == "__main__":
    unittest.main()
