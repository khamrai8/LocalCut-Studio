# v0.4.4-alpha — public source distribution

## Public scope

The source release contains the LocalCut Studio application, build/setup
scripts, tests, documentation, original branding and synthetic-demo screenshots.
Application source is MIT-licensed. It contains no third-party executable
runtime: no CPython, Pillow, Microsoft CRT, FFmpeg, AI packages, model weights
or prebuilt executable. Users install dependencies themselves from upstream
providers under their respective terms.

The owner reported successful Windows launch, acceptance dialog and normal
operation with v0.4.4. This is alpha software; a clean Windows source install
and binary test have not been independently recorded.

## Why the Windows binary is not published

The local candidate excludes separate app-local Microsoft CRT DLLs. Even so,
CPython's Windows-specific license states that Microsoft Distributable Code
is linked into Windows binaries. Further distribution requires compliance
with applicable Microsoft terms, including downstream protections.

The first-run acknowledgment records agreement to draft terms and the
Python license. It is not evidence by itself that the publisher holds all
necessary redistribution rights or that the terms satisfy every applicable
requirement.

The source-only path does not distribute that linked Microsoft code and thus
avoids the specific binary redistribution issue for this release. It does not
relicense upstream components or give a legal guarantee for future binaries.
Do not distribute the locally built candidate or its REVIEW packet. Before
a binary release, establish the applicable Microsoft grant/conditions, confirm
linked native component obligations with exact versions and evidence, review
security and run a clean-machine installation and export test. See
[WINDOWS_RUNTIME_TERMS.md](WINDOWS_RUNTIME_TERMS.md) and
[DISTRIBUTION_REVIEW.md](DISTRIBUTION_REVIEW.md).

Official upstream references:
- https://github.com/python/cpython/blob/v3.14.11/PC/crtlicense.txt
- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files/
- https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution
- https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

## Windows source install

1. Install official Python 3.14 x64 (3.14.11 or newer, OpenSSL 3.5 LTS
   at least 3.5.10), including Tkinter and Python launcher.
2. Extract the complete source archive into a new folder.
3. Double-click FIRST_RUN.bat (network required for setup/audit).
4. Follow the separate FFmpeg setup instructions. Optional AI dependencies,
   Ollama and models are installed on the user's machine.
5. Use START.bat for subsequent launches; rerun SETUP.bat to update/re-audit.
   Optional BUILD_WINDOWS.bat is for a local build/review only, with the
   exact Python 3.14.11 and OpenSSL 3.5.10 build profile.

## Maintainer publication checklist

- Upload the source files at the repository root, including hidden .gitignore
  and .github/workflows/windows-build.yml. Do not create a nested project.
  Inspect changed files before committing.
- Verify existing tracked files and history do not include binary candidates,
  credentials, personal media or project files. .gitignore does not remove
  files already committed and does not protect manual web uploads.
- Tag the reviewed source commit as v0.4.4-alpha and create a pre-release.
- Attach only the curated source archive and its .sha256 checksum.
- No candidate/REVIEW ZIP, dist, build, virtual environment, or external
  executable may be attached. This is a source release, not an EXE installer.
- Preserve older releases and credit notices.
