@echo off
setlocal
cd /d "%~dp0"

set "RUNNER="
if exist "ps2EntryRunner.exe" set "RUNNER=ps2EntryRunner.exe"
if not defined RUNNER if exist "ps2EntryRunner-unified-v7.exe" set "RUNNER=ps2EntryRunner-unified-v7.exe"
if not defined RUNNER if exist "local\testing-accel\standalone-smoke\ps2EntryRunner-unified-v7.exe" (
    cd /d "%~dp0local\testing-accel\standalone-smoke"
    set "RUNNER=ps2EntryRunner-unified-v7.exe"
)
if not defined RUNNER (
    echo [error] Runner executable not found beside play.cmd.
    pause
    exit /b 1
)

set "ISO=%~1"
if not defined ISO if exist "..\my ps2 game.iso" set "ISO=..\my ps2 game.iso"
if not defined ISO if exist "..\..\..\..\my ps2 game.iso" set "ISO=..\..\..\..\my ps2 game.iso"
if not defined ISO (
    echo [error] Disc image not found. Drag your SCPS_150.26 .iso onto play.cmd or pass its path as argument 1.
    pause
    exit /b 1
)

if not defined PS2X_WINDOW_TITLE set "PS2X_WINDOW_TITLE=Boku no Natsuyasumi 2"
if not defined PS2X_GS_ASYNC set "PS2X_GS_ASYNC=1"
if not defined PS2X_LOOP_CARRY set "PS2X_LOOP_CARRY=off"
if not defined PS2X_DEFER_NO_DUE_CLOCK set "PS2X_DEFER_NO_DUE_CLOCK=0"
if not defined PS2X_FAST_EE_DEADLINE set "PS2X_FAST_EE_DEADLINE=0"
if not defined PS2X_B18_WHOLE set "PS2X_B18_WHOLE=1"
if not defined PS2X_1068_WHOLE set "PS2X_1068_WHOLE=1"
if not defined PS2X_F40_WHOLE set "PS2X_F40_WHOLE=1"
if not defined PS2X_1188_WHOLE set "PS2X_1188_WHOLE=1"
if not defined PS2X_VU1_FAST_MATH set "PS2X_VU1_FAST_MATH=1"
if not defined PS2X_FAST_PATH1 set "PS2X_FAST_PATH1=1"
if not defined PS2X_MONOTONIC_PACING set "PS2X_MONOTONIC_PACING=1"
if not defined PS2X_FAST_IPU_CHCR set "PS2X_FAST_IPU_CHCR=1"
if not defined PS2X_FAST_EVENT_POLL set "PS2X_FAST_EVENT_POLL=1"
if not defined PS2X_FAST_DEADLINE_POLL set "PS2X_FAST_DEADLINE_POLL=1"
if not defined PS2X_FAST_DISPATCH set "PS2X_FAST_DISPATCH=1"
if not defined PS2X_FAST_TIMER_STEP set "PS2X_FAST_TIMER_STEP=1"
if not defined PS2X_FAST_GS_RASTER set "PS2X_FAST_GS_RASTER=1"
if not defined PS2X_FAST_GIF_DECODE set "PS2X_FAST_GIF_DECODE=1"
if not defined PS2X_FAST_VIF1_UNPACK set "PS2X_FAST_VIF1_UNPACK=1"
if not defined PS2X_FAST_CHECKPOINT set "PS2X_FAST_CHECKPOINT=1"
if not defined PS2X_FAST_DMA_POOL set "PS2X_FAST_DMA_POOL=1"
if not defined PS2X_FAST_GS_NOTIFY set "PS2X_FAST_GS_NOTIFY=1"
if not defined PS2X_PACE_BOOT_SPU set "PS2X_PACE_BOOT_SPU=1"

"%RUNNER%" SCPS_150.26 "%ISO%" >nul
exit /b %ERRORLEVEL%
