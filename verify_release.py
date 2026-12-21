"""Verify a candidate ZIP and its matching review packet without executing or extracting it."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

PREFIX = "LocalCut-Studio/"


def safe_name(name):
    parts = name.split("/")
    return (name and not PurePosixPath(name).is_absolute() and
            all(p and p not in (".", "..") and ":" not in p and "\\" not in p
                and not p.endswith((" ", ".")) for p in parts))


def checked_names(z):
    names = z.namelist()
    if (len(set(n.casefold() for n in names)) != len(names) or
            any(not safe_name(n) for n in names)):
        raise ValueError("Unsafe or duplicate archive path")
    if any(i.file_size > 128 * 1024 * 1024 for i in z.infolist()) or sum(
            i.file_size for i in z.infolist()) > 512 * 1024 * 1024:
        raise ValueError("Candidate archive exceeds expected Standard size")
    if z.testzip() is not None:
        raise ValueError("ZIP CRC failed")
    return set(names)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(candidate, review):
    candidate, review = Path(candidate), Path(review)
    digest = file_sha(candidate)
    with ZipFile(candidate) as z, ZipFile(review) as evidence:
        names = checked_names(z)
        ev_names = checked_names(evidence)
        report = json.loads(evidence.read("binary-inventory.json"))
        expected = evidence.read("candidate.zip.sha256").decode("ascii").split()
        if (expected != [digest, candidate.name] or report["sha256"] != digest
                or report["archive"] != candidate.name):
            raise ValueError("Candidate/review checksum or filename mismatch")
        rows = report["files"]
        paths = {row["path"]: row for row in rows}
        if (len(paths) != len(rows) or names != {PREFIX+p for p in paths}):
            raise ValueError("Candidate inventory names differ")
        for path, row in paths.items():
            raw = z.read(PREFIX+path)
            if len(raw) != row["bytes"] or sha(raw) != row["sha256"]:
                raise ValueError("Candidate file mismatch: "+path)
        review_roots = {"BUILD-INFO.json", "LICENSE", "THIRD_PARTY.md",
                        "DISTRIBUTION_REVIEW.md", "WINDOWS_RUNTIME_TERMS.md",
                        "PORTABLE.md", "START_LOCALCUT.bat", "WINDOWS_BINARY_TERMS.txt",
                        "THIRD_PARTY_CREDITS.md"}
        expected_evidence = {p for p in paths if p.startswith("ThirdPartyNotices/") or p in review_roots}
        if ev_names != expected_evidence | {"binary-inventory.json", "candidate.zip.sha256"}:
            raise ValueError("Review packet inventory differs")
        for name in ev_names - {"binary-inventory.json", "candidate.zip.sha256"}:
            if name not in paths or evidence.read(name) != z.read(PREFIX+name):
                raise ValueError("Review evidence differs: "+name)
        if not {"THIRD_PARTY_CREDITS.md", "WINDOWS_BINARY_TERMS.txt",
                "ThirdPartyNotices/license-review.json",
                "ThirdPartyNotices/NativeSources/manifest.json",
                "ThirdPartyNotices/dependency-audit.json"} <= ev_names:
            raise ValueError("Required review documents missing")
        if report["build"]["release_status"] != "review-required":
            raise ValueError("Unexpected release status")
        return {"sha256": digest, "files": len(rows), "review_files": len(ev_names),
                "version": report["build"]["version"], "status": "integrity verified; not legal/security clearance"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("review", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.candidate, args.review), indent=2))
