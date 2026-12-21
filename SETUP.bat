@echo off
setlocal
cd /d "%~dp0"
set "PIP_CONFIG_FILE=NUL"
set "PYTHONPATH="
set "PYTHONHOME="
set "PYTHONNOUSERSITE=1"
py -3.14 -I release_guard.py
if errorlevel 1 goto fail
if not exist ".venv-044\Scripts\python.exe" py -3.14 -I -m venv .venv-044
if errorlevel 1 goto fail
".venv-044\Scripts\python.exe" -I release_guard.py
if errorlevel 1 goto fail
if exist ".venv-044\dependency-audit.json" del /q ".venv-044\dependency-audit.json"
if exist ".venv-044\dependency-audit.json" goto fail
".venv-044\Scripts\python.exe" -I -m pip --isolated --disable-pip-version-check --no-input install --index-url https://pypi.org/simple --only-binary=:all: --upgrade pip -r requirements.txt
if errorlevel 1 goto fail
".venv-044\Scripts\python.exe" -I -m pip --isolated check
if errorlevel 1 goto fail
if not exist ".source-audit-044\Scripts\python.exe" py -3.14 -I -m venv .source-audit-044
if errorlevel 1 goto fail
".source-audit-044\Scripts\python.exe" -I -m pip --isolated --disable-pip-version-check --no-input install --index-url https://pypi.org/simple --only-binary=:all: --upgrade pip "pip-audit>=2.9,<3"
if errorlevel 1 goto fail
".source-audit-044\Scripts\python.exe" -I -m pip_audit --strict --path ".venv-044\Lib\site-packages" --format json --output ".venv-044\dependency-audit.json"
if errorlevel 1 goto fail
".venv-044\Scripts\python.exe" -I release_guard.py --source-audit ".venv-044\dependency-audit.json"
if errorlevel 1 goto fail
echo LocalCut Studio setup complete. Run START.bat.
if /I not "%~1"=="--no-pause" pause
exit /b 0
:fail
echo Install current Python 3.14 x64 from https://www.python.org/downloads/windows/ and review errors.
pause
exit /b 1
