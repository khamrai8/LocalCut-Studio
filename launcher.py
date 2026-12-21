"""Windows portable entry point. Source START.bat also uses this launcher."""
import logging
from logging.handlers import RotatingFileHandler
import os
import queue
import shutil
import threading
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import webbrowser
from portable_runtime import FROZEN, data_dir, find_compatible_ffmpeg, save_ffmpeg, validate_ffmpeg, edition_id, edition_label
from localcut import NAME, VERSION, caption_font
from i18n import LANGUAGE

LOG_PATH = data_dir() / "logs" / "startup.log"


def tx(ko, en):
    return en if LANGUAGE == "en" else ko


def setup_logging():
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger("localcut")
    log.setLevel(logging.INFO)
    if not log.handlers:
        handler = RotatingFileHandler(LOG_PATH, maxBytes=512 * 1024, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
    return log


def dependency_dialog(root, detail):
    """Explicit installation with a responsive, themed setup window."""
    from brand import header_badge
    from ui_theme import setup_theme
    setup_theme(root)
    root.title(f"{NAME} | {tx('최초 실행 설정', 'First-run setup')}")
    root.resizable(True, True)
    root.deiconify()
    frame = ttk.Frame(root, padding=(22, 18))
    frame.pack(fill="both", expand=True)
    header = ttk.Frame(frame, style="Header.TFrame", padding=12)
    header.pack(fill="x", pady=(0, 16))
    header.logo = header_badge(header, 44)
    ttk.Label(header, image=header.logo, style="Header.TLabel").pack(side="left", padx=(0, 12))
    identity = ttk.Frame(header, style="Header.TFrame")
    identity.pack(side="left", fill="x", expand=True)
    ttk.Label(identity, text=NAME, style="Header.TLabel").pack(anchor="w")
    ttk.Label(identity, text=f"{edition_label()} · {VERSION}", style="HeaderMuted.TLabel").pack(anchor="w")
    ttk.Label(frame, text=tx("FFmpeg 준비가 필요합니다", "FFmpeg setup required"),
              style="Section.TLabel").pack(anchor="w")
    desc = ttk.Label(frame, text=tx(
        "영상 출력과 인터뷰 편집에 필요한 FFmpeg를 설치하거나 이미 보유한 실행 파일을 선택하세요.",
        "Install FFmpeg for export and interview editing, or select an existing executable."),
        wraplength=540, justify="left")
    desc.pack(anchor="w", fill="x", pady=(6, 12))
    status = tk.StringVar(value=tx("호환 FFmpeg를 찾지 못했습니다.", "Compatible FFmpeg was not found."))
    status_panel = ttk.Frame(frame, style="Header.TFrame", padding=12)
    status_panel.pack(fill="x", pady=(0, 12))
    status_label = ttk.Label(status_panel, textvariable=status, style="HeaderMuted.TLabel",
                             wraplength=510, justify="left")
    status_label.pack(anchor="w", fill="x")
    progress = ttk.Progressbar(status_panel, mode="indeterminate")
    progress.pack(fill="x", pady=(10, 0))
    outcome = {"path": None}
    events = queue.Queue()
    busy = False
    installer = None
    auto_attempts = 0
    timer = None
    controls = []
    log = logging.getLogger("localcut")
    log.info("Dependency setup opened: %s", detail)

    def update_controls():
        active = busy or installer is not None
        for button in controls:
            button.state(["disabled" if active else "!disabled"])
        if active:
            progress.start(14)
        else:
            progress.stop()

    def check(path=None, automatic=False):
        nonlocal busy, auto_attempts
        if busy or installer is not None:
            return
        if not automatic:
            auto_attempts = 0
        busy = True
        status.set(tx("FFmpeg 실행 환경 확인 중…", "Checking FFmpeg…"))
        update_controls()
        def work():
            try:
                result = validate_ffmpeg(path) if path else find_compatible_ffmpeg()
                events.put((result, None))
            except Exception as exc:
                events.put((None, str(exc)))
        threading.Thread(target=work, daemon=True).start()

    def choose():
        p = filedialog.askopenfilename(parent=root,
            title=tx("FFmpeg 실행 파일 선택", "Select FFmpeg executable"),
            filetypes=[("FFmpeg", "ffmpeg.exe" if os.name == "nt" else "ffmpeg"), ("All files", "*")])
        if p:
            check(p)

    def open_download():
        webbrowser.open("https://ffmpeg.org/download.html")

    def winget():
        nonlocal installer, auto_attempts
        if not messagebox.askyesno(NAME, tx(
            "Windows Package Manager에서 Gyan.FFmpeg를 설치할까요? 설치 창에서 조건을 확인하세요.",
            "Install Gyan.FFmpeg using Windows Package Manager? Review the prompts in its installation window."), parent=root):
            return
        executable = shutil.which("winget.exe")
        if not executable:
            status.set(tx("winget이 없습니다. 공식 다운로드 페이지를 이용하세요.",
                          "winget is unavailable. Use the official download page."))
            return
        try:
            installer = subprocess.Popen([executable, "install", "--id", "Gyan.FFmpeg", "--exact", "--source", "winget"],
                                        creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
            auto_attempts = 0
            status.set(tx("설치 중… 설치 창을 완료하면 자동으로 다시 확인합니다.",
                          "Installing… complete the installer window; LocalCut will check automatically."))
            update_controls()
        except OSError as exc:
            status.set(str(exc))

    def button(text, command, style="TButton"):
        b = ttk.Button(frame, text=text, command=command, style=style)
        b.pack(fill="x", pady=3)
        controls.append(b)
        return b

    if os.name == "nt":
        button(tx("winget으로 FFmpeg 설치", "Install FFmpeg with winget"), winget, "Accent.TButton")
    button(tx("FFmpeg 공식 다운로드 안내", "Open official FFmpeg download page"), open_download)
    button(tx("ffmpeg.exe 직접 선택", "Browse for FFmpeg"), choose)
    row = ttk.Frame(frame)
    row.pack(fill="x", pady=(10, 0))
    retry = ttk.Button(row, text=tx("다시 확인", "Recheck"), command=check)
    retry.pack(side="left", expand=True, fill="x", padx=(0, 4))
    controls.append(retry)

    def close():
        if installer is not None and not messagebox.askyesno(NAME, tx(
                "설치 창은 계속 실행될 수 있습니다. LocalCut Studio를 종료할까요?",
                "The installer may keep running. Exit LocalCut Studio?"), parent=root):
            return
        root.quit()

    ttk.Button(row, text=tx("종료", "Exit"), command=close).pack(side="left", expand=True, fill="x", padx=(4, 0))

    def poll():
        nonlocal installer, busy, auto_attempts, timer
        if installer is not None:
            code = installer.poll()
            if code is not None:
                log.info("WinGet installer exit code: %s", code)
                installer = None
                auto_attempts = 3 if code == 0 else 1
                check(automatic=True)
        try:
            result, error = events.get_nowait()
        except queue.Empty:
            pass
        else:
            busy = False
            if result:
                os.environ["LOCALCUT_FFMPEG"] = result
                try:
                    save_ffmpeg(result)
                except OSError:
                    log.exception("Could not persist FFmpeg path")
                outcome["path"] = result
                root.quit()
                return
            log.warning("FFmpeg check failed: %s", error)
            if auto_attempts > 1:
                auto_attempts -= 1
                # Delay to allow newly installed WinGet package links to settle.
                busy = True
                status.set(tx("설치 경로가 반영되는 중… 다시 확인합니다.",
                              "Waiting for the installation path… checking again."))
                def retry_later():
                    nonlocal busy
                    busy = False
                    check(automatic=True)
                root.after(1700, retry_later)
            else:
                auto_attempts = 0
                status.set(tx("FFmpeg를 찾지 못했거나 사용할 수 없습니다. 직접 선택하거나 다시 확인하세요.",
                              "FFmpeg is missing or incompatible. Browse for it or recheck.") + "\n" + error[:240])
                update_controls()
        timer = root.after(250, poll)

    def resize(event):
        desc.configure(wraplength=max(250, event.width - 10))
        status_label.configure(wraplength=max(220, event.width - 40))

    frame.bind("<Configure>", resize)
    root.protocol("WM_DELETE_WINDOW", close)
    root.update_idletasks()
    width = min(root.winfo_screenwidth()-30, max(610, frame.winfo_reqwidth()))
    height = min(root.winfo_screenheight()-85, max(475, frame.winfo_reqheight()+20))
    root.geometry(f"{width}x{height}")
    root.minsize(min(width, 520), min(height, 450))
    update_controls()
    poll()
    root.mainloop()
    if timer is not None:
        root.after_cancel(timer)
    # The pending delayed callback must not run after setup closes.
    if outcome["path"] is None:
        root.withdraw()
        return None
    root.withdraw()
    for widget in root.winfo_children():
        widget.destroy()
    return outcome["path"]


def smoke_test(log):
    """Exercise packaged imports and actual FFmpeg rendering; no models or GUI."""
    os.environ["LOCALCUT_FFMPEG"] = find_compatible_ffmpeg()
    import maker, editor, smart_editor
    if "--expected-edition" in sys.argv:
        expected = sys.argv[sys.argv.index("--expected-edition")+1]
        assert edition_id() == expected, f"Expected {expected}, got {edition_id()}"
    from ai_runtime import _WORKER, _GUARD
    assert _WORKER.is_file() and _GUARD.is_file(), "Missing AI add-on scripts"
    from PIL import Image
    from brand import ASSETS
    assert (ASSETS/"localcut-icon.png").is_file(), "Missing logo"
    caption_font()
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"smoke.mp4"
        maker.render([dict(path="",kind="메시지",duration=1,caption="",fade=False,title="LocalCut Studio")],[],out,resolution=(1920,1080),crf=19,preset="veryfast")
        duration,audio=maker.probe(out)
        assert out.stat().st_size>0 and abs(duration-1)<0.3 and audio
    log.info("SMOKE TEST PASSED: imports, font, logo, synthetic MP4")
    return 0


def main():
    log=setup_logging()
    log.info("Starting %s %s (%s, frozen=%s)", NAME, VERSION, edition_label(), FROZEN)
    if "--smoke-test" in sys.argv:
        try:return smoke_test(log)
        except Exception:log.exception("SMOKE TEST FAILED");return 1
    from brand import set_app_identity
    set_app_identity()
    try:
        root=tk.Tk();root.withdraw()
    except Exception:
        log.exception("Could not initialize Tk desktop");return 1
    def callback_error(exc_type, exc, trace):
        log.error("GUI callback error",exc_info=(exc_type,exc,trace))
        messagebox.showerror(NAME, tx("오류가 발생했습니다. 로그: ","An error occurred. Log: ")+str(LOG_PATH),parent=root)
    root.report_callback_exception=callback_error
    try:
        if FROZEN and os.name == "nt":
            from binary_terms import require_acceptance
            from portable_runtime import APP_DIR
            if not require_acceptance(root, APP_DIR, data_dir(), tx):
                log.info("Binary terms declined; editor not opened")
                root.destroy()
                return 0
        try:
            os.environ["LOCALCUT_FFMPEG"]=find_compatible_ffmpeg()
        except Exception as exc:
            if not dependency_dialog(root,str(exc)):
                root.destroy();return 0
        import maker
        maker.App(root)
        root.deiconify()
        root.mainloop()
        return 0
    except Exception:
        log.exception("Startup failed")
        messagebox.showerror(NAME,tx("시작에 실패했습니다. 로그: ","Startup failed. Log: ")+str(LOG_PATH),parent=root)
        try:root.destroy()
        except tk.TclError:pass
        return 1


if __name__=="__main__":
    raise SystemExit(main())
