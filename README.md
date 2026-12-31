# Boku no Natsuyasumi 2 Windows Port

<p align="center">
  <strong>Native Windows port of the original Japanese PlayStation 2 release</strong><br />
  Built with C++ and <a href="https://github.com/ran-j/PS2Recomp">PS2Recomp</a> · In development
</p>

<p align="center">
  <img alt="Platform: Windows x64" src="https://img.shields.io/badge/Platform-Windows%20x64-171513.svg" />
  <img alt="Language: C++" src="https://img.shields.io/badge/Language-C%2B%2B-171513.svg" />
  <img alt="Status: Development" src="https://img.shields.io/badge/Status-Development-171513.svg" />
</p>

---

## Overview

This project brings Boku no Natsuyasumi 2 to Windows using the original Japanese PlayStation 2 disc. A fresh native build loads the original disc modules and reaches the pier after the August 1 ferry opening. An earlier controller-enabled build cleared the bedroom dialogue and verified Boku's first controllable movement. Full-speed playback, sustained gameplay, and diary save/load remain open. [Startup and verification notes](notes/native-startup.md)

## What the port adds

- **Windows x64 runner** for the game’s statically recompiled Emotion Engine code.
- **Title-specific compatibility patches** for boot, disc I/O, graphics, and timing.
- **Replay and regression checks** for startup, rendering, and audio. [Native startup checks](notes/native-startup.md)

## About

