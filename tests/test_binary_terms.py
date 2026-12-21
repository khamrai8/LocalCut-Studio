import tempfile
from pathlib import Path
import unittest
from binary_terms import accepted, read_terms, record_acceptance


class BinaryTermsTests(unittest.TestCase):
    def test_acceptance_hash_changes_and_missing_terms_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaisesRegex(ValueError, "missing"):
                read_terms(root)
            (root/"WINDOWS_BINARY_TERMS.txt").write_text("Test terms")
            license = root/"ThirdPartyNotices/Python/LICENSE.txt"
            license.parent.mkdir(parents=True)
            license.write_text("Microsoft Distributable Code fixture")
            h, display = read_terms(root)
            self.assertIn("Test terms", display)
            path = root/"state/acceptance.json"
            self.assertFalse(accepted(path, h))
            record_acceptance(path, h)
            self.assertTrue(accepted(path, h))
            license.write_text("Microsoft Distributable Code amended fixture")
            new_hash, _ = read_terms(root)
            self.assertNotEqual(new_hash, h)
            self.assertFalse(accepted(path, new_hash))
            path.write_text("{corrupt")
            self.assertFalse(accepted(path, h))
            license.write_text("not the Windows license")
            with self.assertRaisesRegex(ValueError, "Expected Windows"):
                read_terms(root)
