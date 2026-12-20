@echo off
setlocal
cd /d "%~dp0"
py -3.12 --version >nul 2>&1
if errorlevel 1 goto no_python
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo LocalCut Studio setup complete. Run START.bat.
pause
exit /b 0
:no_python
echo Install Python 3.12 for Windows from https://www.python.org/downloads/windows/
:fail
echo Setup failed. See the error above.
pause
exit /b 1
