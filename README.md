# LocalCut Studio

![LocalCut Studio](assets/localcut-wordmark.png)

**Your videos. Your AI. Your machine.**

[한국어 안내](README_KO.md) · v0.4.4-alpha source release · Windows-first · English / 한국어 UI

A local desktop video-making toolkit for combining photos, clips, captions and music, cleaning up interviews, and using local AI to shorten speech based on its content.

Create event recaps, photo stories, presentations or interview compilations without sending your media to a cloud editing service.

## Video maker

![Video maker with a portable demo project](assets/screenshots/main.webp)

- Arrange photos, video clips and intro, middle and end cards.
- Add multiline captions with adjustable placement, size and opacity, including a separate caption band to keep photos visible.
- Reorder multiple scenes, set photo durations and save projects as JSON.
- Mix multiple music tracks with adjustable timing and automatic volume reduction during interviews.
- Export H.264 MP4 at 30 fps in FHD, QHD or 4K, with quality and speed controls.

## Interview Editor

![Interview Editor settings](assets/screenshots/interview-editor.webp)

Process selected videos in a batch, using silence removal, speed adjustment, noise reduction and volume normalization independently. Basic FFmpeg audio processing does not require AI. Optional DeepFilterNet denoising uses a separately installed executable.

## AI Shortening

![AI Shortening settings](assets/screenshots/ai-shortening.webp)

Local speech recognition (faster-whisper) and a local Ollama language model identify candidate cuts involving repeated statements, unnecessary fillers, digressions or topics you specify.

Editing is content-based rather than forced to a fixed duration. The original speech order is preserved, and JSON reports are generated for review. **Review the edits and the final video before use.** Current speech recognition is configured for Korean; the English interface does not enable English-language recognition.

## Download and run

**This alpha is a source-only release.** Download the source ZIP, install Python
from python.org yourself and run `FIRST_RUN.bat`. No prebuilt EXE, Microsoft
runtime, Python/Pillow binaries, FFmpeg, AI models or AI runtime are shipped.
See [PUBLIC_RELEASE.md](PUBLIC_RELEASE.md) for release scope and Microsoft
redistribution review. The instructions below describe optional local builds.

## Windows portable EXE (local build candidate — not for redistribution)

One portable **Standard** EXE, with an optional user-local AI add-on. Basic editing
requires no separately installed Python; FFmpeg is installed separately. AI
users need current Python 3.14 x64, Ollama and downloaded models.

Build on Windows x64 using `BUILD_WINDOWS.bat` (exact Python 3.14.11 and OpenSSL
3.5.10 release profile). It runs a package vulnerability audit, rejects
unexpected AI/model/FFmpeg files and legacy OpenSSL DLLs, collects notices,
and generates a candidate ZIP, SHA-256, file inventory and REVIEW packet.
0.4.4 adds vendored HACL* notice extraction, explicit FreeType/JPEG credit,
Pillow codec notice evidence, Windows binary terms confirmation and paired ZIP verification.
The app-local Microsoft CRT DLLs are excluded; start with START_LOCALCUT.bat
and install the official x64 VC++ runtime separately if prompted.
No compiled Windows executable is included in this source archive.
The old bundled Full/AI edition is retired. See [PORTABLE.md](PORTABLE.md)
and [DISTRIBUTION_REVIEW.md](DISTRIBUTION_REVIEW.md) before publishing.

## Quick start (Windows)

