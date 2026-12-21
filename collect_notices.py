"""Collect available installed-package notices. Not a legal compliance audit."""
import importlib.metadata as md
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

NOTICE = re.compile(r"^(licen[cs]e|copying|notice|copyright|authors|third[-_ ]?party|license[-_ ]?file)", re.I)


def is_notice(path):
    """Ignore executable Python modules and caches, even in a licenses package."""
    path = Path(path)
    parts = [part.lower() for part in path.parts]
    if any(part in {"__pycache__", ".git", "ai_cache"} for part in parts):
        return False
    if path.suffix.lower() in {".py", ".pyw", ".pyc", ".pyo", ".pyd", ".dll", ".exe", ".so", ".dylib", ".bin", ".obj", ".lib", ".a"}:
        return False
    if NOTICE.search(path.name):
        return True
    for i, part in enumerate(parts[:-1]):
        if part == "licenses":
            # PEP 639 dist-info/licenses contains the actual license documents.
            if i > 0 and parts[i-1].endswith(".dist-info"):
                return True
            # Other package license directories may also contain source modules.
            return path.suffix.lower() in {".txt", ".md", ".rst", ".terms", ".html", ".text", ".pdf"}
    return False


def collect(out):
    """Regenerate generated notices atomically; never mix in stale cache files."""
    out = Path(out).absolute()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.is_symlink() or getattr(out, "is_junction", lambda: False)():
        raise ValueError("Refusing to replace a linked notices directory")
    if out.exists() and not (out.is_dir() and (out/"installed-packages.json").is_file()
                             and (out/"REVIEW_REQUIRED.txt").is_file()):
        raise ValueError("Refusing to replace a directory not recognized as generated notices")
    with tempfile.TemporaryDirectory(prefix=".localcut-notices-", dir=out.parent) as d:
        stage = Path(d)/"new"
        previous = Path(d)/"previous"
        _collect_into(stage)
        if out.exists():
            out.rename(previous)
        try:
            stage.rename(out)
        except OSError:
            if previous.exists():
                previous.rename(out)
            raise


def _collect_into(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    found=[]
    for dist in sorted(md.distributions(), key=lambda d:(d.metadata.get("Name") or "").lower()):
        name=dist.metadata.get("Name") or "unknown"
        slug=re.sub(r"[^A-Za-z0-9_.-]","_",name)
        rec={"package":name,"version":dist.version,"license":dist.metadata.get("License-Expression") or dist.metadata.get("License") or "", "notice_files":[]}
        for f in dist.files or []:
            path=Path(str(f))
            if not is_notice(path):continue
            src=Path(dist.locate_file(f))
            if not src.is_file():continue
            target=out/slug/Path(*[re.sub(r"[^A-Za-z0-9_.-]","_",x) for x in path.parts if x not in ("..",".","/","\\")])
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,target);rec["notice_files"].append(str(target.relative_to(out)))
        found.append(rec)
    # Python installation license is available alongside the base interpreter on Windows.
    base=Path(sys.base_prefix)
    for filename in ("LICENSE.txt","LICENSE","README.txt"):
        src=base/filename
        if src.is_file() and filename.startswith("LICENSE"):
            target=out/"Python"/filename;target.parent.mkdir(exist_ok=True);shutil.copyfile(src,target)
    # CPython Windows installations may also contain Tcl/Tk license.terms files.
    tcl = base / "tcl"
    if tcl.is_dir():
        for src in sorted(tcl.rglob("*")):
            if src.is_file() and is_notice(src.relative_to(tcl)) and NOTICE.search(src.name):
                target = out / "TclTk" / src.relative_to(tcl)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target)
    (out/"installed-packages.json").write_text(json.dumps(found,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"REVIEW_REQUIRED.txt").write_text(
        "Generated inventory of packages installed in the build environment and their available notices.\n"
        "It may include build-only packages and may miss native runtime notices (including Tcl/Tk and bundled DLLs).\n"
        "Review the exact redistributed files and upstream terms before public distribution.\n"
        "No AI native packages, downloadable AI models, or FFmpeg executable are intentionally bundled.\n",encoding="utf-8")


if __name__=="__main__":
    collect(sys.argv[1])
