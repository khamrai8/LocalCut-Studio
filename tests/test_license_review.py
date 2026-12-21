import json
from pathlib import Path
import tempfile
import unittest
from license_review import CODECS, CREDITS, review


class CodecReviewTests(unittest.TestCase):
    def test_wheel_notice_and_credits_required(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/"WINDOWS_BINARY_TERMS.txt").write_text("Terms")
            license = root/"ThirdPartyNotices/Python/LICENSE.txt"
            license.parent.mkdir(parents=True)
            license.write_text("Microsoft Distributable Code")
            credits = root/"THIRD_PARTY_CREDITS.md"
            credits.write_text("\n".join(CREDITS))
            notice = root/"ThirdPartyNotices"
            rel = "pillow/pillow-13.0.0.dist-info/licenses/LICENSE"
            wheel = notice/rel
            wheel.parent.mkdir(parents=True)
            (notice/"installed-packages.json").write_text(json.dumps(
                [{"package": "pillow", "version": "13.0.0", "notice_files": [rel.replace("/", "\\")]}]))
            full = "\n".join(f"===== {x}-1.0 =====\nFixture" for x in CODECS)
            full += "\nIndependent JPEG Group\nFreeType Project LICENSE\n"
            wheel.write_text(full)
            data = review(root)
            self.assertEqual(len(data["embedded_components"]), len(CODECS))
            wheel.write_text(full.replace("===== libwebp-1.0 =====", "missing"))
            with self.assertRaisesRegex(ValueError, "libwebp"):
                review(root)
            wheel.write_text(full)
            credits.write_text("incomplete")
            with self.assertRaisesRegex(ValueError, "attribution"):
                review(root)
