"""Build-time native notice collection from version-specific CPython sources.

Never execute downloaded content or extract archives onto disk. CPython archive
and dependency archives are checked against published SHA-256 values from
the corresponding CPython release and official Windows x64 SPDX SBOM.
Source archive hashes establish what was downloaded, not binary provenance.
"""
from __future__ import annotations
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import ssl
import tarfile
import tempfile
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

PYTHON_VERSION = (3, 14, 11)
PYTHON_SOURCE_URL = "https://www.python.org/ftp/python/3.14.11/Python-3.14.11.tgz"
# https://www.python.org/downloads/release/python-31411/ (source gzip row)
PYTHON_SOURCE_SHA = "f5ef0f2eee3292c1f4bc08318f5325fa1fbb050d1f1182ec44f261492281a1c4"
# Alternate official XZ archive, with its own release-published checksum.
PYTHON_SOURCE_XZ_URL = "https://www.python.org/ftp/python/3.14.11/Python-3.14.11.tar.xz"
PYTHON_SOURCE_XZ_SHA = "700b6544c39dab58dcde2d9358e77a3408995aa1bf9fa6eb51105432fe4e6335"
# Exact release sources and archive hashes from:
# https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe.spdx.json
SBOM_URL = "https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe.spdx.json"
DEPS_BASE = "https://github.com/python/cpython-source-deps/archive/refs/tags/"
# Only source dependencies relevant to the observed Standard profile.
# Expat's bundled copy is covered by the CPython source archive and its original
# upstream release; HACL* notices are collected from the vendored CPython source.
DEP_SOURCES = {
    "bzip2": ("bzip2-1.0.8", DEPS_BASE+"bzip2-1.0.8.tar.gz", "ab8d1b0cc087c20d4c32c0e4fcf7d0c733a95da12cedc6d63b3f0a9af07427e2"),
    "libffi": ("libffi-3.4.4", DEPS_BASE+"libffi-3.4.4.tar.gz", "9d802681adfea27d84cae0487a785fb9caa925bdad44c401b364c59ab2b8edda"),
    "openssl": ("openssl-3.5.10", DEPS_BASE+"openssl-3.5.10.tar.gz", "e73e3bc2b979da1799ec008945d6b054bbba8540a0998d5ca231b495b66edb00"),
    "mpdecimal": ("mpdecimal-4.0.0", DEPS_BASE+"mpdecimal-4.0.0.tar.gz", "338fac3fb8cdd60f406b6326431338756f58a8af94229ffd9bf1e7c2b1ad71ca"),
    "tcl": ("tcl-9.0.5.0", DEPS_BASE+"tcl-9.0.5.0.tar.gz", "9c3381e61dfae86a3e40667899a114498345c0b1a0edf40ab5f81830c5e5a151"),
    "tk": ("tk-9.0.5.0", DEPS_BASE+"tk-9.0.5.0.tar.gz", "c66fc22e95f85bfc52ae3b70427c27c1ff667cab528c23e516646e864274e233"),
    "xz": ("xz-5.2.5", DEPS_BASE+"xz-5.2.5.tar.gz", "a15c168e39e87d750c3dc766edc7f19bdda57dacf01e509678467eace91ad282"),
    "zlib-ng": ("zlib-ng-2.2.5", DEPS_BASE+"zlib-ng-2.2.5.tar.gz", "a9734c94080792af0b50d9c51c2cc8845c2f8ecfa4db87f6462a9b260af67f96"),
    "zstd": ("zstd-1.6.0", DEPS_BASE+"zstd-1.6.0.tar.gz", "eb34eed79af88b8dd7c07481d55192520b9545f865416c31c828b96b01d335d3"),
    "expat": ("expat-2.11.0", "https://github.com/libexpat/libexpat/releases/download/R_2_11_0/expat-2.11.0.tar.gz", "b3e3fcbb629e4d357a9cc0af5b146b85959bcf1cefe87e529d2c0a9234be737f"),
}
NOTICE_NAME = re.compile(r"^(?:licen[cs]e|copying|copyright|notice|authors|patents|unlicense)(?:$|[.\-_])", re.I)
ALLOWED_HOSTS = {"www.python.org", "python.org", "api.github.com", "codeload.github.com", "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}
MAX_ARCHIVE = 150 * 1024 * 1024
MAX_NOTICE = 2 * 1024 * 1024
MAX_TOTAL_NOTICES = 20 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_release_python():
    if sys.version_info[:3] != PYTHON_VERSION:
        raise RuntimeError("0.4.4 release profile requires Python 3.14.11 x64. "
                           "A newer Python release needs an updated, reviewed source profile.")
    if not re.fullmatch(r"OpenSSL 3\.5\.10(?:[ \t]+[^\r\n]+)?", ssl.OPENSSL_VERSION):
        raise RuntimeError("The 3.14.11 source profile expects OpenSSL 3.5.10; review any different runtime.")


def approved_url(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.hostname in ALLOWED_HOSTS and not p.username and not p.password


def fetch(url, cache: Path, *, expected_sha=None):
    """Cache archive bytes; do not trust a cache without the matching record."""
    if not approved_url(url):
        raise ValueError("Unapproved source URL")
    cache.mkdir(parents=True, exist_ok=True)
    key = digest(url.encode("ascii"))
    path, record = cache / (key + ".archive"), cache / (key + ".json")
    if path.is_file() and record.is_file() and path.stat().st_size <= MAX_ARCHIVE:
        raw = path.read_bytes()
        meta = json.loads(record.read_text(encoding="utf-8"))
        if (meta.get("url") == url and meta.get("sha256") == digest(raw)
                and (not expected_sha or meta["sha256"] == expected_sha)):
            print("Cached source:", url, flush=True)
            return raw, meta
    print("Downloading license source:", url, flush=True)
    request = Request(url, headers={"User-Agent": "LocalCut-Studio-license-review/0.4.4"})
    with urlopen(request, timeout=120) as response:
        final_url = response.geturl()
        if not approved_url(final_url):
            raise ValueError("Unapproved source download redirect")
        data = response.read(MAX_ARCHIVE + 1)
    if not data or len(data) > MAX_ARCHIVE:
        raise ValueError("Empty or oversized source archive")
    sha = digest(data)
    if expected_sha and sha != expected_sha:
        raise ValueError(f"Published source SHA-256 mismatch: {url}")
    meta = {"url": url, "resolved_url": final_url, "sha256": sha,
            "published_sha256_verified": bool(expected_sha)}
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as temp:
        temp.write(data)
        tmp = Path(temp.name)
    tmp.replace(path)
    record.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return data, meta


def safe_rel(name):
    p = PurePosixPath(name)
    return (not p.is_absolute() and bool(p.parts)
            and all(x not in ("", ".", "..") and re.fullmatch(r"[A-Za-z0-9_ .+@()-]+", x)
                    and not x.endswith((" ", ".")) and x.split(".")[0].upper() not in
                    {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}
                    for x in p.parts)
            and "\\" not in name)


def text_notice(raw):
    if not 10 <= len(raw) <= MAX_NOTICE or b"\0" in raw:
        return False
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        text = raw.decode("latin-1")
    return sum(ch.isprintable() or ch in "\r\n\t" for ch in text) / len(text) > .98


def is_license_document(path, payload):
    """Recognize named license files, including BSD terms in COPYRIGHT files.

    A bare copyright attribution is not a license. For COPYRIGHT notices,
    require the BSD redistribution grant, source and binary conditions, and
    warranty/liability disclaimer rather than accepting the filename alone.
    This is collection evidence, not a legal determination.
    """
    name = PurePosixPath(path).name
    if re.match(r"^(?:licen[cs]e|copying|unlicense)(?:$|[.\-_])", name, re.I):
        return True
    if not re.match(r"^copyright(?:$|[.\-_])", name, re.I):
        return False
    normalized = b" ".join(payload.lower().split())
    return all(marker in normalized for marker in (
        b"redistribution and use in source and binary forms",
        b"are permitted",
        b"redistributions of source code",
        b"redistributions in binary form",
        b"disclaimer",
        b"warranties",
        b"liable",
    ))


def dep_docs(raw):
    """Read only notice documents, never extract upstream archives to disk."""
    files = {}
    seen = set()
    roots = set()
    total = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for item in archive:
            if not item.isfile() or not safe_rel(item.name):
                continue
            parts = PurePosixPath(item.name).parts
            if len(parts) < 2:
                continue
            roots.add(parts[0])
            relative = PurePosixPath(*parts[1:])
            name = relative.name
            vendor = any("tommath" in p.lower() or "zlib" in p.lower() for p in relative.parts[:-1])
            header = name.lower() in {"readme", "readme.md", "readme.txt", "zlib.h", "tommath.h"}
            if not NOTICE_NAME.match(name) and not (header and vendor):
                continue
            if relative.suffix.lower() in {".py", ".pyc", ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh"} or item.size > MAX_NOTICE:
                continue
            payload = archive.extractfile(item).read()
            if not text_notice(payload):
                continue
            if header and not re.search(rb"(?i)copyright|license|public domain|unlicense", payload):
                continue
            total += len(payload)
            if total > MAX_TOTAL_NOTICES:
                raise ValueError("Unexpectedly large notice set")
            key = relative.as_posix()
            if key.casefold() in seen:
                raise ValueError("Duplicate notice path")
            seen.add(key.casefold())
            files[key] = payload
    if len(roots) != 1:
        raise ValueError("Unexpected dependency archive roots")
    if not files or not any(is_license_document(path, payload) for path, payload in files.items()):
        candidates = ", ".join(sorted(files)[:20]) or "(none)"
        raise ValueError(f"No license documents found in dependency source; collected notice names: {candidates}")
    return roots.pop(), files


# The Windows interpreter compiles vendored HACL* code into python314.dll.
# Preserve the original leading license comments rather than inventing a generic
# MIT notice. The entire CPython source tarball has already passed its pinned hash.
HACL_REQUIRED = ("Hacl_Hash_SHA3.c", "Hacl_HMAC.c")


def hacl_header(payload):
    # The vendored generated sources use C block comments. Only examine the
    # initial comment, not matching license strings in executable source.
    match = re.match(rb"\s*(/\*.*?\*/)", payload, re.S)
    if not match:
        return None
    comment = match.group(1)
    # Strip decoration solely for recognition; preserve original bytes.
    plain = b" ".join(re.sub(rb"(?m)^\s*\* ?", b"", comment).lower().split())
    if all(token in plain for token in (
            b"copyright", b"permission is hereby granted", b"the above copyright notice",
            b"the software is provided", b"liable")) and text_notice(comment):
        return comment + b"\n"
    return None


def verify_hacl_documents(docs):
    # Require the two exact known compiled units; collect all identifiable
    # vendored MIT headers, including other .c/.h files and distinct owners.
    for filename in HACL_REQUIRED:
        rel = "Modules/_hacl/" + filename + ".LICENSE.txt"
        if rel not in docs or not hacl_header(docs[rel]):
            raise ValueError(f"Missing complete vendored HACL* license header: {filename}")


def python_docs(raw):
    prefix = "Python-3.14.11/"
    docs = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:*") as archive:
        for path in ("LICENSE", "Doc/license.rst"):
            member = archive.getmember(prefix + path)
            if not member.isfile() or member.size > MAX_NOTICE:
                raise ValueError(f"Invalid CPython source member: {path}")
            docs[path] = archive.extractfile(member).read()
        for member in archive.getmembers():
            if not member.name.startswith(prefix + "Modules/") or not member.isfile():
                continue
            relative = member.name[len(prefix):]
            if (relative.startswith("Modules/_hacl/") and safe_rel(relative)
                    and PurePosixPath(relative).suffix.lower() in {".c", ".h"}
                    and member.size <= MAX_NOTICE):
                payload = archive.extractfile(member).read()
                header = hacl_header(payload)
                if header:
                    docs[relative + ".LICENSE.txt"] = header
            if (safe_rel(relative) and NOTICE_NAME.match(PurePosixPath(relative).name)
                    and PurePosixPath(relative).suffix.lower() not in {".py", ".pyc", ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh"}
                    and member.size <= MAX_NOTICE):
                payload = archive.extractfile(member).read()
                if text_notice(payload):
                    docs[relative] = payload
    verify_hacl_documents(docs)
    return docs


def write_docs(root, component, docs):
    files = []
    for rel, payload in sorted(docs.items()):
        if not safe_rel(rel) or not text_notice(payload):
            raise ValueError(f"Invalid license evidence: {component}/{rel}")
        path = root / component / Path(rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        files.append({"path": path.relative_to(root.parent).as_posix(),
                      "sha256": digest(payload), "bytes": len(payload)})
    return files


def collect(out, cache, fetcher=fetch):
    out, cache = Path(out), Path(cache)
    if not out.is_dir() or not (out/"installed-packages.json").is_file():
        raise ValueError("Expected generated ThirdPartyNotices folder")
    # Work in a new temporary directory; failed network requests never produce a
    # partial evidence manifest labelled complete.
    final = out / "NativeSources"
    with tempfile.TemporaryDirectory(prefix=".native-notices-", dir=out) as temp:
        stage = Path(temp) / "NativeSources"
        stage.mkdir()
        records = []
        py_expected = PYTHON_SOURCE_SHA
        try:
            py, meta = fetcher(PYTHON_SOURCE_URL, cache, expected_sha=py_expected)
        except (URLError, TimeoutError) as exc:
            # Fallback only for a download failure, never for a checksum failure.
            print(f"Official gzip source download failed ({exc}); trying official XZ source.", flush=True)
            py_expected = PYTHON_SOURCE_XZ_SHA
            py, meta = fetcher(PYTHON_SOURCE_XZ_URL, cache, expected_sha=py_expected)
        if digest(py) != py_expected:
            raise ValueError("CPython source hash mismatch")
        doc = python_docs(py)
        meta.update({"component": "cpython", "ref": "v3.14.11", "files": write_docs(stage, "cpython", doc)})
        records.append(meta)
        print("Collected cpython (including vendored HACL*):", len(doc), "notice document(s)", flush=True)
        for component, (ref, url, expected) in DEP_SOURCES.items():
            raw, meta = fetcher(url, cache, expected_sha=expected)
            if digest(raw) != expected:
                raise ValueError(f"Published source hash mismatch: {component}")
            try:
                archive_root, docs = dep_docs(raw)
            except (ValueError, tarfile.TarError) as exc:
                raise ValueError(f"Native license collection failed for {component} ({ref}): {exc}") from exc
            print(f"Collected {component} ({ref}): {len(docs)} notice document(s)", flush=True)
            meta.update({"component": component, "ref": ref, "archive_root": archive_root,
                         "files": write_docs(stage, component, docs)})
            records.append(meta)
        # libtommath and Tcl's zlib can be embedded in the Tcl source. Record
        # explicit evidence and do not mark their review complete automatically.
        tcl_files = [item["path"].lower() for row in records if row["component"] in {"tcl", "tk", "libtommath"} for item in row["files"]]
        report = {"schema": 1, "python_version": "3.14.11", "source_reference": SBOM_URL, "sources": records,
                  "tcl_vendor_notice_paths": [p for p in tcl_files if "tommath" in p or "zlib" in p],
                  "review_status": "source notices collected; exact native provenance and obligations require review",
                  "additional_review": ["Check all HACL* and other statically linked code notices",
                                        "Tcl/Tk bundled compatibility code (LibTomMath and zlib)",
                                        "Pillow statically linked codecs", "Microsoft linked code conditions"]}
        (stage / "manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        if final.exists():
            import shutil
            if final.is_symlink() or not (final/"manifest.json").is_file():
                raise ValueError("Refusing to replace unrecognized NativeSources folder")
            shutil.rmtree(final)
        stage.rename(final)
    print("Version-matched upstream notice collection complete; human review still required.", flush=True)
    return report


def verify(out):
    out = Path(out)
    report = json.loads((out/"NativeSources/manifest.json").read_text(encoding="utf-8"))
    if report.get("python_version") != "3.14.11":
        raise ValueError("Incorrect native source profile")
    sources = report.get("sources", [])
    rows = {entry["component"]: entry for entry in sources}
    if len(rows) != len(sources) or not {"cpython", *DEP_SOURCES}.issubset(rows):
        raise ValueError("Missing version-matched native notice source")
    python_sources = {(PYTHON_SOURCE_URL, PYTHON_SOURCE_SHA), (PYTHON_SOURCE_XZ_URL, PYTHON_SOURCE_XZ_SHA)}
    py_row = rows["cpython"]
    if ((py_row.get("url"), py_row.get("sha256")) not in python_sources
            or not py_row.get("published_sha256_verified")):
        raise ValueError("Unverified CPython source archive")
    for component, (ref, url, expected) in DEP_SOURCES.items():
        row = rows.get(component, {})
        if (row.get("ref") != ref or row.get("url") != url or row.get("sha256") != expected
                or not row.get("published_sha256_verified")):
            raise ValueError(f"Wrong or unverified dependency source: {component}")
    for component, row in rows.items():
        if not row["files"] or not re.fullmatch(r"[0-9a-f]{64}",row["sha256"]):
            raise ValueError(f"Invalid native source record: {component}")
        for item in row["files"]:
            relative = item["path"]
            if not safe_rel(relative) or not relative.startswith(f"NativeSources/{component}/"):
                raise ValueError("Invalid native notice path")
            path = out/relative
            if (not path.is_file() or path.is_symlink() or path.stat().st_size != item["bytes"]
                    or digest(path.read_bytes()) != item["sha256"]):
                raise ValueError(f"Native notice file mismatch: {relative}")
    prefix = "NativeSources/cpython/"
    hacl = {item["path"][len(prefix):]: (out/item["path"]).read_bytes()
            for item in py_row["files"] if item["path"].startswith(prefix+"Modules/_hacl/")}
    verify_hacl_documents(hacl)
    return report


if __name__ == "__main__":
    check_release_python()
    collect(Path(sys.argv[1]), Path(sys.argv[2]))
