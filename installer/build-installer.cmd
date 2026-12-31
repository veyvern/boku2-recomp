@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" 10.0.26100.0 -vcvars_ver=14.51 >nul || exit /b 1

if not exist "%~dp0..\local\installer" mkdir "%~dp0..\local\installer"
cd /d "%~dp0" || exit /b 1
rc /nologo /fo "%~dp0..\local\installer\launcher.res" launcher.rc || exit /b 1
cl /nologo /O2 /EHsc /MD /DUNICODE /D_UNICODE launcher.cpp "%~dp0..\local\installer\launcher.res" user32.lib gdi32.lib gdiplus.lib dwmapi.lib comdlg32.lib shell32.lib /Fe:"%~dp0..\local\installer\BokuNoNatsuyasumi2.exe" /Fo:"%~dp0..\local\installer\launcher.obj" /link /SUBSYSTEM:WINDOWS || exit /b 1

where iscc >nul 2>&1
if errorlevel 1 (
    echo [error] Inno Setup iscc not found in PATH. Install with: scoop install extras/inno-setup
    exit /b 1
)
if /I "%~1"=="public" (
    iscc "%~dp0BokuNoNatsuyasumi2-Public.iss" || exit /b 1
    echo === PUBLIC INSTALLER READY: local\installer\output\BokuNoNatsuyasumi2-Setup-v1.0.0.exe ===
) else (
    iscc "%~dp0BokuNoNatsuyasumi2.iss" || exit /b 1
    echo === LOCAL INSTALLER READY: local\installer\output\BokuNoNatsuyasumi2-Setup.exe ===
)
exit /b 0
