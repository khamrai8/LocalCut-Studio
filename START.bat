@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH="
set "PYTHONHOME="
set "PYTHONNOUSERSITE=1"
if not exist ".venv-044\Scripts\python.exe" goto fail
".venv-044\Scripts\python.exe" -I release_guard.py --source-audit ".venv-044\dependency-audit.json"
if errorlevel 1 goto fail
".venv-044\Scripts\python.exe" launcher.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Run SETUP.bat first or review the error above.
pause
exit /b 1
