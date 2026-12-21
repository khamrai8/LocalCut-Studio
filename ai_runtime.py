"""Install an optional user-local AI environment; the portable ZIP contains no AI DLLs.

Only the explicit setup operation downloads packages/model. Inference uses local
files and a separate Python process, not imports into the frozen application.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid

from portable_runtime import data_dir, CREATE_NO_WINDOW
from localcut import RESOURCE_ROOT

PYTHON_GUIDE = "https://www.python.org/downloads/windows/"
REQUIREMENTS = ("faster-whisper>=1.2.1,<2", "av>=19.1.0,<20",
                "ctranslate2>=4.9.4,<5", "onnxruntime>=1.32,<2")
PIP_FLAGS = ("--isolated", "--disable-pip-version-check", "--no-input")
INSTALL_FLAGS = ("--index-url", "https://pypi.org/simple", "--only-binary=:all:", "--no-cache-dir")
CREATE_LOCK = threading.Lock()
_WORKER = RESOURCE_ROOT / "ai_worker.py"
_GUARD = RESOURCE_ROOT / "release_guard.py"


def runtime_root():
    return data_dir() / "ai-runtime-v042"


def env_python(folder):
    return folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def active_python():
    try:
        root = runtime_root()
        cfg = json.loads((root / "active.json").read_text(encoding="utf-8"))
        name = cfg["environment"]
        if not isinstance(name, str) or not re.fullmatch(r"env-[0-9a-f]{32}", name):
            return None
        folder = root / name
        p = env_python(folder)
        if (folder / "ready.json").is_file() and p.is_file():
            return p
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def clean_env(offline=True):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ("PYTHON", "PIP_", "_PYI_", "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"))}
    env.update(PIP_CONFIG_FILE=os.devnull, PYTHONUTF8="1", HF_HUB_DISABLE_TELEMETRY="1",
               HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_ENDPOINT="https://huggingface.co")
    if offline:
        env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    else:
        env.pop("HF_HUB_OFFLINE", None)
        env.pop("TRANSFORMERS_OFFLINE", None)
    # Restore the original library search path in a frozen Linux process.
    if getattr(sys, "frozen", False):
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
        else:
            env.pop("LD_LIBRARY_PATH", None)
    return env


def external_run(args, log=None, timeout=3600, offline=True):
    """No shell, inherited Python paths or PyInstaller DLL directory."""
    command = [str(x) for x in args]
    with CREATE_LOCK:
        kernel = None
        if os.name == "nt" and getattr(sys, "frozen", False):
            import ctypes
            kernel = ctypes.windll.kernel32
            kernel.SetDllDirectoryW(None)
        try:
            child = subprocess.Popen(command, cwd=str(runtime_root()), env=clean_env(offline),
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     creationflags=CREATE_NO_WINDOW)
        finally:
            if kernel is not None:
                kernel.SetDllDirectoryW(str(sys._MEIPASS))
    try:
        output, _ = child.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        child.kill()
        child.communicate()
        raise RuntimeError("AI runtime operation timed out")
    detail = output.decode("utf-8", errors="replace")
    if log and detail.strip():
        log(detail[-3500:])
    if child.returncode:
        raise RuntimeError(detail[-2000:] or f"External Python exited with {child.returncode}")
    return detail


def run_worker(python, action, *args, offline=True, timeout=3600):
    runtime_root().mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="worker-", dir=runtime_root()) as td:
        result = Path(td) / "result.json"
        external_run([python, "-I", "-X", "utf8", _WORKER, action, result, _GUARD, *args],
                     timeout=timeout, offline=offline)
        return json.loads(result.read_text(encoding="utf-8"))


def choose_python():
    if os.name != "nt":
        raise RuntimeError("Automatic AI setup is supported on Windows x64 only.")
    launcher = shutil.which("py.exe")
    if not launcher:
        raise RuntimeError("Python launcher is missing. Install Python 3.14 x64 from python.org.")
    # py -3.14 may resolve a Windows install-manager runtime; check it before use.
    result = external_run([launcher, "-3.14", "-I", "-X", "utf8", "-c", "import sys;print(sys.executable)"], timeout=60)
    path = Path(result.strip().splitlines()[-1])
    if not path.is_absolute() or not path.is_file():
        raise RuntimeError("Could not resolve Python 3.14 executable.")
    external_run([path, "-I", "-X", "utf8", _GUARD], timeout=60)
    return path


def install(log, python=None):
    """Build a fresh environment and activate only after successful checks."""
    root = runtime_root()
    root.mkdir(parents=True, exist_ok=True)
    python = Path(python) if python else choose_python()
    external_run([python, "-I", "-X", "utf8", _GUARD], timeout=60)
    folder = root / ("env-" + uuid.uuid4().hex)
    audit_folder = root / ("audit-" + uuid.uuid4().hex)
    committed = False
    try:
        log("Creating isolated AI virtual environment…")
        external_run([python, "-I", "-X", "utf8", "-m", "venv", folder], log, timeout=300)
        p = env_python(folder)
        log("Installing AI wheels directly from PyPI (no source builds)…")
        external_run([p, "-I", "-X", "utf8", "-m", "pip", *PIP_FLAGS, "install", *INSTALL_FLAGS,
                      "--upgrade", "pip", *REQUIREMENTS], log, offline=False)
        external_run([p, "-I", "-X", "utf8", "-m", "pip", *PIP_FLAGS, "check"], log)
        log("Checking Python package vulnerabilities…")
        external_run([python, "-I", "-X", "utf8", "-m", "venv", audit_folder], log, timeout=300)
        ap = env_python(audit_folder)
        external_run([ap, "-I", "-X", "utf8", "-m", "pip", *PIP_FLAGS, "install", *INSTALL_FLAGS,
                      "pip-audit>=2.9,<3"], log, offline=False)
        audit = folder / "dependency-audit.json"
        site = folder / "Lib/site-packages"
        external_run([ap, "-I", "-X", "utf8", "-m", "pip_audit", "--strict", "--path", site,
                      "--format", "json", "--output", audit], log, offline=False, timeout=600)
        from release_guard import validate_audit
        validate_audit(audit)
        log("Checking native SSL DLLs and AI module imports…")
        details = run_worker(p, "check", timeout=180)
        (folder / "ready.json").write_text(json.dumps(details, indent=2), encoding="utf-8")
        new = root / (f".active-{uuid.uuid4().hex}.json")
        try:
            new.write_text(json.dumps({"environment": folder.name}), encoding="utf-8")
            new.replace(root / "active.json")
        finally:
            new.unlink(missing_ok=True)
        committed = True
        log("AI runtime installed. Existing working environments have been retained.")
        return details
    finally:
        shutil.rmtree(audit_folder, ignore_errors=True)
        if not committed:
            shutil.rmtree(folder, ignore_errors=True)


def prepare_model():
    python = active_python()
    if not python:
        raise RuntimeError("Install the AI runtime first.")
    return run_worker(python, "prepare", offline=False)


def transcribe(src, total, ffmpeg):
    python = active_python()
    if not python:
        raise RuntimeError("Install the AI runtime first.")
    return run_worker(python, "transcribe", Path(src).resolve(), str(total), Path(ffmpeg).resolve(),
                      timeout=max(1800, min(14400, int(total * 12 + 300))))
