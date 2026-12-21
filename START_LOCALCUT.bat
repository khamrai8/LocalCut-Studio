@echo off
setlocal
cd /d "%~dp0"
rem Do not install or download executables automatically.
rem Official x64 VC runtime must be installed at a suitable version.
if not exist "LocalCut-Studio.exe" goto missing
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command "$r=Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64' -ErrorAction SilentlyContinue; try { if($r.Installed -eq 1 -and [version]($r.Version.TrimStart('v')) -ge [version]'14.51.36247.0' -and (Test-Path (Join-Path $env:SystemRoot 'System32\vcruntime140.dll')) -and (Test-Path (Join-Path $env:SystemRoot 'System32\vcruntime140_1.dll'))) { exit 0 } } catch {}; exit 1"
if errorlevel 1 goto runtime
start "" "%~dp0LocalCut-Studio.exe"
exit /b 0
:runtime
echo Microsoft Visual C++ Redistributable x64 is missing, outdated, or not registered.
echo Install the latest supported x64 package from Microsoft, then run this file again.
echo The installer is NOT included or executed by LocalCut Studio.
echo https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist
choice /C YN /M "Open the official Microsoft download page"
if errorlevel 2 exit /b 1
start "" "https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist"
exit /b 1
:missing
echo Extract the entire ZIP before launching. LocalCut-Studio.exe is missing.
pause
exit /b 1
