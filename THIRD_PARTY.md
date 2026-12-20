# Third-party components

This is an inventory and a release-review checklist, not a license determination or legal opinion. The ZIP contains application source and documentation only. Dependencies and models are installed separately. Confirm exact versions and their applicable terms at release time.

| Component | Purpose | Upstream |
| --- | --- | --- |
| Python / Tkinter | Desktop runtime and GUI | https://www.python.org/ |
| Pillow | Images, ICC conversion, captions | https://github.com/python-pillow/Pillow |
| imageio-ffmpeg | FFmpeg binary discovery | https://github.com/imageio/imageio-ffmpeg |
| FFmpeg | Audio/video filters and MP4 encoding | https://ffmpeg.org/ |
| faster-whisper | Optional speech recognition | https://github.com/SYSTRAN/faster-whisper |
| CTranslate2 / PyAV | Speech recognition dependencies | https://github.com/OpenNMT/CTranslate2 / https://github.com/PyAV-Org/PyAV |
| Whisper small | Optional ASR model | https://github.com/openai/whisper |
| Ollama | Optional local model runner | https://ollama.com/ |
| Qwen3 4B / 8B | Optional semantic editing model | https://ollama.com/library/qwen3 |
| DeepFilterNet | Optional noise removal | https://github.com/Rikorose/DeepFilterNet |

Do not include downloaded executable files, model weights, system fonts, or user media in Git. Any later standalone installer or binary release needs separate review of bundled dependencies, FFmpeg build configuration/codec terms, upstream notices and font/model redistribution permissions. Dependency constraints in this draft are not a complete reproducible lockfile.
