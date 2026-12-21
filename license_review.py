"""Mechanical checks and inventory of the actual Standard build notices.

This verifies necessary evidence, not all license obligations or binary provenance.
"""
import hashlib
import json
from pathlib import Path
import re

from binary_terms import read_terms

CODECS = ("brotli", "freetype", "harfbuzz", "lcms2", "libavif", "libjpeg-turbo",
          "libpng", "libwebp", "openjpeg", "tiff", "xz", "zlib-ng")
CREDITS = ("This software is based in part on the work of the FreeType Team.",
           "This software is based in part on the work of the Independent JPEG Group.")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def review(root):
    root = Path(root)
    terms_hash, _ = read_terms(root)
    notice = root / "ThirdPartyNotices"
    credits = (root/"THIRD_PARTY_CREDITS.md").read_text(encoding="utf-8")
    if not all(credit in credits for credit in CREDITS):
        raise ValueError("Missing FreeType or Independent JPEG Group attribution")
    packages = json.loads((notice/"installed-packages.json").read_text(encoding="utf-8"))
    pillow = [p for p in packages if p["package"].casefold() == "pillow"]
    if len(pillow) != 1:
        raise ValueError("Expected one exact Pillow wheel in the notice inventory")
    version = pillow[0]["version"]
    # Prefer the exact versioned wheel notice, not a generic LICENSE from another package.
    candidates = []
    for entry in pillow[0]["notice_files"]:
        rel = Path(entry.replace("\\", "/"))
        if (rel.is_absolute() or ".." in rel.parts or any(":" in part for part in rel.parts) or
                len(rel.parts) < 4 or rel.parts[0].casefold() != "pillow"):
            continue
        if (rel.parts[1].casefold() == f"pillow-{version}.dist-info".casefold()
                and rel.parts[-2].casefold() == "licenses" and rel.name == "LICENSE"):
            candidates.append(notice / rel)
    if len(candidates) != 1:
        raise ValueError("Missing or ambiguous version-matched Pillow codec license")
    path = candidates[0]
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    sections = re.findall(r"^===== ([^\r\n]+?) =====\s*$", text, re.M)
    for component in CODECS:
        if not any(re.fullmatch(re.escape(component) + r"-[0-9][\w.+-]*", s) for s in sections):
            raise ValueError(f"Missing expected Pillow codec notice section: {component}")
    if "Independent JPEG Group" not in text or "FreeType Project LICENSE" not in text:
        raise ValueError("Missing Pillow attribution license text")
    return {"schema": 1, "status": "evidence only; manual review required",
            "pillow_version": version, "pillow_notice": path.relative_to(root).as_posix(),
            "pillow_notice_sha256": sha(raw), "embedded_components": sections,
            "binary_terms_sha256": terms_hash,
            "product_credits_sha256": sha((root/"THIRD_PARTY_CREDITS.md").read_bytes())}
