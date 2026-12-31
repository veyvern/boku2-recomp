# Boku no Natsuyasumi 2 — Native Windows Port

<p align="center">
  <strong>Native Windows x64 C++ port of <em>Boku no Natsuyasumi 2</em> (<code>SCPS_150.26</code>)</strong><br />
  Built with C++ and <a href="https://github.com/ran-j/PS2Recomp">PS2Recomp</a> · 60 f/s · No BIOS or Emulator Required
</p>

<p align="center">
  <img alt="Platform: Windows x64" src="https://img.shields.io/badge/Platform-Windows%20x64-171513.svg" />
  <img alt="Language: C++" src="https://img.shields.io/badge/Language-C%2B%2B-171513.svg" />
  <img alt="Release: v1.0.0" src="https://img.shields.io/badge/Release-v1.0.0-2e7d32.svg" />
</p>

---

## Features

- **Native Windows x64 performance:** sustained **59.94–60.0 f/s** with zero audio drops (`~179 MB` RAM, smart CPU thread scaling, minimized-window sleep, 1 ms Windows timer pacing).
- **100% EE `.text` translation coverage:** all functions mapped via [`ee-entry-seeds.csv`](ee-entry-seeds.csv).
- **GPU Fullscreen Upscaler (`F4`):** 12-tap GLSL 330 **FSR1 EASU + RCAS** upscaling (default), `Crisp (Point)`, `Smooth (Bilinear)`, and `Subtle CRT`.
- **Native PC Controls:** `WASD` tank walk/sprint with pressure control, `W` + Mouse smooth steering, `F3` cursor lock, full keyboard + mouse + gamepad support, and compact toggleable on-screen prompts (`F5`).
- **Save Safety:** native Picture Diary save/load (`mc0.ps2`) with automatic `mc0.ps2.bak` backup on startup.
- **QoL Hotkeys:** `F11` / `Alt+Enter` borderless fullscreen, `F8` Fast-Forward (`1× / 2× / 4× / Max`), `F6` / `[` / `]` audio mute & volume, `F7` perf badge, `F12` clean framebuffer `.png` screenshot.

## Requirements

- Your own legal dump of the PlayStation 2 disc **`SCPS_150.26`** (`my ps2 game.iso` + `SCPS_150.26` ELF).
- Windows 10 / 11 x64 with OpenGL 3.3+ graphics.
- No PlayStation 2 BIOS or emulator is required or included.

## Quick Launch

1. Place `SCPS_150.26` and your `.iso` (`..\my ps2 game.iso` or `data\game.iso`) beside the runner.
2. Double-click **`BokuNoNatsuyasumi2.exe`** (or **`play.cmd`**, or drag your `.iso` onto `play.cmd`).
3. A blank `mc0.ps2` memory card is created automatically if none exists.

## Controls (Keyboard, Mouse & Gamepad)

*Boku no Natsuyasumi 2* uses tank movement with pressure-sensitive walk/run: **`W`** walks smoothly (35% `Cross` pressure — ideal for sneaking up on bugs), **`Left Shift + W`** sprints (100% `Cross` pressure), **move the mouse left/right while holding `W`** to steer smoothly (press **`F3`** to toggle cursor lock; `Esc` or `Alt+Tab` auto-unlocks), **`A` / `D`** turns left/right in place, and **`S`** turns around/backs up. In menus and Picture Diary Save/Load, use **Arrow keys** to move the cursor, **`E`** (or **Left Click**) to confirm, and **`Space`** (or **Right Click**) to go back.

| Control | Keyboard & Mouse | Classic Fallback |
| --- | --- | --- |
| Walk / Sprint / Turn | `W` (Walk), `Shift + W` (Sprint), `W` + Mouse (Steer), `A`/`D` (Turn), `S` (Back) | `Space`/`Shift` + Arrows |
| Menu Navigation / D-Pad | Arrow keys (`Up`/`Down`/`Left`/`Right`) | — |
| Cross (`✕`) — Run / Cancel | `Space`, `Left Shift`, Right Click | `X` |
| Circle (`○`) — Interact / Confirm | `E`, Left Click | `C` |
| Square (`□`) — Bug Net / Action | `F`, Middle Click | `Z`, `Numpad 0` |
| Triangle (`△`) — In-Game Menu | `Tab`, `T`, `Mouse4` (Side) | `V`, `Numpad 1` |
| Start — Pause / Title Start | `Enter`, `P`, `Esc` | `Enter` |
| Select — Map / View | `M`, `Backspace`, `Mouse5` (Extra) | — |
| L1 / R1 | `Q` (Wheel Up) / `R` (Wheel Down) | — |
| L2 / R2 | `1` (`Left Ctrl`) / `3` (`Right Shift`) | — |
| L3 / R3 | `G` (`Left Alt`) / `H` (`Right Ctrl`) | — |
| Right Stick (Camera) | Mouse movement, `I` `J` `K` `L` | Gamepad Right Stick |
| Toggle `W` Auto-Walk | `F2` (ON by default) | — |
| Toggle Mouse Cursor Lock | `F3` (auto-unlocks on `Esc` / `Alt+Tab`) | — |
| Cycle GPU Upscaler | `F4` (`FSR1 EASU+RCAS` -> `Crisp` -> `Smooth` -> `CRT`) | — |
| Hide / Show Button Prompts | `F5` (compact bar by default; `Shift+F5` full side panel) | — |
| Audio Mute / Volume | `F6` (Mute), `[` / `]` (Volume -/+10%) | — |
| Toggle Mini Perf Badge | `F7` (`f/s` + audio drops) | — |
| Fast-Forward / Turbo | `F8` (`1×` -> `2×` -> `4×` -> `Max`) | — |
| Borderless Fullscreen | `F11`, `Alt+Enter` | — |
| Clean Screenshot | `F12` (`screenshots/capture_*.png`) | — |
| Exit Window | `Alt+F4` / Window `X` | Window Close |

## Building from Source

1. Check out pinned PS2Recomp revision `a25c97a4284aab547cbf6f50758238c8cf4ac827`.
2. Apply the baseline runtime/IOP patches and the 31 sequential patches listed in [`notes/native-startup.md`](notes/native-startup.md#opt-in-runtime-performance-patches).
3. Translate `SCPS_150.26` using [`ee-entry-seeds.csv`](ee-entry-seeds.csv) and build Release x64 with MSVC/CMake.
4. Optional local Windows Setup installer: run [`installer/build-installer.cmd`](installer/build-installer.cmd) with Inno Setup installed (bundles your local disc image into `local/installer/output/BokuNoNatsuyasumi2-Setup.exe`; disc data stays local).
