"""Explicit optional runtime and model setup; nothing downloads at startup."""
import threading
import queue
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import webbrowser

from portable_runtime import find_ffmpeg, data_dir
from i18n import LANGUAGE
from localcut import NAME
import ai_runtime as rt


def tx(ko,en):
    return en if LANGUAGE=="en" else ko


def open_setup(parent):
    from maker import setup_theme, module_header, scroll_panel
    w=tk.Toplevel(parent)
    w.title(NAME+" | "+tx("실행 환경 / AI 설정","Runtime / AI setup"))
    w.geometry("730x670");w.minsize(580,460);setup_theme(w)
    module_header(w,tx("실행 환경 / AI 설정","Runtime / AI setup"),
                  tx("독립 AI 추가 기능 · 로컬 실행","Separate AI add-on · local execution"))
    footer=ttk.Frame(w,padding=10);footer.pack(side="bottom",fill="x")
    area=scroll_panel(w)
    events=queue.Queue();busy=False
    runtime_status=tk.StringVar()
    status=tk.StringVar(value=tx("준비","Ready"))
    python_path=[None]
    controls=[]
    def label(text, **kwargs):
        ttk.Label(area,text=text,wraplength=640,**kwargs).pack(anchor="w",fill="x",padx=12,pady=4)
    def btn(text,fn,style="TButton"):
        b=ttk.Button(area,text=text,command=fn,style=style)
        b.pack(fill="x",padx=12,pady=3);controls.append(b);return b
    try:ff=find_ffmpeg()
    except Exception as exc:ff=str(exc)
    label("FFmpeg: "+ff,style="Muted.TLabel")
    label(tx("1. AI 실행환경","1. AI runtime"),style="Section.TLabel")
    label(tx("Python 3.14 x64 (3.14.11 이상)를 설치하세요. AI 엔진은 공식 PyPI에서 별도 설치되며 관리자 권한은 필요하지 않습니다.",
             "Install Python 3.14 x64 (3.14.11 or newer). AI packages are installed separately from PyPI without admin rights."))
    def refresh():
        p=rt.active_python()
        runtime_status.set(tx("AI 실행환경 설치됨","AI runtime installed") if p else tx("AI 실행환경 미설치","AI runtime not installed"))
        prepare_btn.state(["!disabled" if p and not busy else "disabled"])
    ttk.Label(area,textvariable=runtime_status,style="Section.TLabel").pack(anchor="w",padx=12,pady=4)
    btn(tx("Python 공식 다운로드 페이지","Open official Python download"),lambda:webbrowser.open(rt.PYTHON_GUIDE))
    def select_python():
        p=filedialog.askopenfilename(parent=w,title="Python 3.14 x64",filetypes=[("Python","python.exe"),("All files","*")])
        if p:
            python_path[0]=p;status.set(p)
    btn(tx("Python 실행 파일 직접 선택 (선택 사항)","Browse for Python executable (optional)"),select_python)
    def run_task(fn,consent):
        nonlocal busy
        if busy or not messagebox.askyesno(NAME,consent,parent=w):return
        busy=True
        for b in controls:b.state(["disabled"])
        progress.start(12);status.set(tx("설치/검사 중…","Installing / checking…"))
        def log(t):events.put(("log",str(t)))
        def work():
            try:fn(log);events.put(("done",tx("완료","Completed")))
            except Exception as exc:events.put(("error",str(exc)))
        threading.Thread(target=work,daemon=True).start()
    btn(tx("AI 실행환경 설치 / 업데이트","Install / update AI runtime"),
        lambda:run_task(lambda log:rt.install(log,python_path[0]),
           tx("공식 PyPI에서 패키지를 다운로드하고 취약점/라이선스 관련 런타임 검사를 진행할까요? 수백 MB의 다운로드와 추가 저장공간이 필요합니다. 기존 실행환경은 새 환경이 성공할 때까지 유지됩니다.",
              "Download packages from PyPI and run dependency/native checks? Several hundred MB of downloads and extra disk space are needed. Existing environments are retained.")),
        "Accent.TButton")
    label(tx("2. 음성인식 모델","2. Speech model"),style="Section.TLabel")
    prepare_btn=btn(tx("Whisper small 모델 준비","Prepare Whisper small model"),
                    lambda:run_task(lambda log:rt.prepare_model(),
                      tx("공식 모델 저장소에서 Whisper small을 다운로드하거나 캐시를 확인할까요? 영상은 전송하지 않습니다.",
                         "Download Whisper small from its upstream model repository or check the cache? No video is uploaded.")))
    label(tx("3. 로컬 LLM (Ollama)","3. Local LLM (Ollama)"),style="Section.TLabel")
    btn(tx("Ollama 공식 설치 페이지","Open Ollama installer"),lambda:webbrowser.open("https://ollama.com/download/windows"))
    def copy_command():
        w.clipboard_clear();w.clipboard_append("ollama pull qwen3:4b");status.set(tx("복사 완료","Copied"))
    btn(tx("Qwen3 4B 설치 명령 복사","Copy Qwen3 4B install command"),copy_command)
    label(tx("Ollama의 클라우드 기능을 끄고 다시 시작하세요 (OLLAMA_NO_CLOUD=1). 준비 후 AI 축약 메뉴를 사용하세요.",
             "Disable Ollama cloud features and restart it (OLLAMA_NO_CLOUD=1). Then use AI Shortening."),style="Muted.TLabel")
    btn(tx("Ollama 로컬 전용 설정 안내","Ollama local-only instructions"),lambda:webbrowser.open("https://docs.ollama.com/faq"))
    def open_folder():
        import os
        rt.runtime_root().mkdir(parents=True,exist_ok=True)
        if os.name=="nt":
            os.startfile(str(rt.runtime_root()))
        else:
            messagebox.showinfo(NAME,str(rt.runtime_root()),parent=w)
    btn(tx("AI 설치 폴더 열기","Open AI runtime folder"),open_folder)
    progress=ttk.Progressbar(footer,mode="indeterminate");progress.pack(fill="x")
    ttk.Label(footer,textvariable=status,wraplength=650,style="Muted.TLabel").pack(anchor="w",pady=5)
    refresh()
    def poll():
        nonlocal busy
        while True:
            try:kind,detail=events.get_nowait()
            except queue.Empty:break
            if kind=="log":status.set(detail[-500:])
            else:
                busy=False;progress.stop()
                for b in controls:b.state(["!disabled"])
                refresh()
                status.set(detail[-600:])
                if kind=="error":messagebox.showerror(NAME,detail[-1800:],parent=w)
        if w.winfo_exists():w.after(180,poll)
    def close():
        if busy:messagebox.showinfo(NAME,tx("설치가 끝난 뒤 닫아 주세요.","Wait for installation to finish."),parent=w)
        else:w.destroy()
    w.protocol("WM_DELETE_WINDOW",close);poll();return w