1. Install [Python 3.14 x64 (3.14.11 or newer)](https://www.python.org/downloads/windows/) with the Python launcher and Tkinter.
2. Extract the LocalCut Studio source archive into a new folder.
3. Run `FIRST_RUN.bat` to create a virtual environment, install basic dependencies from PyPI and start the editor. Alternatively use `SETUP.bat` then `START.bat`.
4. On later launches, use `START.bat`.

To change the interface language, use **Tools → Language** (도구 → 언어 / Language), save your work, and restart.

Initial source setup also audits the installed package versions and stops if the audit fails. Later startup checks the recorded versions, not a live vulnerability database; rerun SETUP.bat periodically. Internet access is needed to install packages and optional models. Normal startup does not reinstall dependencies. The basic editor runs without Ollama or speech-recognition models.

### Optional AI setup

1. Open **Tools → Runtime / AI setup** in either source or EXE.
2. Install Python 3.14 x64 if needed. Choose **Install / update AI runtime**.
3. Choose **Prepare Whisper small model**. Install [Ollama](https://ollama.com/download/windows),
   disable its cloud features and restart it, and run `ollama pull qwen3:4b`.
4. Choose **AI Shortening**, add interviews, configure the cut types and process selected files or all.

The add-on installs upstream binary wheels into a separate user-local virtual
environment, checks known Python-package vulnerabilities and recognizable
OpenSSL DLLs, then activates it only on success. It never bundles that environment
into release ZIPs. No models are downloaded automatically at inference time.

Recognition runs on CPU (INT8). A dedicated GPU is not required by that path; model performance and memory needs depend on the system. To use the optional 8B model, run `ollama pull qwen3:8b` separately.

### Try the demo

The screenshots use a synthetic 34-second demo with landscapes, text cards, two music tracks and synthetic narration. The demo project and sample MP4 are available from the [v0.3.1-alpha release](https://github.com/khamrai8/LocalCut-Studio/releases/tag/v0.3.1-alpha), not included in this source archive.

Extract the demo ZIP, keep the `demo` folder intact, and open `demo-project.json` within LocalCut Studio. Select scenes to inspect captions and layouts; export to a new MP4 file.

### Projects and output

Media are referenced from the project JSON, not embedded. Keep the JSON and its local media folder together when moving a project. Relative paths resolve beside the selected project first; older application-root-relative paths are also supported. External media retain absolute paths, which may need to be restored if moved.

Use new output filenames. Original media are not deleted by the app. The preview is a selected-scene view, not a real-time playback of the fully composed production. Music timing is absolute and does not shift automatically when scenes are reordered.

For FFmpeg configuration, optional denoising, custom fonts, upgrading and detailed operation, see the [Korean guide](README_KO.md).

## Local processing and privacy

- Normal media processing happens on your computer.
- Optional speech analysis uses a separate offline-mode Whisper process and Ollama on `127.0.0.1:11434`. Redirects and recognizable cloud models are rejected. Configure Ollama local-only mode yourself; this is not network isolation.
- This application does not add remote analytics or telemetry. This is not an audited privacy guarantee for external dependencies.
- The AI installer downloads packages and models; the runtime expects the Whisper model to be cached.
- Project files and transcript caches can contain personal information. The Windows cache is under `%LOCALAPPDATA%\LocalCut-Studio\ai_cache`; review and remove unneeded files.
- Source distribution does not bundle Python, FFmpeg binaries, models, corporate fonts or personal media.

## Development and verification

Python · Tkinter · Pillow · FFmpeg · optional faster-whisper and Ollama.

```bat
.venv-044\Scripts\python.exe -m unittest discover -s tests -v
```

The earlier Windows build and real-project export were verified by the project owner. In 0.3.1, the owner confirmed the Windows main window, Interview Editor, AI Shortening window and portable demo loading. Synthetic media-processing and project-path tests were run in the development environment; the GUI test skips without a display.

The project owner reported successful 0.4.0 Windows builds and launches of both
editions, Standard MP4 export and AI Edition interview shortening. The owner
also reported successful 0.4.2 and 0.4.3 Windows EXE, AI setup and shortening.
For 0.4.4 the owner confirmed launching START_LOCALCUT.bat, the first-run
terms dialog and successful operation. 0.4.4 reuses the compatible 0.4.2 AI runtime.
A fresh-machine test and exact native license/security review remain required
before binary publication. The source-only first-run procedure has not been
independently verified on a clean Windows PC. There is no promise of model accuracy, real-time preview,
HDR tone mapping or multitrack video editing.

The source-only release is the distribution path while binary redistribution is under review.
See [THIRD_PARTY_CREDITS.md](THIRD_PARTY_CREDITS.md).

See [CHANGELOG.md](CHANGELOG.md) for changes and [THIRD_PARTY.md](THIRD_PARTY.md) for the dependency inventory and redistribution checklist.

## License

LocalCut Studio is licensed under the MIT License.

See [LICENSE](LICENSE) for details.
Third-party dependencies are subject to their respective licenses.

## Contributors & Credits

- **[khamrai8](https://github.com/khamrai8)** — Creator & Project Maintainer
  - Project planning, requirements, real-world testing and quality validation.
- **ChatGPT (OpenAI)** — AI Development Partner
  - Assisted with architecture, implementation, UI/UX design, debugging and documentation.

Built through human-AI collaboration.
