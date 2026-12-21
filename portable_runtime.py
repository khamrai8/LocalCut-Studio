"""Frozen/source dependency discovery and local runtime settings.

No network calls or model downloads are performed by discovery.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def data_dir():
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    return base / "LocalCut-Studio"


def runtime_config():
    return data_dir() / "runtime.json"


def saved_ffmpeg():
    try:
        value = json.loads(runtime_config().read_text(encoding="utf-8")).get("ffmpeg", "")
        return value if isinstance(value, str) else ""
    except (OSError, ValueError, AttributeError, TypeError):
        return ""


def save_ffmpeg(path):
    """Store only an explicitly selected, validated executable path."""
    path = str(Path(path).resolve())
    cfg = runtime_config()
    cfg.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=cfg.parent, mode="w", encoding="utf-8", delete=False) as f:
            tmp = Path(f.name)
            json.dump({"ffmpeg": path}, f, ensure_ascii=False, indent=2)
        tmp.replace(cfg)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def windows_install_candidates(local, program, name):
    """Known WinGet locations, including unpacked portable packages.

    Search narrowly by package ID and expected bin layout, not the whole disk.
    """
    for base in (Path(local) / "Microsoft" / "WinGet", Path(program) / "WinGet"):
        yield base / "Links" / name
        packages = base / "Packages"
        try:
            for package in sorted(packages.glob("Gyan.FFmpeg_*"), reverse=True):
                yield package / name
                yield package / "bin" / name
                yield from sorted(package.glob("*/bin/" + name))
        except OSError:
            continue


def fresh_windows_path():
    """Read current registry PATH without restarting or changing process PATH."""
    if os.name != "nt":
        return ""
    import winreg
    parts = []
    for hive, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, r"Environment")):
        try:
            with winreg.OpenKey(hive, key) as handle:
                value, _ = winreg.QueryValueEx(handle, "Path")
                if isinstance(value, str):
                    parts.append(winreg.ExpandEnvironmentStrings(value))
        except OSError:
            continue
    return os.pathsep.join(parts)


def ffmpeg_candidates():
    custom = os.environ.get("LOCALCUT_FFMPEG")
    if custom:
        found = shutil.which(custom)
        if not found:
            raise RuntimeError("LOCALCUT_FFMPEG does not point to an executable.")
        yield str(Path(found).resolve())
        return
    name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    saved = saved_ffmpeg()
    candidates = [Path(saved)] if saved else []
    candidates += [APP_DIR / name, APP_DIR / "ffmpeg" / "bin" / name]
    if os.name == "nt":
        local = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        program = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        candidates.extend(windows_install_candidates(local, program, name))
    seen = set()
    def unique(path):
        if not path:
            return None
        p = str(Path(path).resolve())
        key = os.path.normcase(p)
        if key in seen:
            return None
        seen.add(key)
        return p
    for path in candidates:
        try:
            if path.is_file():
                p = unique(path)
                if p:
                    yield p
        except OSError:
            continue
    if os.name == "nt":
        fresh = fresh_windows_path()
        if fresh:
            p = unique(shutil.which(name, path=fresh))
            if p:
                yield p
    p = unique(shutil.which(name))
    if p:
        yield p


def find_ffmpeg():
    for path in ffmpeg_candidates():
        return path
    raise RuntimeError("FFmpeg not found. Install FFmpeg or select the executable.")


def find_compatible_ffmpeg():
    """Skip stale or incompatible saved/install candidates, respecting explicit override."""
    errors = []
    for path in ffmpeg_candidates():
        try:
            return validate_ffmpeg(path)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            errors.append(f"{Path(path).name}: {exc}")
    if errors:
        raise RuntimeError("No compatible FFmpeg found. " + "; ".join(errors[:3]))
    raise RuntimeError("FFmpeg not found. Install FFmpeg or select the executable.")


def validate_ffmpeg(path):
    """Verify the executable and the two encoders used by the editor."""
    path = str(path)
    proc = subprocess.run([path, "-hide_banner", "-encoders"], capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=15, creationflags=CREATE_NO_WINDOW)
    if proc.returncode:
        raise RuntimeError("FFmpeg could not list encoders.")
    encoders = set()
    for line in (proc.stdout + "\n" + proc.stderr).splitlines():
        match = re.match(r"^\s*[A-Z.]{6}\s+(\S+)", line)
        if match:
            encoders.add(match.group(1))
    required = {"libx264", "aac"}
    if not required <= encoders:
        raise RuntimeError("Required FFmpeg encoders missing: " + ", ".join(sorted(required - encoders)))
    return path


def ai_engine_available():
    """Cheap readiness check; actual worker validates native dependencies before use."""
    from ai_runtime import active_python
    return active_python() is not None


def edition_id():
    # There is only one portable binary. AI is a user-installed add-on.
    return "standard" if FROZEN else "source"


def edition_label():
    return "Standard + optional AI" if FROZEN else "Source Edition"
