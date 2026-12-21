@echo off
setlocal
cd /d "%~dp0"
if /I not "%~1"=="" if /I not "%~1"=="core" goto usage
set "PIP_CONFIG_FILE=NUL"
set "PYTHONPATH="
set "PYTHONHOME="
set "PYTHONNOUSERSITE=1"
set "BUILDVENV=.build-venv-044"
set "AUDITVENV=.audit-venv-044"
set "PY=%BUILDVENV%\Scripts\python.exe"
set "AP=%AUDITVENV%\Scripts\python.exe"
set "APP=dist\core\LocalCut-Studio"
py -3.14 -I release_guard.py
if errorlevel 1 goto python_missing
py -3.14 -I -c "import sys; sys.exit(0 if sys.version_info[:3] == (3,14,11) else 1)"
if errorlevel 1 goto python_profile
if not exist "%PY%" py -3.14 -I -m venv "%BUILDVENV%"
if errorlevel 1 goto fail
"%PY%" -I release_guard.py
if errorlevel 1 goto python_missing
"%PY%" -I -c "import sys; sys.exit(0 if sys.version_info[:3] == (3,14,11) else 1)"
if errorlevel 1 goto python_profile
"%PY%" -I -m pip --isolated --disable-pip-version-check --no-input install --index-url https://pypi.org/simple --only-binary=:all: --upgrade pip -r requirements-build.txt
if errorlevel 1 goto fail
"%PY%" -I -m pip --isolated check
if errorlevel 1 goto fail
if not exist "%AP%" py -3.14 -I -m venv "%AUDITVENV%"
if errorlevel 1 goto fail
"%AP%" -I -m pip --isolated --disable-pip-version-check --no-input install --index-url https://pypi.org/simple --only-binary=:all: --upgrade pip "pip-audit>=2.9,<3"
if errorlevel 1 goto fail
if not exist "build\core" mkdir "build\core"
if errorlevel 1 goto fail
"%AP%" -I -m pip_audit --strict --path "%BUILDVENV%\Lib\site-packages" --format json --output "build\core\dependency-audit.json"
if errorlevel 1 goto audit_failed
"%PY%" -m PyInstaller --noconfirm --clean --onedir --windowed --name LocalCut-Studio --icon "%CD%\assets\localcut.ico" --add-data "%CD%\assets\localcut-icon.png:assets" --add-data "%CD%\assets\localcut.ico:assets" --add-data "%CD%\ai_worker.py:." --add-data "%CD%\release_guard.py:." --distpath "dist\core" --workpath "build\core" --specpath "build\core" --exclude-module imageio_ffmpeg --exclude-module faster_whisper --exclude-module av --exclude-module ctranslate2 --exclude-module onnxruntime --exclude-module numpy --exclude-module tokenizers --exclude-module huggingface_hub --exclude-module hf_xet "%CD%\launcher.py"
if errorlevel 1 goto fail
"%PY%" collect_notices.py "%APP%\ThirdPartyNotices"
if errorlevel 1 goto packaging_failed
copy /Y "build\core\dependency-audit.json" "%APP%\ThirdPartyNotices\dependency-audit.json" >nul
if errorlevel 1 goto packaging_failed
for %%F in (PORTABLE.md THIRD_PARTY.md DISTRIBUTION_REVIEW.md WINDOWS_RUNTIME_TERMS.md WINDOWS_BINARY_TERMS.txt THIRD_PARTY_CREDITS.md LICENSE) do (
  copy /Y "%%F" "%APP%\%%F" >nul
  if errorlevel 1 goto packaging_failed
)
echo.
echo Collecting version-matched native license sources. First run downloads source archives.
"%PY%" native_notices.py "%APP%\ThirdPartyNotices" ".license-cache"
if errorlevel 1 goto notice_failed
"%PY%" prepare_windows_distribution.py "%APP%" "START_LOCALCUT.bat"
if errorlevel 1 goto packaging_failed
"%PY%" package_release.py core "%APP%" "release-candidates"
if errorlevel 1 goto packaging_failed
echo.
echo Build completed. Standard EXE + optional separately installed AI runtime.
echo Review candidate and review packet: new run folder inside release-candidates
echo To start: dist\core\LocalCut-Studio\START_LOCALCUT.bat
echo Microsoft VC++ x64 Redistributable must be installed separately.
echo Do not publish binaries before exact native license review and Windows testing.
if not defined CI pause
exit /b 0
:usage
echo Only BUILD_WINDOWS.bat [core] is supported. AI is a user-local add-on.
exit /b 2
:python_missing
echo Install current Python 3.14 x64 ^(3.14.11 or newer with OpenSSL 3.5 LTS^).
echo https://www.python.org/downloads/windows/
goto fail
:python_profile
echo Release source profile requires exact Python 3.14.11 x64.
goto fail
:notice_failed
echo Native notice source collection failed; no new distribution candidate is produced.
echo Check your network access to python.org and GitHub, then retry BUILD_WINDOWS.bat.
goto fail
:audit_failed
echo Dependency security audit failed or could not complete. No new release is produced.
goto fail
:packaging_failed
echo EXE built but candidate packaging failed. Resolve the verification error before distributing.
:fail
echo Build failed. Review the output above.
if not defined CI pause
exit /b 1
