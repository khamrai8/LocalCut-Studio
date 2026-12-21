# Windows portable build — 0.4.4-alpha candidate

## Maintainer: build once

1. Download the **64-bit Python 3.14.11** from
   https://www.python.org/downloads/windows/. Keep older Python installations
   if other applications need them. Include the Python launcher and Tkinter.
2. Extract this source ZIP into a fresh folder. Do not overwrite 0.4.3 builds. For a faster retry, you may copy only the previous .license-cache folder; pinned hashes are always rechecked.
3. Double-click **BUILD_WINDOWS.bat**. Internet is required to install wheels, check vulnerabilities and collect
   official source notice archives (the first download may take time). The script requires Windows x64, the exact Python 3.14.11 release profile and
   OpenSSL 3.5.10. A newer release needs an updated source profile. The build uses isolated venvs and official PyPI
   binary wheels; it stops if pip check, pip-audit, or packaging checks fail.
4. Open `dist\core\LocalCut-Studio\START_LOCALCUT.bat`. If prompted, install
   Microsoft's current x64 VC++ Redistributable from its official page.
   Then run the BAT again (or launch LocalCut-Studio.exe). Keep the whole
   folder together. Test without copying the EXE alone.
5. On first EXE launch review the third-party code terms; accepting is required to open the editor.
6. Review the candidates in the new timestamped subfolder:
   - `release-candidates\<run>\LocalCut-Studio-v0.4.4-alpha-Windows-x64-Standard-CANDIDATE.zip`
   - corresponding `.zip.sha256`, `-inventory.json` and `-REVIEW.zip`.
   - The build runs verify_release.py to cross-check both archives.
   If the build fails, do not use a previously generated ZIP as a new build.

The build keeps verified source archives in .license-cache for retry. If the
notice download fails, the local EXE may exist but no new candidate is produced.
Resolve the failure and rerun BUILD_WINDOWS.bat.

The prior Full and repackage batch names are retired: they display instructions
and exit rather than silently package old executables. Rebuild to regenerate
audit evidence. The source ZIP does not contain a Windows EXE.

## End user: basic features

Extract the whole app folder and double-click START_LOCALCUT.bat.
Install the current Microsoft VC++ x64 Redistributable if the launcher requests
it; see WINDOWS_RUNTIME_TERMS.md. No installer is shipped or run automatically.
Basic editing needs no separately installed Python, Ollama or AI model.
FFmpeg is installed separately. The first-run setup can run WinGet
(Gyan.FFmpeg) with user consent, or select a trusted existing FFmpeg executable.
FFmpeg must have libx264 and AAC encoders. Keep external FFmpeg up to date:
https://ffmpeg.org/download.html.

## End user: optional AI

1. Open Tools > Runtime / AI setup. Install Python 3.14 x64 (3.14.11+) if needed.
   The app discovers it with the Windows Python launcher; alternatively browse
   to the exact python.exe.
2. Click Install / update AI runtime, confirm the download, and wait for package
   installation, dependency audit and native/import checks. Successful install
   activates a user-local venv without restarting the main EXE.
3. Click Prepare Whisper small model to explicitly download or reuse the model.
4. Install Ollama from https://ollama.com/download/windows and disable cloud
   features (OLLAMA_NO_CLOUD=1 or the official local-only setting). Restart
   Ollama. Run `ollama pull qwen3:4b` in Command Prompt.
5. Open AI Shortening, add a short test interview, and run selected files.

AI uses a separate CPython process and CPU INT8, still using Whisper word
timestamps and local Qwen content-cut logic. Each uncached interview loads the
model in the external process. The existing 0.4.2 AI environment and compatible model cache are reused;
0.4.1 bundled AI environments are not reused.
Model caches can be reused by the upstream library when compatible. Inference
uses offline model settings; it does not install packages or models.

AI setup installs from upstream, not from our release ZIP. If the downloaded
native wheel carries recognizable unsupported OpenSSL DLLs, or audit results are
vulnerable/unknown, installation fails rather than weakening the gate. Obtain
a patched upstream release and update constraints after review. The package audit
does not cover all native libraries, zero-days or model risks.

The AI environment resides in %LOCALAPPDATA%\LocalCut-Studio\ai-runtime-v042.
A failed install leaves the prior active environment in place. Old successful
environments are retained; remove only inactive env-* folders after closing the
app and confirming the environment referenced in active.json is working.
No AI packages or models are copied into the app directory.

## Validation before publishing

- Extract the candidate ZIP to a different folder (preferably a clean Windows
  test machine with the official x64 runtime), use START_LOCALCUT.bat, open the synthetic demo and export a new MP4.
- Test non-AI interview noise/volume editing and legacy project opening.
- In a non-AI test profile, confirm the AI menu opens setup rather than failing.
- Install the optional runtime, prepare the model, test a synthetic or permitted
  short interview. Inspect original and edited media and JSON report.
- Run the smoke test with a trusted external FFmpeg:
  `LocalCut-Studio.exe --smoke-test --expected-edition standard`
  (exit code and %LOCALAPPDATA%\LocalCut-Studio\logs\startup.log).
- Share only the sanitized review ZIP and candidate with a reviewer. Complete
  the native license/security review, not merely the Python package audit.

See DISTRIBUTION_REVIEW.md. Candidate packaging is not code signing, legal
clearance, or a security certification.

## Source-only alternative

The source ZIP contains no third-party runtime binaries. Install Python 3.14 x64
(3.14.11+) directly and run FIRST_RUN.bat, then START.bat for subsequent runs.
This is the recommended publishing path while binary terms are under review.
