@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
".venv\Scripts\python.exe" -c "import PIL, tkinter, imageio_ffmpeg"
if errorlevel 1 goto setup
".venv\Scripts\python.exe" maker.py
if errorlevel 1 goto fail
exit /b 0
:setup
echo Run SETUP.bat first.
pause
exit /b 1
:fail
echo LocalCut Studio stopped with an error. See above.
pause
exit /b 1
