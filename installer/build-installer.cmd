@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" 10.0.26100.0 -vcvars_ver=14.51 >nul || exit /b 1

cd /d "%~dp0..\local\installer" || exit /b 1
rc /nologo /fo launcher.res launcher.rc || exit /b 1
cl /nologo /O2 /EHsc /MD /DUNICODE /D_UNICODE launcher.cpp launcher.res user32.lib /Fe:BokuNoNatsuyasumi2.exe /link /SUBSYSTEM:WINDOWS || exit /b 1

where iscc >nul 2>&1
if errorlevel 1 (
    echo [error] Inno Setup (iscc) not found in PATH. Install with: scoop install extras/inno-setup
    exit /b 1
)
iscc "%~dp0BokuNoNatsuyasumi2.iss" || exit /b 1
echo === INSTALLER READY: local\installer\output\BokuNoNatsuyasumi2-Setup.exe ===
exit /b 0
