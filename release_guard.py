"""Conservative build/runtime checks; not a complete vulnerability or license audit."""
import json
import platform
import re
import ssl
import struct
import sys
from pathlib import Path

MIN_PYTHON = (3, 14, 11)
MIN_SSL = (3, 5, 10)
SSL_PATTERN = re.compile(rb"OpenSSL (\d+)\.(\d+)\.(\d+)[a-z]?(?:[-+][\w.-]+)?(?=\s|\x00)")
AI_PARTS = {"av", "av.libs", "faster_whisper", "ctranslate2", "onnxruntime",
            "numpy", "numpy.libs", "tokenizers", "huggingface_hub", "hf_xet",
            "imageio_ffmpeg"}
AI_PREFIXES = ("avcodec", "avformat", "avutil", "avdevice", "avfilter",
               "swscale", "swresample", "libx264", "libx265", "cudnn", "cublas",
               "ctranslate2", "onnxruntime", "libiomp", "libscipy_openblas")


def validate_python():
    if sys.platform != "win32" or struct.calcsize("P") != 8 or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise RuntimeError("Windows x64 CPython required.")
    if sys.version_info[:2] != (3, 14) or sys.version_info[:3] < MIN_PYTHON:
        raise RuntimeError("Install current Python 3.14 x64 (at least 3.14.11).")
    # CPython can report OpenSSL 3.5.10 as (3, 5, 0, 10, 0).
    # Parse the runtime's human-readable version, not the legacy fix field.
    # Reject unknown formats and prerelease suffixes; keep the same minimum.
    match = re.fullmatch(r"OpenSSL ([0-9]+)\.([0-9]+)\.([0-9]+)(?:[ \t]+[^\r\n]+)?",
                         ssl.OPENSSL_VERSION)
    version = tuple(map(int, match.groups())) if match else ()
    if version[:2] != (3, 5) or version < MIN_SSL:
        raise RuntimeError("Python must use supported OpenSSL 3.5 LTS (at least 3.5.10).")
    return {"python": platform.python_version(), "openssl": ssl.OPENSSL_VERSION}


def is_ai_path(path):
    p = Path(path)
    for part in p.parts:
        part = part.lower()
        if part in AI_PARTS or any(part.startswith(name + "-") and part.endswith(".dist-info") for name in AI_PARTS):
            return True
    return p.name.lower().startswith(AI_PREFIXES) or p.suffix.lower() in {".onnx", ".gguf", ".safetensors", ".pt", ".pth"}


def native_ssl_versions(path):
    """Inspect recognizable OpenSSL DLLs without loading them; fail closed if opaque."""
    p = Path(path)
    name = p.name.lower()
    if not (name.startswith(("libcrypto", "libssl", "ssleay", "libeay")) and p.suffix.lower() == ".dll"):
        return []
    if name.startswith(("libcrypto-1", "libssl-1", "ssleay", "libeay")):
        raise ValueError(f"Legacy OpenSSL DLL: {p.name}")
    versions = sorted({tuple(int(x) for x in m.groups()) for m in SSL_PATTERN.finditer(p.read_bytes())})
    if not versions and name.startswith("libssl"):
        # libssl frequently has no version banner; require its matching libcrypto DLL.
        paired = p.with_name("libcrypto" + p.name[len("libssl"):])
        if paired.is_file():
            return native_ssl_versions(paired)
        candidates = [q for q in p.parent.glob("libcrypto-3*.dll") if q.is_file()]
        if name.startswith("libssl-3") and len(candidates) == 1:
            return native_ssl_versions(candidates[0])
    if not versions:
        raise ValueError(f"Unidentified OpenSSL version: {p.name}")
    if any(v[:2] != (3, 5) or v < MIN_SSL for v in versions):
        raise ValueError(f"Unsupported/outdated OpenSSL: {p.name} {versions}")
    return versions


def verify_core_tree(root, files):
    result = []
    for item in files:
        rel = item["path"]
        if is_ai_path(rel):
            raise ValueError(f"AI/FFmpeg helper unexpectedly bundled in Standard Edition: {rel}")
        p = root / rel
        if p.suffix.lower() in {".dll", ".exe", ".pyd"}:
            row = {"path": rel, "sha256": item["sha256"], "bytes": item["bytes"]}
            ssl_versions = native_ssl_versions(p)
            if ssl_versions:
                row["openssl_versions"] = ssl_versions
            if p.name.lower().startswith("python") and re.fullmatch(r"python\d{3}\.dll", p.name.lower()) and p.name.lower() != "python314.dll":
                raise ValueError(f"Stale CPython DLL: {rel}")
            result.append(row)
    return result


def validate_audit(path):
    report = json.loads(Path(path).read_text(encoding="utf-8"))
    items = report.get("dependencies")
    if not isinstance(items, list) or not items:
        raise ValueError("Missing or invalid pip-audit report.")
    if any(not isinstance(i, dict) or not isinstance(i.get("vulns"), list) or i["vulns"] or i.get("skip_reason") for i in items):
        raise ValueError("Vulnerable or unverified dependencies in audit report.")
    return report


def validate_source_audit(path, installed=None):
    """Require the source setup's strict audit to match currently installed versions."""
    import importlib.metadata as md
    if installed is None:
        installed = [(d.metadata.get("Name"), d.version) for d in md.distributions()]
    def versions(rows):
        result = {}
        for name, version in rows:
            if not name or not isinstance(version, str):
                raise ValueError("Invalid installed-package metadata")
            key = re.sub(r"[-_.]+", "-", name).lower()
            if key in result:
                raise ValueError("Duplicate package in dependency inventory")
            result[key] = version
        return result
    audit = validate_audit(path)
    if versions(installed) != versions((i["name"], i["version"]) for i in audit["dependencies"]):
        raise ValueError("Source environment changed since audit. Run SETUP.bat again.")
    return audit


if __name__ == "__main__":
    runtime = validate_python()
    if len(sys.argv) == 3 and sys.argv[1] == "--source-audit":
        validate_source_audit(sys.argv[2])
    elif len(sys.argv) != 1:
        raise SystemExit("Usage: release_guard.py [--source-audit report.json]")
    print(json.dumps(runtime))
