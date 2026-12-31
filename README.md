<div align="center">

# boku2-windows-port

**An unofficial, asset-free static recompilation patchset and Windows x64 runtime layer for `SCPS-15026` (*Boku no Natsuyasumi 2*, NTSC-J), built on [PS2Recomp](https://github.com/ran-j/PS2Recomp).**

[![Platform: Windows x64](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078D6.svg)](#system-requirements)
[![Stack: C++ | OpenGL 3.3](https://img.shields.io/badge/Stack-C%2B%2B%20%7C%20OpenGL%203.3-171513.svg)](#architecture)
[![Base: PS2Recomp](https://img.shields.io/badge/Base-PS2Recomp%20a25c97a-107C10.svg)](#building-from-source)
[![Target: SCPS-15026](https://img.shields.io/badge/Target-SCPS--15026%20(NTSC--J)-555555.svg)](#verification--technical-details)

[Overview](#overview) ·
[Features](#features) ·
[Requirements](#system-requirements) ·
[Building](#building-from-source) ·
[Quick Start](#quick-start) ·
[Controls](#controls) ·
[Architecture](#architecture) ·
[Documentation](#documentation) ·
[Legal Notice](#disclaimer--legal-notice)

</div>

---

> **Asset-Free Notice:** This repository and any associated releases contain **zero** copyrighted game assets, disc images, executables (`SCPS_150.26`), PlayStation 2 BIOS/firmware dumps, or proprietary SDK files. You must provide your own legally acquired Japanese PlayStation 2 disc (`SCPS-15026`) to build or run this project. See [Disclaimer & Legal Notice](#disclaimer--legal-notice).

## Overview

**boku2-windows-port** is an independent static recompilation compatibility patchset, native Windows x64 runtime layer, and verification suite for the Japanese PlayStation 2 release **SCPS-15026** (*Boku no Natsuyasumi 2*). Rather than relying on dynamic emulation or a console BIOS dump, Emotion Engine (R5900) machine code from the user's local disc is statically translated to C++ via a pinned revision of **PS2Recomp**, linked against `ps2xRuntime` and `ps2xIOP`, and executed natively on Windows x64 with an async CPU Graphics Synthesizer backend and OpenGL 3.3 presentation.

> **Project Status:** Active development. Unified native builds sustain **59.94–60.00 guest fields/s** with zero audio drops across the Wooded, Ferry, and Pier verification scenes. Final release verification (full interactive playtest, ordinary Day-1 diary save, and cold reload) is in progress.

### Design Principles

- **Bit-Exact Parity First:** Preserve original Emotion Engine, VU1, GS, and SPU2 behavior without gameplay shortcuts or visual compromises. Every runtime optimization is validated against aligned PS2 reference frames and PCM output.
- **Native 59.94 f/s Performance:** Target full NTSC field rate (`16.683 ms/field`) on modest x64 CPUs and integrated GPUs at original PS2 resolution, with zero dropped audio frames.
- **BIOS-Free & Asset-Free:** Supply verified early-boot HLE services and load the disc's own IOP modules directly from the user's local disc image — no console BIOS dump required.
- **Clean-Room Patchset:** Keep all title-specific compatibility, rendering, input, and performance changes as auditable patches against a pinned upstream `PS2Recomp` commit.

---

## Features

- **Native Windows x64 Execution** — Statically recompiled Emotion Engine C++ linked with `ps2xRuntime` and `ps2xIOP`, loading the disc's original IOP modules (`ioprp242.img`, `rxsnddrv.irx`, `libsd.irx`, `padman.irx`, `sio2man.irx`, `mcman.irx`, `mcserv.irx`).
- **Full-Speed 60 f/s Runtime Pipeline** — Async CPU GS rasterizer with 32-row banded parallelism, sprite-seam and UV bleed fixes, VU1 Direct-SSE2 & whole-operation paths, batched PATH1/VIF1/GIF/IPU transfers, and monotonic field pacing.
- **GPU Fullscreen Upscaler (<kbd>F4</kbd>)** — GLSL 330 post-processing pipeline cycling between **12-tap FSR1 EASU+RCAS** (default, with anti-ringing clamp), **Crisp**, **Smooth**, and **Subtle CRT**.
- **Native PC Controls & Gamepad Support** — Pressure-sensitive walk (<kbd>W</kbd>, 35% `Cross`) and sprint (<kbd>Shift</kbd> + <kbd>W</kbd>, 100% `Cross`), smooth <kbd>W</kbd> + mouse steering with optional cursor lock (<kbd>F3</kbd>), full keyboard/mouse bindings, and DualShock-style gamepad support.
- **Quality-of-Life Runtime Tools** — Ultra-compact bottom Controls HUD (<kbd>F5</kbd> toggle, <kbd>Shift</kbd>+<kbd>F5</kbd> full panel), borderless fullscreen (<kbd>F11</kbd> / <kbd>Alt</kbd>+<kbd>Enter</kbd>), audio mute/volume (<kbd>F6</kbd>, <kbd>[</kbd>/<kbd>]</kbd>), mini performance badge (<kbd>F7</kbd>), fast-forward turbo (<kbd>F8</kbd>), clean HUD-free PNG screenshots (<kbd>F12</kbd>), and automatic `mc0.ps2.bak` memory-card backups.

---

## System Requirements

| Component | Requirement | Notes |
| --- | --- | --- |
| **OS** | Windows 10 / 11 x64 | Verified on Windows 11 x64; other platforms untested |
| **GPU** | OpenGL 3.3+ capable GPU (integrated or discrete) | Used for presentation and GLSL 330 upscaling |
| **Game Disc** | Original Japanese PS2 disc (`SCPS-15026`, v1.03 NTSC) | User-supplied local `.iso` dump and extracted `SCPS_150.26` ELF |
| **Build Toolchain** | Visual Studio (MSVC x64), CMake, Git | Required to apply patches and compile `ps2EntryRunner.exe` |
| **Optional Packaging** | Inno Setup (`iscc`) | Only needed if building a local personal installer via `installer/` |

---

## Building from Source

1. **Clone this repository** and obtain the pinned upstream [PS2Recomp](https://github.com/ran-j/PS2Recomp) revision:
   ```cmd
   git clone https://github.com/ran-j/PS2Recomp.git
   cd PS2Recomp
   git checkout a25c97a4284aab547cbf6f50758238c8cf4ac827
   ```
2. **Apply patches in order:** Apply the baseline runtime/IOP compatibility patches followed by the opt-in performance and playability patches sequentially as documented in [notes/native-startup.md](notes/native-startup.md#opt-in-runtime-performance-patches).
3. **Generate EE C++ from your local ELF:** Extract `SCPS_150.26` from your own `SCPS-15026` disc image, verify its SHA-256 against the [disc identity section](#verification--technical-details), and run PS2Recomp using [ee-entry-seeds.csv](ee-entry-seeds.csv).
4. **Build Release x64:** Compile `ps2xRuntime`, `ps2xIOP`, and `ps2EntryRunner` in Release x64 with Visual Studio / CMake.

For detailed patch ordering, build commands, and regression checks, see [notes/native-startup.md](notes/native-startup.md) and [notes/development-tools.md](notes/development-tools.md).

---

## Quick Start

### Option A: Launch with `play.cmd` (Recommended)

1. Place your built `ps2EntryRunner.exe`, your extracted `SCPS_150.26` ELF, and a writable `mc0.ps2` memory-card image beside [play.cmd](play.cmd).
2. Double-click **`play.cmd`** (when your disc image is at `..\my ps2 game.iso`) or **drag and drop** your `SCPS-15026` `.iso` onto `play.cmd`.

`play.cmd` automatically configures all verified 60 f/s runtime flags and launches the runner cleanly.

### Option B: Manual CLI Launch

<details>
<summary>Show manual environment variables and command line</summary>

```cmd
set PS2X_GS_ASYNC=1
set PS2X_LOOP_CARRY=off
set PS2X_DEFER_NO_DUE_CLOCK=0
set PS2X_FAST_EE_DEADLINE=0
set PS2X_B18_WHOLE=1
set PS2X_1068_WHOLE=1
set PS2X_F40_WHOLE=1
set PS2X_1188_WHOLE=1
set PS2X_VU1_FAST_MATH=1
set PS2X_FAST_PATH1=1
set PS2X_MONOTONIC_PACING=1
set PS2X_FAST_IPU_CHCR=1
set PS2X_FAST_EVENT_POLL=1
set PS2X_FAST_DEADLINE_POLL=1
set PS2X_FAST_DISPATCH=1
set PS2X_FAST_TIMER_STEP=1
set PS2X_FAST_GS_RASTER=1
set PS2X_FAST_GIF_DECODE=1
set PS2X_FAST_VIF1_UNPACK=1
set PS2X_FAST_CHECKPOINT=1
set PS2X_FAST_DMA_POOL=1
set PS2X_FAST_GS_NOTIFY=1
set PS2X_PACE_BOOT_SPU=1
ps2EntryRunner.exe SCPS_150.26 "<path-to-your-SCPS-15026.iso>"
```

</details>

### Option C: Local Personal Installer (Optional)

An asset-free Inno Setup script ([installer/BokuNoNatsuyasumi2.iss](installer/BokuNoNatsuyasumi2.iss)) and build helper ([installer/build-installer.cmd](installer/build-installer.cmd)) are included so you can package your own local build into a Start Menu / Desktop Windows installation using Inno Setup (`iscc`).

> **Personal Use Only:** Generated installers bundle your local disc image and ELF into `local\installer\output\`. Never commit, upload, or redistribute generated installer files.

---

## Controls

The game uses tank-style movement with pressure-sensitive walk/run on `Cross`:

- Hold <kbd>W</kbd> to **walk** smoothly (35% `Cross` pressure — ideal for approaching insects).
- Hold <kbd>Left Shift</kbd> + <kbd>W</kbd> to **sprint** (100% `Cross` pressure).
- Move the **mouse left/right while holding <kbd>W</kbd>** to steer smoothly (<kbd>F3</kbd> toggles cursor lock; <kbd>Esc</kbd> or <kbd>Alt</kbd>+<kbd>Tab</kbd> unlocks automatically).
- Use <kbd>A</kbd> / <kbd>D</kbd> to turn in place, <kbd>S</kbd> to turn around/back up, and <kbd>F2</kbd> to toggle `WASD` auto-`Cross`.
- In Title, In-Game, Inventory, and Diary Save/Load menus, use **Arrow keys** to navigate, <kbd>E</kbd> (or **Left Click**) to confirm/save, and <kbd>Space</kbd> (or **Right Click**) to go back/cancel.

| PS2 Control / Action | Keyboard & Mouse | Classic / Alternate |
| --- | --- | --- |
| Walk / Sprint / Steer | <kbd>W</kbd> (Walk), <kbd>Left Shift</kbd>+<kbd>W</kbd> (Sprint), <kbd>W</kbd>+Mouse (Steer), <kbd>A</kbd>/<kbd>D</kbd> (Turn), <kbd>S</kbd> (Back) | <kbd>Space</kbd>/<kbd>Shift</kbd> + Arrows |
| Menu Navigation / D-Pad | <kbd>Up</kbd> <kbd>Down</kbd> <kbd>Left</kbd> <kbd>Right</kbd> | Gamepad D-Pad |
| Cross (`X`) — Walk / Run / Cancel | <kbd>Space</kbd>, <kbd>Left Shift</kbd>, Right Click | <kbd>X</kbd> |
| Circle (`O`) — Interact / Confirm / Save | <kbd>E</kbd>, Left Click | <kbd>C</kbd> |
| Square (`[]`) — Bug Net / Swim / Action | <kbd>F</kbd>, Middle Click | <kbd>Z</kbd>, <kbd>Numpad 0</kbd> |
| Triangle (`/\`) — In-Game Menu / Inventory | <kbd>Tab</kbd>, <kbd>T</kbd>, `Mouse4` | <kbd>V</kbd>, <kbd>Numpad 1</kbd> |
| Start — Title Start / Pause | <kbd>Enter</kbd>, <kbd>P</kbd>, <kbd>Esc</kbd> | <kbd>Enter</kbd> |
| Select — Map / View | <kbd>M</kbd>, <kbd>Backspace</kbd>, `Mouse5` | — |
| L1 / R1 | <kbd>Q</kbd> (Wheel Up) / <kbd>R</kbd> (Wheel Down) | — |
| L2 / R2 | <kbd>1</kbd> (<kbd>Left Ctrl</kbd>) / <kbd>3</kbd> (<kbd>Right Shift</kbd>) | — |
| L3 / R3 | <kbd>G</kbd> (<kbd>Left Alt</kbd>) / <kbd>H</kbd> (<kbd>Right Ctrl</kbd>) | — |
| Right Stick (Camera) | Mouse movement, <kbd>I</kbd> <kbd>J</kbd> <kbd>K</kbd> <kbd>L</kbd> | Gamepad Right Stick |

### Runtime Hotkeys

| Shortcut | Action |
| --- | --- |
| <kbd>F2</kbd> | Toggle `WASD` auto-`Cross` walk/sprint (starts ON) |
| <kbd>F3</kbd> | Toggle mouse cursor lock (auto-unlocks on <kbd>Esc</kbd> / <kbd>Alt</kbd>+<kbd>Tab</kbd>) |
| <kbd>F4</kbd> | Cycle GPU upscaler (`FSR1 EASU+RCAS` -> `Crisp` -> `Smooth` -> `Subtle CRT`) |
| <kbd>F5</kbd> / <kbd>Shift</kbd>+<kbd>F5</kbd> | Hide/show compact bottom Controls HUD / toggle full side panel |
| <kbd>F6</kbd> / <kbd>[</kbd> / <kbd>]</kbd> | Mute audio / adjust volume -/+10% |
| <kbd>F7</kbd> | Toggle mini performance badge (`f/s` and audio drops) |
| <kbd>F8</kbd> | Cycle Fast-Forward / Turbo (`1x` -> `2x` -> `4x` -> `Max`, auto-mutes audio) |
| <kbd>F11</kbd> / <kbd>Alt</kbd>+<kbd>Enter</kbd> | Toggle borderless fullscreen |
| <kbd>F12</kbd> | Save clean HUD-free framebuffer screenshot (`screenshots/capture_*.png`) |
| <kbd>Alt</kbd>+<kbd>F4</kbd> | Exit window |

---

## Architecture

```mermaid
flowchart LR
    D["User-Supplied Disc<br/>SCPS-15026 (.iso + ELF)"] --> R["PS2Recomp<br/>R5900 EE -> Native C++"]
    D --> I["ps2xIOP<br/>Original Disc IRX Modules"]
    R --> E["ps2xRuntime<br/>EE · VU1 SSE2 · VIF1/GIF · IPU"]
    I --> E
    E --> G["Async CPU GS<br/>32-Row Banded Rasterizer"]
    E --> A["SPU2 Audio<br/>Paced PCM Output"]
    G --> P["raylib / OpenGL 3.3<br/>FSR1 EASU+RCAS · Controls HUD · Input"]
```

1. **Static Translation:** PS2Recomp translates the Emotion Engine (R5900) `.text` section from the user's `SCPS_150.26` ELF into native C++.
2. **BIOS-Free HLE & IOP Loading:** The Windows runner provides verified early-boot BIOS services while `ps2xIOP` loads and executes the disc's original IOP modules directly.
3. **Async GS & Presentation:** Display lists are rasterized by the multi-threaded CPU GS backend and presented through raylib/OpenGL 3.3 with optional FSR1 EASU+RCAS upscaling. PCSX2 is used strictly offline during development as a visual/audio parity reference.

---

## Verification & Technical Details

In clean unified Release x64 runs (`ps2EntryRunner-unified-v6.exe`), the port sustained **59.9987 f/s** on Wooded (bit-exact, 0 drops), **60.01 f/s** on Ferry (0 drops), and **60.00 f/s** on Pier (0 drops) across 19,203 fields with `cardUnchanged=true`. Historical optimization progressions and falsified experiments are archived in [notes/performance-research.md](notes/performance-research.md).

<details>
<summary>Disc identity, function map, hardware dependencies, and static reproduction checks</summary>

### Target Disc Identity (`SCPS-15026`)

Use the SHA-256 hashes below to confirm your legally owned disc dump matches the exact revision this patchset targets:

- **`SYSTEM.CNF`**: `cdrom0:\SCPS_150.26;1`, version `1.03`, video mode `NTSC` ([PS2 serial listing](https://playstationdev.wiki/ps3/PS2_Emulation/PS2_Games_Masterlist)).
- **Disc image size**: `3,576,135,680` bytes · **SHA-256**: `12a906c0eb77af89bf64729a6d1241a1f9481973d1d85744a0d54e364de095c2`.
  - `7z t -tiso` reads all 926 ISO 9660 files cleanly and warns about `373,587,968` trailing bytes after the declared volume (`offset 3202547712`). All reachable file extents fit within the primary volume; preserve the full image as reference.
- **Boot ELF (`scps_150.26`)**: `1,751,788` bytes, ELF32 little-endian MIPS, entry `0x00100008`, flags `0x20924001`, no `.symtab`.
  - **SHA-256**: `ecdac5741e092099e08834ea16b785cdfd70bc750855caa6c4dd28fc689cb6b1`.
  - `.text`: file offset `0x1000`, virtual address `0x00100000`, length `0x15225c` (`1,385,052` bytes).
  - `.vutext`: `0x4850` bytes at file offset `0x153260`, plus ten `.DVP.overlay.*` sections.

### Function-Map Checkpoint

- Ghidra with `ghidra-emotionengine-reloaded` recovered 5,338 function rows and exported 23,354 additional executable-label seeds (28,692 unique aligned starts in [ee-entry-seeds.csv](ee-entry-seeds.csv)).
- Under EE `.text` bounds, the pinned PS2Recomp CSV loader ingests 28,621 unique starts (skipping 71 outside `.text`) and preserves entry `0x00100008–0x001000B4`.
- The RET DMA packet at `0x00252260` (QWC 986) contains eight `MPG` uploads totaling 1,965 VU instructions starting in the upper tag half, resolving statically to VIF1 with tag transfer enabled.

### Hardware Dependencies & Windows Runtime Mapping

| Area | Static Evidence in `SCPS_150.26` | Windows Runtime Handling |
| --- | --- | --- |
| **Emotion Engine, Timers & Interrupts** | R5900 boot ELF; EE timer 0 mode (`0x10000010` at `0x00124FE0`), INTC, scratchpad DMA | Static C++ translation preserving guest addresses, scratchpad, DMA completion, timer events, and monotonic field pacing |
| **GS, VIF1, VU1 & DMA** | `.vutext`, DVP overlays, VIF1 (`0x10003C10`), GIF CHCR (`0x1000A000`), GS CSR (`0x12001000`) | Pinned runtime VIF1/GIF/GS paths with VU1 Direct-SSE2/whole-op acceleration, batched PATH1, and async 32-row banded CPU GS |
| **Movies & IPU** | `movie/*.pss`, `sceMpegGetPicture`, IPU control (`0x10002010` at `0x0023EA34`) | Native IPU FIFO/CHCR pipeline with bulk transfer optimizations preserving audio sync |
| **IOP, Audio & Controller** | Disc ships `ioprp242.img`, `rxsnddrv.irx`, `libsd.irx`, `padman.irx`, `sio2man.irx`, `bgm/*.xwb` | Built-in `ps2xIOP` module loader + SIF/RPC bridge, paced SPU2 audio, and pressure-sensitive SIO2 keyboard/mouse/gamepad mapping |
| **Storage & Memory Cards** | `mcman.irx`, `mcserv.irx`, `cdrom0:`, `/boku2.img`, `map/*.bin` | Local ISO disc reader and isolated `mc0.ps2` memory-card backing with automatic `mc0.ps2.bak` backups |

Register names cross-checked against [PS2Tek](https://israpps.github.io/ps2tek/).

### Reproduce Static Extraction Checks

1. Verify `SYSTEM.CNF` and extract the boot ELF from your own disc image using explicit `-tiso`:
   ```cmd
   7z e -tiso -so "<path to ISO>" SYSTEM.CNF
   7z e -tiso "<path to ISO>" "-o<local scratch directory>" scps_150.26
   ```
2. Verify the extracted `scps_150.26` SHA-256 matches `ecdac5741e092099e08834ea16b785cdfd70bc750855caa6c4dd28fc689cb6b1` before reusing addresses or [ee-entry-seeds.csv](ee-entry-seeds.csv).
3. To regenerate function maps independently, use standalone Ghidra with `ghidra-emotionengine-reloaded` and PS2Recomp's [ExportPS2Functions.java](https://github.com/ran-j/PS2Recomp/blob/a25c97a4284aab547cbf6f50758238c8cf4ac827/ps2xRecomp/tools/ghidra/ExportPS2Functions.java).

</details>

---

## Documentation

| Document | Description |
| --- | --- |
| **[notes/native-startup.md](notes/native-startup.md)** | Boot bring-up milestones, patch order, and the full opt-in runtime performance patchset |
| **[notes/performance-research.md](notes/performance-research.md)** | Verified benchmark progression, VU1/CPU profiling, and playtest priorities |
| **[notes/gpu-acceleration.md](notes/gpu-acceleration.md)** | Visual parity criteria, GS rendering isolation, and audio accounting |
| **[notes/development-tools.md](notes/development-tools.md)** | Offline regression checks, test selection, build reuse, and verification rules |
| **[notes/ps2recomp-support.md](notes/ps2recomp-support.md)** | Upstream PS2Recomp coverage and runtime compatibility notes |
| **[notes/function-map.md](notes/function-map.md)** | Static function recovery and entry-seed verification |
| **[notes/windows-gs-smoke.md](notes/windows-gs-smoke.md)** | Standalone Windows CPU GS backend and Win32 smoke verification |
| **[notes/related-ports.md](notes/related-ports.md)** | Related static recompilation projects and PS2 protocol references |
| **[AGENTS.md](AGENTS.md)** | Repository workflow, verification standards, and handover rules |

---

## Credits & Acknowledgments

- **PS2Recomp** — [ran-j](https://github.com/ran-j/PS2Recomp) and contributors, for the static recompiler and runtime (`a25c97a4284aab547cbf6f50758238c8cf4ac827`).
- **raylib** — Ramon Santamaria and contributors, for windowing and OpenGL presentation ([raysan5/raylib](https://github.com/raysan5/raylib)).
- **PCSX2 & ps2dev** — Reference verification and PS2SDK protocol documentation ([PCSX2](https://github.com/PCSX2/pcsx2) · [PS2SDK](https://github.com/ps2dev/ps2sdk)).
- **Ghidra & chaoticgd** — Reverse-engineering tools and the R5900 Emotion Engine extension ([Ghidra](https://github.com/NationalSecurityAgency/ghidra) · [ghidra-emotionengine-reloaded](https://github.com/chaoticgd/ghidra-emotionengine-reloaded)).
- **HilltopWorks** — Consulted as an archive format reference for `BOKU2.IDX` and `BOKU2.IMG` ([HilltopWorks/BokuNoNatsuyasumi2](https://github.com/HilltopWorks/BokuNoNatsuyasumi2/blob/b1b48080170dceed7399ec290808e0a866da4992/UNPACK.py#L270-L350)).
- **Original Creators** — *Boku no Natsuyasumi 2* was originally developed by Millennium Kitchen and published by Sony Computer Entertainment.

For third-party dependencies, see each upstream project's license and notice files.

---

## Disclaimer & Legal Notice

- **Research, Preservation & Interoperability Purpose:** This project is an independent, non-commercial static recompilation and runtime interoperability study maintained by [veyvern](https://github.com/veyvern). It is not intended to enable copyright infringement or unauthorized distribution.
- **No Proprietary Content (Asset-Free):** This repository contains only original compatibility patches, build scripts, test harnesses, and technical documentation. It does **not** include, link to, or distribute copyrighted game assets, disc images (`.iso`), retail executables (`SCPS_150.26`), PlayStation 2 BIOS/firmware dumps, proprietary SDK headers, save files, or captured audiovisual media.
- **No Circumvention:** This project does **not** implement decryption, key extraction, or bypasses of DRM or technological protection measures (TPMs). It operates strictly on unencrypted, user-supplied files from a lawfully owned retail disc (`SCPS-15026`).
- **No Piracy or Redistribution Support:** This repository does not provide links, instructions, or support for acquiring copyrighted game dumps, BIOS files, or pre-packaged builds. Any locally compiled executable or personal installer produced from your own disc is strictly for private personal use and must not be redistributed.
- **Trademarks & Non-Affiliation:** PlayStation, PlayStation 2, Emotion Engine, DualShock, and *Boku no Natsuyasumi 2* are trademarks or registered trademarks of Sony Interactive Entertainment Inc. and/or Millennium Kitchen Co., Ltd. Microsoft and Windows are trademarks of Microsoft Corporation. OpenGL is a trademark of Hewlett Packard Enterprise. This project is completely independent and is not affiliated with, sponsored by, or endorsed by any hardware manufacturer, developer, or publisher.
