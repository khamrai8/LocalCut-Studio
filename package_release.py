"""Create local, non-published Windows release candidates and review evidence."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import struct
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from localcut import VERSION
from release_guard import verify_core_tree, validate_python, validate_audit
from native_notices import verify as verify_native_notices, check_release_python
from prepare_windows_distribution import is_external_crt
from license_review import review as license_review

ALLOWED_ROOT = {"LocalCut-Studio.exe", "_internal", "ThirdPartyNotices",
                "LICENSE", "PORTABLE.md", "THIRD_PARTY.md", "DISTRIBUTION_REVIEW.md", "BUILD-INFO.json",
                "START_LOCALCUT.bat", "WINDOWS_RUNTIME_TERMS.md", "WINDOWS_BINARY_TERMS.txt", "THIRD_PARTY_CREDITS.md"}
PRIVATE_EXT = {".mp4", ".mov", ".mkv", ".mp3", ".wav", ".m4a", ".gguf", ".safetensors", ".onnx", ".pt", ".pth", ".ckpt"}
REVIEW_REQUIRED = ("LOCAL REVIEW CANDIDATE — NOT CLEARED FOR PUBLIC DISTRIBUTION. "
                   "Review the actual native libraries, notices and source obligations.")

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def generated_bytecode_cache(path, relative):
    """Skip only expendable Python bytecode, not runtime modules or license files."""
    parts = [part.lower() for part in relative.parts]
    if parts[0] != "_internal" or "__pycache__" not in parts[:-1]:
        return False
    if path.suffix.lower() not in {".pyc", ".pyo"}:
        return False
    # Metadata directories cannot supply importable application modules.
    # PyInstaller collect-all may copy their cached bytecode from the venv.
    index = parts.index("__pycache__")
    if any(part.endswith((".dist-info", ".egg-info")) for part in parts[1:index]):
        return True
    # In normal runtime directories skip only a cache with its source present.
    # Keep the existing refusal for unexpected orphan caches.
    try:
        source = Path(importlib.util.source_from_cache(str(path)))
        return source.is_file() and not source.is_symlink()
    except ValueError:
        return False


def inventory(root, excluded=None):
    files = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_symlink() or getattr(p, "is_junction", lambda: False)():
            raise ValueError(f"Symlink not allowed: {rel}")
        if rel.parts[0] not in ALLOWED_ROOT:
            raise ValueError(f"Unexpected build-root item: {rel}")
        if not p.is_file():
            continue
        if is_external_crt(p.name):
            raise ValueError(f"Microsoft app-local runtime DLL not permitted: {rel}")
        if ((p.name.lower().startswith(("ffmpeg", "ffprobe")) and p.suffix.lower() == ".exe")
                or p.suffix.lower() in PRIVATE_EXT
                or p.name.lower() in {"model.bin", "runtime.json", "settings.json"}):
            raise ValueError(f"Unexpected external runtime, model, settings or media: {rel}")
        if generated_bytecode_cache(p, rel) and not any(part.lower() in {"ai_cache", ".git"} for part in rel.parts):
            if excluded is not None:
                excluded.append(rel.as_posix())
            continue
        if any(part.lower() in {"ai_cache", "__pycache__", ".git"} for part in rel.parts):
            raise ValueError(f"Unexpected cache or repository content: {rel}")
        files.append({"path": rel.as_posix(), "bytes": p.stat().st_size, "sha256": sha256(p)})
    return files

def write_zip(target, entries):
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    try:
        with ZipFile(tmp, "w", ZIP_DEFLATED, compresslevel=6) as z:
            for path, archive_path in entries:
                z.write(path, archive_path)
        with ZipFile(tmp) as z:
            if z.testzip() is not None:
                raise RuntimeError("ZIP integrity verification failed")
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)

def package(root, output, mode):
    root, output = Path(root).resolve(), Path(output).resolve()
    if root == output or root in output.parents:
        raise ValueError("Output must be outside the portable app folder")
    if mode != "core":
        raise ValueError("Bundled AI edition retired; only core builds are supported")
    for item in ("LocalCut-Studio.exe", "LICENSE", "PORTABLE.md", "THIRD_PARTY.md", "DISTRIBUTION_REVIEW.md",
                 "ThirdPartyNotices/installed-packages.json", "START_LOCALCUT.bat", "WINDOWS_RUNTIME_TERMS.md",
                 "WINDOWS_BINARY_TERMS.txt", "THIRD_PARTY_CREDITS.md"):
        if not (root / item).is_file():
            raise ValueError(f"Missing build item: {item}")
    if not (root / "_internal").is_dir():
        raise ValueError("Missing PyInstaller runtime folder")
    edition = "Standard"
    info = {"version": VERSION, "edition": edition, "build_mode": mode,
            "python": platform.python_version(), "openssl": __import__("ssl").OPENSSL_VERSION, "architecture_bits": struct.calcsize("P")*8,
            "release_status": "review-required", "microsoft_runtime": "external-x64"}
    (root / "BUILD-INFO.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    excluded = []
    files = inventory(root, excluded)
    native = verify_core_tree(root, files)
    for row in native:
        if any(tuple(v) != (3, 5, 10) for v in row.get("openssl_versions", [])):
            raise ValueError(f"OpenSSL DLL differs from version-matched notice profile: {row['path']}")
    audit_file = root / "ThirdPartyNotices/dependency-audit.json"
    audit = validate_audit(audit_file)
    def canonical(name):
        import re
        return re.sub(r"[-_.]+", "-", name).lower()
    installed = json.loads((root / "ThirdPartyNotices/installed-packages.json").read_text(encoding="utf-8"))
    installed_versions = {canonical(i["package"]): i["version"] for i in installed}
    audited_versions = {canonical(i["name"]): i["version"] for i in audit["dependencies"]}
    if installed_versions != audited_versions:
        raise ValueError("Audit and installed-package inventory differ; rebuild and re-audit.")
    # Mandatory, version-specific source notice evidence and exact native hash linkage.
    verify_native_notices(root/"ThirdPartyNotices")
    license_evidence = license_review(root)
    (root/"ThirdPartyNotices/license-review.json").write_text(
        json.dumps(license_evidence, indent=2), encoding="utf-8")
    runtime_report = json.loads((root/"ThirdPartyNotices/windows-runtime-evidence.json").read_text(encoding="utf-8"))
    if runtime_report.get("policy") != "external Microsoft VC++ Redistributable x64":
        raise ValueError("Wrong Microsoft runtime packaging policy")
    evidence_hashes = {x["path"]: x["sha256"] for x in runtime_report.get("native", [])}
    if evidence_hashes != {x["path"]: x["sha256"] for x in native}:
        raise ValueError("Native provenance inventory differs; regenerate from the current build")
    native_report = root / "ThirdPartyNotices/native-inventory.json"
    native_report.write_text(json.dumps(native, indent=2), encoding="utf-8")
    excluded = []
    files = inventory(root, excluded)
    tag = f"LocalCut-Studio-v{VERSION}-Windows-x64-{edition}"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"{tag}-CANDIDATE.zip"
    write_zip(archive, ((root / x["path"], "LocalCut-Studio/" + x["path"]) for x in files))
    checksum = sha256(archive)
    checksum_file = archive.with_suffix(".zip.sha256")
    checksum_file.write_text(f"{checksum}  {archive.name}\n", encoding="ascii")
    report = output / f"{tag}-inventory.json"
    report.write_text(json.dumps({"build": info, "archive": archive.name, "sha256": checksum,
                                   "review_status": REVIEW_REQUIRED, "files": files,
                                   "excluded_generated_caches": excluded}, indent=2), encoding="utf-8")
    evidence = [(root / x["path"], x["path"]) for x in files
                if x["path"].startswith("ThirdPartyNotices/") or
                x["path"] in {"BUILD-INFO.json", "LICENSE", "THIRD_PARTY.md", "DISTRIBUTION_REVIEW.md", "WINDOWS_RUNTIME_TERMS.md", "PORTABLE.md", "START_LOCALCUT.bat", "WINDOWS_BINARY_TERMS.txt", "THIRD_PARTY_CREDITS.md"}]
    evidence += [(report, "binary-inventory.json"), (checksum_file, "candidate.zip.sha256")]
    review = output / f"{tag}-REVIEW.zip"
    write_zip(review, evidence)
    print(f"Excluded generated bytecode caches: {len(excluded)}")
    print(f"Output folder: {output}")
    print(f"Candidate: {archive.name}")
    print(f"SHA-256: {checksum}")
    print(f"Review packet: {review.name}")
    from verify_release import verify
    verify(archive, review)
    print("Candidate and review archive integrity verified.")
    print(REVIEW_REQUIRED)
    return archive, checksum_file, review

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("core",))
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sys.platform != "win32" or struct.calcsize("P") != 8 or platform.machine().lower() not in {"amd64", "x86_64"}:
        parser.error("Windows x64 build machine required")
    runtime = validate_python()
    check_release_python()
    if not (args.root / "_internal" / "python314.dll").is_file():
        parser.error("Expected freshly built python314.dll")
    from datetime import datetime
    import uuid
    run = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    package(args.root, args.output / run, args.mode)
