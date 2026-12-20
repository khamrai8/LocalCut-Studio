@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
where ollama >nul 2>&1
if errorlevel 1 goto ollama_missing
".venv\Scripts\python.exe" -m pip install -r requirements-ai.txt
if errorlevel 1 goto fail
ollama pull qwen3:4b
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -c "from faster_whisper import WhisperModel; WhisperModel('small',device='cpu',compute_type='int8')"
if errorlevel 1 goto fail
echo AI setup complete. Run START.bat and open the AI interview editor.
pause
exit /b 0
:setup
echo Run SETUP.bat first.
pause
exit /b 1
:ollama_missing
echo Install and start Ollama from https://ollama.com/download/windows
pause
exit /b 1
:fail
echo AI setup failed. See the error above.
pause
exit /b 1
