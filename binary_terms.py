"""First-run terms gate for frozen Windows candidates; never accepts on behalf of a user."""
from pathlib import Path
import hashlib
import json
import tempfile

TERMS_NAME = "WINDOWS_BINARY_TERMS.txt"
PYTHON_LICENSE = "ThirdPartyNotices/Python/LICENSE.txt"


def read_terms(app_dir):
    app_dir = Path(app_dir)
    documents = []
    for rel in (TERMS_NAME, PYTHON_LICENSE):
        path = app_dir / rel
        if not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
            raise ValueError("Required binary terms missing or invalid: " + rel)
        raw = path.read_bytes()
        if not raw.strip():
            raise ValueError("Empty binary terms: " + rel)
        documents.append((rel, raw))
    if b"Microsoft Distributable Code" not in documents[1][1]:
        raise ValueError("Expected Windows CPython license with Microsoft terms")
    h = hashlib.sha256()
    for name, raw in documents:
        h.update(name.encode("ascii") + b"\0" + hashlib.sha256(raw).digest())
    display = "\n\n".join(name + "\n" + "=" * 45 + "\n" +
                          raw.decode("utf-8-sig") for name, raw in documents)
    return h.hexdigest(), display


def accepted(path, digest):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data == {"schema": 1, "accepted_terms_sha256": digest}
    except (OSError, ValueError):
        return False


def record_acceptance(path, digest):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as stream:
            tmp = Path(stream.name)
            json.dump({"schema": 1, "accepted_terms_sha256": digest}, stream)
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def require_acceptance(root, app_dir, data_dir, tx):
    import tkinter as tk
    from tkinter import ttk, messagebox
    digest, display = read_terms(app_dir)
    path = Path(data_dir) / "binary-terms-acceptance.json"
    if accepted(path, digest):
        return True
    dialog = tk.Toplevel(root)
    dialog.title(tx("Windows 바이너리 이용 조건", "Windows binary terms"))
    dialog.geometry(f"{min(780, dialog.winfo_screenwidth()-40)}x{min(610, dialog.winfo_screenheight()-80)}")
    frame = ttk.Frame(dialog, padding=16)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text=tx(
        "Windows 바이너리에 포함된 제3자 코드의 이용 조건을 읽고 확인해 주세요.",
        "Read the conditions for third-party code in this Windows binary."),
        wraplength=620, justify="left").pack(fill="x", pady=(0, 10))
    body = ttk.Frame(frame)
    body.pack(fill="both", expand=True)
    scroll = ttk.Scrollbar(body)
    scroll.pack(side="right", fill="y")
    content = tk.Text(body, wrap="word", yscrollcommand=scroll.set, padx=8, pady=8)
    content.pack(fill="both", expand=True)
    scroll.configure(command=content.yview)
    content.insert("1.0", display)
    content.configure(state="disabled")
    agreed = tk.BooleanVar(value=False)
    outcome = {"accepted": False}
    row = ttk.Frame(frame)
    row.pack(fill="x", pady=(10, 0))
    proceed = ttk.Button(row, text=tx("동의하고 계속", "Accept and continue"), state="disabled")

    def accept():
        if not agreed.get():
            return
        try:
            record_acceptance(path, digest)
        except OSError as exc:
            messagebox.showerror(dialog.title(), str(exc), parent=dialog)
            return
        outcome["accepted"] = True
        dialog.destroy()

    proceed.configure(command=accept)
    ttk.Checkbutton(frame, text=tx("조건을 읽었으며 동의합니다.", "I have read and agree to the conditions."),
                    variable=agreed, command=lambda: proceed.configure(
                        state="normal" if agreed.get() else "disabled")).pack(anchor="w", before=row)
    ttk.Button(row, text=tx("동의하지 않고 종료", "Decline and exit"), command=dialog.destroy).pack(side="left")
    proceed.pack(side="right")
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    dialog.grab_set()
    root.wait_window(dialog)
    return outcome["accepted"]
