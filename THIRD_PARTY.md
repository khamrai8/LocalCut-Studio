# Third-party components

LocalCut Studio's own source is MIT. External software retains its own license.
The source archive contains original application code, assets and documentation.
This table is a dependency inventory, not a determination of compliance.

| Component | Role | Upstream |
| --- | --- | --- |
| CPython / Tcl/Tk | GUI and interpreter, bundled in Standard | https://www.python.org/ |
| Pillow | Image processing, bundled in Standard | https://github.com/python-pillow/Pillow |
| PyInstaller | Build tool / bootloader | https://pyinstaller.org/en/stable/license.html |
| OpenSSL, compression libraries | Bundled native runtime components | https://openssl-library.org/ |
| Microsoft Visual C++ runtime | Separately installed prerequisite; linked-code conditions remain | https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist |
| FFmpeg | Separately installed executable | https://ffmpeg.org/legal.html |
| pip-audit | Build/local add-on security checking (not distributed as part of EXE) | https://github.com/pypa/pip-audit |
| faster-whisper, PyAV, CTranslate2, ONNX Runtime | Optional user-installed AI packages | https://github.com/SYSTRAN/faster-whisper ; https://github.com/PyAV-Org/PyAV ; https://github.com/OpenNMT/CTranslate2 ; https://github.com/microsoft/onnxruntime |
| Whisper small / Qwen3 | User-downloaded local model weights | https://github.com/openai/whisper ; https://ollama.com/library/qwen3 |
| Ollama / DeepFilterNet | Separately installed local programs | https://ollama.com/ ; https://github.com/Rikorose/DeepFilterNet |

The v0.4.1 AI candidate bundled disputed codec-related licenses and other
native libraries with separate terms. v0.4.2 removes them from the EXE
distribution rather than assuming the source package license applies to all
DLLs. No public Full binary is supported. PyAV's upstream wheel still includes
FFmpeg and other native code; those components remain subject to applicable terms.

See DISTRIBUTION_REVIEW.md for retained native review obligations and security
checks. Keep user media, project JSON, transcripts, caches, fonts, model weights,
external tools and built runtime folders out of Git.

0.4.4 collects upstream native notices using the exact Python 3.14.11 release
and its Windows x64 SPDX source archive hashes. See NativeSources/manifest.json
in a built review packet. Microsoft app-local CRT DLLs are excluded; see
WINDOWS_RUNTIME_TERMS.md for prerequisites and linked-code obligations.

See [THIRD_PARTY_CREDITS.md](THIRD_PARTY_CREDITS.md) for product-level FreeType
and Independent JPEG Group acknowledgments. 0.4.4 also collects exact HACL*
headers from the pinned CPython archive and checks the installed Pillow codec
notice sections. Windows binary terms are a review draft; see WINDOWS_BINARY_TERMS.txt.
