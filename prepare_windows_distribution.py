"""Prepare a freshly built Windows folder without app-local Microsoft CRT DLLs.

The external runtime is installed by the end user from Microsoft, not downloaded
or installed silently by this script. Removal is confined to known CRT filenames
inside the freshly-built app. The Python Windows binary's own terms still apply.
"""
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from release_guard import validate_python

CRT = re.compile(r"^(?:vcruntime|msvcp|msvcr|concrt|vccorlib|vcomp)[a-z0-9_]*\.dll$|^(?:ucrtbase|api-ms-win-crt-[a-z0-9_-]+)\.dll$", re.I)
NATIVE = {".dll", ".exe", ".pyd"}


def is_external_crt(name):
    return bool(CRT.fullmatch(Path(name).name))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def remove_app_local_crt(root):
    root = Path(root).resolve()
    internal = root / "_internal"
    if not (root/"LocalCut-Studio.exe").is_file() or not (internal/"python314.dll").is_file():
        raise ValueError("Expected freshly built LocalCut Studio onedir folder")
    if linked(internal):
        raise ValueError("Linked runtime directory refused")
    records = []
    for path in sorted(internal.rglob("*")):
        if linked(path):
            raise ValueError(f"Linked runtime item refused: {path.name}")
        if path.is_file() and is_external_crt(path.name):
            records.append({"path": path.relative_to(root).as_posix(),
                            "sha256": sha(path), "bytes": path.stat().st_size})
    for entry in records:
        (root / entry["path"]).unlink()
    return records


def native_origins(root):
    """Static hash comparison to installed interpreter and Pillow wheel files."""
    base = Path(sys.base_prefix)
    pillow = md.distribution("Pillow")
    pillow_files = {}
    for f in pillow.files or ():
        if str(f).replace("\\","/").lower().startswith("pil/") and Path(str(f)).suffix.lower() in NATIVE:
            p = Path(pillow.locate_file(f))
            if p.is_file():
                pillow_files[p.name.lower()] = p
    entries = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in NATIVE:
            continue
        rel = p.relative_to(root).as_posix()
        h = sha(p)
        origin = "unmatched; inspect exact build provenance"
        if rel == "LocalCut-Studio.exe":
            origin = "locally built PyInstaller executable"
        else:
            possibilities = [(base/p.name, "Python installation root"),
                             (base/"DLLs"/p.name, "Python DLLs"),
                             (base/"tcl"/p.name, "Python Tcl/Tk installation")]
            if p.name.lower() in pillow_files:
                possibilities.append((pillow_files[p.name.lower()], f"Pillow {pillow.version} installed wheel"))
            for src, label in possibilities:
                if src.is_file() and sha(src) == h:
                    origin = label + " (SHA-256 match)"
                    break
        entries.append({"path": rel, "sha256": h, "origin": origin})
    return entries


def windows_metadata(root):
    """Ask Windows to verify Authenticode (does not execute the binaries)."""
    script = r"""
$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
$rows = @(Get-ChildItem -LiteralPath $root -Recurse -File |
  Where-Object { $_.Extension -in '.dll','.pyd','.exe' } |
  ForEach-Object {
    $s = Get-AuthenticodeSignature -LiteralPath $_.FullName
    [pscustomobject]@{
      path = $_.FullName.Substring($root.Length + 1).Replace('\','/')
      file_version = [string]$_.VersionInfo.FileVersion
      product_version = [string]$_.VersionInfo.ProductVersion
      signature_status = [string]$s.Status
      signer = if ($s.SignerCertificate) { [string]$s.SignerCertificate.Subject } else { '' }
    }
  })
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
ConvertTo-Json -InputObject $rows -Depth 3 -Compress
"""
    executable = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    p = subprocess.run([str(executable), "-NoProfile", "-NonInteractive", "-Command", script],
                       cwd=root, capture_output=True, timeout=180, check=True)
    rows = json.loads(p.stdout.decode("utf-8-sig"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Invalid Windows native metadata")
    return rows


def prepare(root, template):
    root = Path(root).resolve()
    notice = root / "ThirdPartyNotices"
    if not notice.is_dir():
        raise ValueError("Run notice collection first")
    removed = remove_app_local_crt(root)
    shutil.copyfile(Path(template), root/"START_LOCALCUT.bat")
    origins = native_origins(root)
    # Record failure rather than imply a signature was checked. Packaging remains
    # a local review candidate; a human must resolve failed or unknown evidence.
    try:
        rows = windows_metadata(root)
        bypath = {row["path"]: row for row in rows}
        if set(bypath) != {row["path"] for row in origins}:
            raise ValueError("Windows metadata inventory differs")
        for row in origins:
            row.update(bypath[row["path"]])
        metadata_status = "collected"
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        metadata_status = f"unavailable ({type(exc).__name__}); manual verification required"
    report = {"schema": 1, "policy": "external Microsoft VC++ Redistributable x64",
              "removed_app_local_crt": removed, "windows_metadata": metadata_status,
              "native": origins}
    (notice/"windows-runtime-evidence.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("App-local Microsoft runtime DLLs removed:", len(removed))
    print("Windows version/signature evidence:", metadata_status)
    return report


if __name__ == "__main__":
    validate_python()
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