This is an independent fan project maintained by [veyvern](https://github.com/veyvern). The repository contains port work and development notes. Game data, firmware, saves, and captures stay local.

## Requirements

- A local dump of the original Japanese PlayStation 2 disc, **SCPS-15026**.
- Windows x64, MSVC, and the pinned PS2Recomp source for development builds. [Build notes](notes/native-startup.md)

## How it works

1. PS2Recomp translates the game’s Emotion Engine code to C++.
2. The Windows runner supplies the verified early-boot BIOS services.
3. The built-in IOP runtime loads and executes the original disc modules.
4. The current renderer uses the CPU GS backend with raylib/OpenGL presentation. PCSX2 supplies reference runs for development.

## Platform support

| Platform | Status |
| --- | --- |
| Windows 11 x64 | Fresh build verified through the pier arrival. An earlier local controller build verified bedroom movement |
| Other platforms | Untested |


## Performance checkpoint

The [29 December unified build](notes/performance-research.md#ferry-and-audio-investigation) reached 59.9985 guest fields/s over a 40-field Wooded test. A separate run averaged 41.60 on Ferry and 59.0 over two steady Pier samples. Startup audio losses and playback underruns remain open. The [release target](notes/gpu-acceleration.md#acceptance) requires exact visuals and audio with sustained 59.94 guest fields/s on the same build and settings.

### Earlier Wooded experiments

In two matched native replays on a Ryzen 7 7435HS, the VU1 write-slot change improved wooded-scene speed from 10.32 to 11.88 and from 11.04 to 11.72 guest fields per second. Matching rendered pixels and source PCM were preserved across the native runs. Audio still recorded 14 underrun starts in each measured interval. PCSX2 advanced at full speed in the same scene with its normal speed limiter. The native 640×448 async CPU GS and PCSX2 D3D12 render paths differ. [Benchmark and settings](notes/native-startup.md#verified-vu-integer-and-accumulator-write-occupancy)

The next VU1 store-retirement change raised the same scene from 11.76 to 12.05 and from 11.20 to 11.80 guest fields per second in opposite-order runs. Matching captures and PCM were preserved, with 14 underrun starts per run. [Store retirement benchmark](notes/native-startup.md#verified-vu-store-retirement-scan)

MSVC link-time optimization for the VU interpreter improved the same scene from 12.34 to 13.21 and from 11.99 to 13.02 guest fields per second. Rendered pixels and source PCM matched. Audio still recorded 14 underrun starts per run. [VU link-time optimization benchmark](notes/native-startup.md#verified-msvc-link-time-optimization-for-vu-execution)

Four-lane SIMD lowered the median time of the hot VU1 call in all three replays. Guest speed rose to 13.93 and 14.12 fields per second in two replays and held at 13.17 in the third. Rendered pixels and source PCM matched, and each interval still had 14 audio underrun starts. [SIMD benchmark](notes/native-startup.md#verified-x64-simd-vu-operand-normalization)

Reusing normalized FMAC operands advanced the scene from 14.12 to 14.53 and from 13.45 to 15.44 guest fields per second in two comparisons against SIMD alone. Frames and source PCM matched. Audio still had 14 underrun starts in each measured interval. [FMAC benchmark](notes/native-startup.md#verified-fmac-reuse-of-normalized-operands)

An experimental VU1 loop-carry path improved the wooded scene over guest fields 2240–2280 in both run orders. Each comparison used the same Windows x64 executable, neutral input, and the async CPU GS with OpenGL presentation.

| Run order | Carry off | Carry on | Audio underrun starts, off → on |
| --- | ---: | ---: | ---: |
| Off then on | 15.47 fields/s | 18.87 fields/s | 14 → 11 |
| On then off | 17.38 fields/s | 19.35 fields/s | 13 → 13 |

Field-2251 RGBA and VRAM matched byte for byte, common source PCM matched, and neither pair recorded audio drops in the measured window. The control varied between runs and both pairs fell below 59.94 fields/s. The optimization is pending cross-scene verification before release.

## Development

For an existing checkout, start with [project instructions](AGENTS.md) and the newest local `HANDOFF.md` checkpoint. [Antigravity setup and transfer guide](ANTIGRAVITY.md) covers the Windows workspace and retained experiments.

Use the pinned PS2Recomp revision and apply the port patches in the documented order. The startup notes record the Windows build, local disc input, and replay checks. [Build and patch notes](notes/native-startup.md)

### Build and launch

1. Clone this repository and check out pinned PS2Recomp revision `a25c97a4284aab547cbf6f50758238c8cf4ac827`.
2. Apply the baseline runtime/IOP patches, then apply the 31 opt-in performance and playability patches sequentially from [opt-in runtime performance patches](notes/native-startup.md#opt-in-runtime-performance-patches).
3. Build Release x64 with Visual Studio / CMake (`ps2xRuntime`, `ps2xIOP`, and `ps2EntryRunner`).
4. Place your own `SCPS_150.26` ELF and writable `mc0.ps2` beside the runner and double-click **`play.cmd`** (or drag your `.iso` onto `play.cmd`), which sets all verified 60 f/s flags automatically. To launch manually:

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
ps2EntryRunner.exe SCPS_150.26 "..\my ps2 game.iso"
```

### Controls (Keyboard, Mouse & Gamepad)

*Boku no Natsuyasumi 2* uses tank movement with pressure-sensitive walk/run: **`W`** walks smoothly (35% `Cross` pressure — ideal for sneaking up on bugs), **`Left Shift + W`** sprints (100% `Cross` pressure), **move the mouse left/right while holding `W`** to steer smoothly (press **`F3`** to toggle cursor lock for unlimited turning; `Esc` or `Alt+Tab` auto-unlocks), **`A` / `D`** turns left/right in place, and **`S`** turns around/backs up. Press **`F2`** to toggle `W` auto-`Cross` on/off. In Title, In-Game, Inventory, and Diary Save/Load menus, use **Arrow keys** to move the cursor, **`E`** (or **Left Click**) to confirm/save, and **`Space`** (or **Right Click**) to go back/cancel.

| PS2 Control | Keyboard & Mouse | Classic Fallback |
| --- | --- | --- |
| Walk / Sprint / Turn (`WASD` + Mouse) | `W` (Walk), `Left Shift + W` (Sprint), `W` + Mouse Left/Right (Smooth Steer), `A`/`D` (Turn), `S` (Back) | `Space`/`Shift` + Arrows |
| Menu Navigation / Pure D-Pad | Arrow keys (`Up`/`Down`/`Left`/`Right`) | — |
| Cross (`X`) — Walk / Run / Cancel | `Space`, `Left Shift`, Right Click | `X` |
| Circle (`O`) — Interact / Confirm / Save | `E`, Left Click | `C` |
| Square (`[]`) — Bug Net / Swim / Action | `F`, Middle Click | `Z`, `Numpad 0` |
| Triangle (`/\`) — In-Game Menu / Inventory | `Tab`, `T`, `Mouse4` (Side) | `V`, `Numpad 1` |
| Start — Title Start / Pause | `Enter`, `P`, `Esc` | `Enter` |
| Select — Map / View | `M`, `Backspace`, `Mouse5` (Extra) | — |
| L1 / R1 | `Q` (Mouse Wheel Up) / `R` (Mouse Wheel Down) | — |
| L2 / R2 | `1` (`Left Ctrl`) / `3` (`Right Shift`) | — |
| L3 / R3 | `G` (`Left Alt`) / `H` (`Right Ctrl`) | — |
| Right Stick (Camera) | Mouse movement, `I` `J` `K` `L` | Gamepad Right Stick |
| Toggle `WASD` auto-`Cross` | `F2` (starts ON) | — |
| Toggle Mouse Cursor Lock | `F3` (auto-unlocks on `Esc` / `Alt+Tab`) | — |
| Cycle GPU Fullscreen Upscaler | `F4` (`FSR1 EASU+RCAS` default -> `Crisp` -> `Smooth` -> `Subtle CRT`) | — |
| Cycle Controls HUD | `F5` (`Auto` ON by default: full side HUD in fullscreen pillarbox, compact bar when windowed -> `Full` -> `Hidden`) | — |
| Audio Mute / Volume | `F6` (Mute), `[` / `]` (Volume -/+10%) | — |
| Toggle Mini Perf Badge | `F7` (`f/s` + audio drops) | — |
| Fast-Forward / Turbo | `F8` (`1×` -> `2×` -> `4×` -> `Max`, auto-mutes audio while active) | — |
| Borderless Fullscreen | `F11`, `Alt+Enter` | — |
| Clean Framebuffer Screenshot | `F12` (saves `screenshots/capture_*.png` without HUD) | — |
| Exit Window | `Alt+F4` / Window `X` | Window Close |

<details>
<summary>Disc identity, function map, and reproduction checks</summary>

### Verified function-map checkpoint

- Ghidra with the R5900 extension recovered 5,338 function rows and exported 23,354 additional executable-label seeds. The 28,692 CSV starts were unique and aligned. The coordinator independently checked both export digests, the ELF entry, and five previously identified hardware instruction sites. There are 150 rows where the body-size field differs from the end-to-start span.
- The pinned PS2Recomp CSV loader and its original section/address helpers were compiled into an isolated x64 test harness. With the ELF’s EE `.text` bounds supplied, the actual CSV loaded 28,621 unique starts and skipped 71 outside that section. The entry `0x00100008–0x001000B4` survived. This verifies CSV intake under those bounds. A full PS2Recomp integration test is still pending.
- The packet at `0x00252260` is a RET DMA tag with QWC 986 and eight `MPG` uploads totaling 1,965 VU instructions. The first command starts in the upper tag half, so tag transfer matters. The pinned runtime has a source path for that layout. The upload packet contains no `MSCAL` or `MSCALF`. The mapped caller, lane table, and DMA register setup statically resolve to VIF1 with tag transfer enabled. Confirm that state on a reference run and locate the separate launch.

The [Windows GS smoke test](notes/windows-gs-smoke.md) verified 2,048 pixels of an original synthetic frame through the pinned C++ CPU backend. The x64 build also displayed the frame in a Win32 window and matched five client pixel samples.

The [first native Windows startup](notes/native-startup.md) built the translated title and reached the guest entry. The [callback stack fix](notes/native-startup.md#callback-stack-fix) passes 49 focused tests and advances startup past syscall `0x83`. The [SIF startup fix](notes/native-startup.md#native-sif-startup-fix) clears the original polling loop, the [cold-boot IOP Heap bind](notes/native-startup.md#native-cold-boot-bind-fix) wakes the main EE thread, and CDVD Init and both [cold SCMD replies](notes/native-startup.md#cdvd-scmd-before-the-first-iop-reboot) match the reference. The native build delivers the [first IOP reset request](notes/native-startup.md#first-iop-reboot-request) and waits for reboot completion. Later native runs reach the title overlay and wooded-path attract scene.

### Local input and exact build

- Disc image: `my ps2 game.iso` in the parent directory on the original workstation. Size 3,576,135,680 bytes.
- Disc SHA-256: `12a906c0eb77af89bf64729a6d1241a1f9481973d1d85744a0d54e364de095c2`. `7z t -tiso` read all 926 ISO 9660 files successfully and warned about 373,587,968 bytes after the declared volume (offset `3202547712`). All file extents reachable from the primary ISO 9660 directory fit within the volume. The tail contains nonzero data of unknown purpose; preserve the full image as the reference.
- `SYSTEM.CNF` selects `cdrom0:\SCPS_150.26;1`, version `1.03`, video mode `NTSC`. The serial identifies the Japanese PS2 release of Boku no Natsuyasumi 2. Use the executable hash to identify this exact build. [PS2 serial listing](https://playstationdev.wiki/ps3/PS2_Emulation/PS2_Games_Masterlist)
- Boot ELF: `scps_150.26`, 1,751,788 bytes, ELF32 little-endian MIPS executable, entry `0x00100008`, flags `0x20924001`. SHA-256 `ecdac5741e092099e08834ea16b785cdfd70bc750855caa6c4dd28fc689cb6b1`.
- `.text` begins at file offset `0x1000` and virtual address `0x00100000`. Length `0x15225c` (1,385,052 bytes). `.vutext` is `0x4850` bytes at file offset `0x153260`. Ten `.DVP.overlay.*` sections and their tables also remain in the file. The ELF has no `.symtab`.

### Hardware dependencies and Windows work

| Area | Evidence in this build | Windows work |
| --- | --- | --- |
| Emotion Engine, timing and interrupts | R5900-family boot ELF. A store at `0x00124FE0` targets EE timer 0 mode at `0x10000010`. The scan also found interrupt controller and scratchpad DMA accesses. | Translate the EE code to x64 and preserve guest addresses, scratchpad, DMA completion, timer events, interrupts, and frame pacing. Recover function boundaries and indirect dispatch for this stripped build. |
| GS graphics, VIF, vector units and DMA | `.vutext`, DVP overlays and `DobVuSetReg` diagnostics. A store at `0x0020B150` targets VIF1 at `0x10003C10`. A store at `0x0020BF50` targets the GIF DMA channel control at `0x1000A000`. Code at `0x00106834` forms the GS control/status register address `0x12001000`. | Reuse the runtime's VIF/GIF/GS paths and verify this game's vector microprogram uploads, GIF command order, texture and framebuffer behavior, and synchronization. Only replace paths that fail parity checks. |
| Movies and the IPU | `movie/*.pss`, a `sceMpegGetPicture` diagnostic, and IPU/DMA register traffic. A store at `0x0023EA34` targets IPU control at `0x10002010`. | Validate IPU compatibility for the movie path. If it falls short, replace movie playback at a stable boundary with a host decoder that preserves timing, audio sync and skip behavior. |
| IOP, audio and controller | Disc ships `ioprp242.img`, `rxsnddrv.irx`, `libsd.irx`, `padman.irx`, and `sio2man.irx`. The sound driver contains `libsd`, `sifcmd`, and PCM/ADPCM streaming diagnostics. The pad module contains `sio2man` and SIF DMA diagnostics. The disc has `bgm/*.xwb` audio banks. | Exercise the IOP module loader and SIF/RPC paths before adding hooks. Validate the sound driver's commands, streaming, and mixing. Back the pad service with host controller input and preserve button and axis semantics. |
| Storage and disc reads | `mcman.irx`, `mcserv.irx`, and memory-card format and slot diagnostics. The ELF references `cdrom0:` and `/boku2.img`. The image contains `boku2.img`, `map/*.bin`, and movie/audio assets. | Map disc reads to a local image or validated asset resolver, preserving seek semantics and asynchronous completion. Back memory-card calls with local saves and test slot discovery, writes, reloads, and error handling. |

Register names were cross-checked against the [PS2 hardware map](https://israpps.github.io/ps2tek/). Instruction addresses are guest virtual addresses. Register matches are static observations. Embedded strings and shipped modules establish that the support code is present. Gameplay reachability and exhaustiveness remain unverified.

### PS2Recomp fit

Source snapshot checked with Tokless and CodeGraph: [`a25c97a`](https://github.com/ran-j/PS2Recomp/tree/a25c97a4284aab547cbf6f50758238c8cf4ac827).

- The translator targets the EE/R5900 and has support for MMI and VU0 macro instructions. The loader accepts ELF32 little-endian MIPS executables. The runtime already handles pieces of the GIF DMA chains, VIF0/VIF1 transfers, and IOP module loading. These paths are a useful starting point. [Project README](https://github.com/ran-j/PS2Recomp/blob/a25c97a4284aab547cbf6f50758238c8cf4ac827/README.md)
- CodeGraph traced the GIF kick through `PS2Runtime::kickGifDmaChainFromMMIO` and queued transfers through `PS2Memory::processPendingTransfers`. It also found an MCSERV fallback whose shown directory handler can report zero entries. Treat title-specific VU/GS parity, IPU playback, audio RPC, and memory-card enumeration as open checks. [Runtime code](https://github.com/ran-j/PS2Recomp/tree/a25c97a4284aab547cbf6f50758238c8cf4ac827/ps2xRuntime/src/lib) · [MCSERV fallback](https://github.com/ran-j/PS2Recomp/blob/a25c97a4284aab547cbf6f50758238c8cf4ac827/ps2xIOP/src/modules/mcserv.cpp)
- Graphics is the biggest technical risk because both vector microprograms and GS-specific command traffic are present. A successful EE compile alone leaves this work open. The firmware dump is unnecessary for reproducing this static analysis.

### Reproduce the checks

1. Run `7z e -tiso -so "<path to ISO>" SYSTEM.CNF` and verify the boot member. For selective extraction use `7z e -tiso "<path to ISO>" "-o<local scratch directory>" scps_150.26`. Use `-tiso` because auto-detection reported a header warning, while the explicit ISO reader returned the boot config successfully. Verify the ELF hash before reusing any address in this document.
2. With REA 7.1.0, run `inspect_firmware_mmio` on the carved `.text` bytes as `mips32le` at `0x100000`. Supply a PS2 register map or filter returned addresses against PS2Tek. Page the `firmware-mmio` access view and distinguish loads/stores from address materialization. The scan examined 346,263 aligned words. It misses computed addresses and instructions outside its decoder, and it cannot establish runtime execution. [REA MMIO documentation](https://github.com/morluto/rea/blob/main/docs/guides/firmware/firmware-mmio.md)
3. REA’s Windows Ghidra adapter rejected this MIPS ELF. Use standalone PS2-capable Ghidra for the function map. Verify the chosen processor profile against the known entry and register sites, then use PS2Recomp's exporter to generate a build-specific TOML and CSV. [Ghidra exporter](https://github.com/ran-j/PS2Recomp/blob/a25c97a4284aab547cbf6f50758238c8cf4ac827/ps2xRecomp/tools/ghidra/ExportPS2Functions.java)

</details>

### Next milestones

1. [Measure the development workflow](notes/development-tools.md#benchmark-development-turnaround) from edit to verified result. Reuse compatible builds, run [affected checks](notes/development-tools.md#offline-test-selection) and [validate restart points](notes/performance-research.md#checkpoint-decision) for recurring workload costs.
2. Measure native VU1 and CPU changes on matched gameplay and ferry workloads. Confirm gains in both orders with matching output.
3. Verify sustained movement, interactions, ordinary diary save and cold reload on an isolated card. Compare against PCSX2 and verify a clean Windows launch.

## Credits

- **Original game** — developed by Millennium Kitchen and published by Sony Computer Entertainment. [Millennium Kitchen’s game history](https://www.mkitchen.co.jp/works) · [Sony’s 2002 report](https://www.sony.com/ja/SonyInfo/IR/library/report/sony_tyu_2002.pdf#page=9)
- **PS2Recomp** — ran-j and contributors, for the static recompiler and runtime this port builds on. [Pinned source](https://github.com/ran-j/PS2Recomp/tree/a25c97a4284aab547cbf6f50758238c8cf4ac827)
- **raylib** — Ramon Santamaria and contributors, for the windowing and OpenGL presentation library used in the Windows runner. [raylib](https://github.com/raysan5/raylib)
- **PCSX2 and ps2dev** — emulator reference runs and PS2SDK protocol references. [PCSX2](https://github.com/PCSX2/pcsx2) · [PS2SDK](https://github.com/ps2dev/ps2sdk)
- **Ghidra and chaoticgd** — reverse-engineering tools and the Emotion Engine extension used for the function map. [Ghidra](https://github.com/NationalSecurityAgency/ghidra) · [Emotion Engine Reloaded](https://github.com/chaoticgd/ghidra-emotionengine-reloaded)
- **HilltopWorks** — the translation project’s archive tooling was consulted as a reference for BOKU2.IDX and BOKU2.IMG. [Archive tooling](https://github.com/HilltopWorks/BokuNoNatsuyasumi2/blob/b1b48080170dceed7399ec290808e0a866da4992/UNPACK.py#L270-L350)

For additional research references, see [Related ports and protocol references](notes/related-ports.md). For third-party code, see the upstream license and notice files.
