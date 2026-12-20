# LocalCut Studio

![LocalCut Studio](assets/localcut-wordmark.png)

**Your videos. Your AI. Your machine.**

[한국어 안내](README_KO.md) · v0.3.1-alpha · Windows-first · English / 한국어 UI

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

## Quick start (Windows)

1. Install [Python 3.12](https://www.python.org/downloads/windows/) with the Python launcher and Tkinter.
2. Extract the LocalCut Studio source archive into a new folder.
3. Run `SETUP.bat` once to create a virtual environment and install the basic dependencies.
4. Run `START.bat` to open the editor.

To change the interface language, use **Tools → Language** (도구 → 언어 / Language), save your work, and restart.

Internet access is needed to install packages and optional models. Normal startup does not reinstall dependencies. The basic editor runs without Ollama or speech-recognition models.

### Optional AI setup

1. Install and start [Ollama](https://ollama.com/download/windows).
2. Run `SETUP.bat` first, then `INSTALL_AI.bat`. The AI installer downloads faster-whisper dependencies, Whisper small and Qwen3 4B.
3. Start LocalCut Studio and choose **AI Shortening**.
4. Add videos, choose an editing strength and cut types, then run the selected files or the full list.

Recognition runs on CPU (INT8). A dedicated GPU is not required by that path; model performance and memory needs depend on the system. To use the optional 8B model, run `ollama pull qwen3:8b` separately.

### Try the demo

The screenshots use a synthetic 34-second demo with landscapes, text cards, two music tracks and synthetic narration. The demo project and sample MP4 are intended as separate release downloads, not part of the source archive.

Extract the demo ZIP, keep the `demo` folder intact, and open `demo-project.json` within LocalCut Studio. Select scenes to inspect captions and layouts; export to a new MP4 file.

### Projects and output

Media are referenced from the project JSON, not embedded. Keep the JSON and its local media folder together when moving a project. Relative paths resolve beside the selected project first; older application-root-relative paths are also supported. External media retain absolute paths, which may need to be restored if moved.

Use new output filenames. Original media are not deleted by the app. The preview is a selected-scene view, not a real-time playback of the fully composed production. Music timing is absolute and does not shift automatically when scenes are reordered.

For FFmpeg configuration, optional denoising, custom fonts, upgrading and detailed operation, see the [Korean guide](README_KO.md).

## Local processing and privacy

- Normal media processing happens on your computer.
- Optional speech analysis uses a local Whisper model and Ollama on `127.0.0.1:11434`.
- This application does not add remote analytics or telemetry. This is not an audited privacy guarantee for external dependencies.
- The AI installer downloads packages and models; the runtime expects the Whisper model to be cached.
- Project files and transcript caches can contain personal information. The Windows cache is under `%LOCALAPPDATA%\LocalCut-Studio\ai_cache`; review and remove unneeded files.
- Source distribution does not bundle Python, FFmpeg binaries, models, corporate fonts or personal media.

## Development and verification

Python · Tkinter · Pillow · FFmpeg · optional faster-whisper and Ollama.

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The earlier Windows build and real-project export were verified by the project owner. In 0.3.1, the owner confirmed the Windows main window, Interview Editor, AI Shortening window and portable demo loading. Synthetic media-processing and project-path tests were run in the development environment; the GUI test skips without a display.

A fresh 0.3.1 Windows installation, Windows demo export and live AI processing have not yet been confirmed. There is no promise of model accuracy, real-time preview, HDR tone mapping or multitrack video editing.

See [CHANGELOG.md](CHANGELOG.md) for changes and [THIRD_PARTY.md](THIRD_PARTY.md) for the dependency inventory and redistribution checklist.

## License

This is a release-preparation draft. The project's license is pending owner approval; an open-source license is not yet granted. Do not publish this archive as an open-source release until the license and applicable third-party terms are confirmed.

## Contributors & Credits

- **[khamrai8](https://github.com/khamrai8)** — Creator & Project Maintainer
  - Project planning, requirements, real-world testing and quality validation.

- **ChatGPT (OpenAI)** — AI Development Partner
  - Assisted with architecture, implementation, UI/UX design, debugging and documentation.

Built through human-AI collaboration.
