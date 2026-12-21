@echo off
setlocal
cd /d "%~dp0"
call SETUP.bat --no-pause
if errorlevel 1 exit /b 1
call START.bat
exit /b %errorlevel%
