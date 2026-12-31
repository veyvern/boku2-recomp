<div align="center">

# Boku no Natsuyasumi 2 for Windows

An unofficial Windows x64 port of the Japanese PlayStation 2 release **SCPS-15026**.<br>
The project aims to preserve the original visuals, sound and timing while adding keyboard, mouse and gamepad controls.

The English localization is the work of [Hilltop and the translation team](#credits).

[Quick start](#quick-start) · [Controls](#controls) · [Progress](#progress) · [Building from source](#building-from-source) · [Credits](#credits) · [Rights and distribution](#rights-and-distribution)

</div>

## Quick start

Use **Windows 10 or 11 x64** with **OpenGL 3.3 or newer**. The runner uses the original game executable and disc data. It does not need a separate PS2 BIOS or a PCSX2 installation.

Choose **one** package from the [**v1.0.0 release**](https://github.com/veyvern/boku2-windows-port/releases/tag/v1.0.0).

| Package | How to start |
| --- | --- |
| `BokuNoNatsuyasumi2-full-v1.0.0.exe` | Download this file alone, run it and open **Boku no Natsuyasumi 2** from the Start menu. Includes the game files without personal saves. |
| `BokuNoNatsuyasumi2-Setup-v1.0.0.exe` | Install, then use the **Open Install Folder** shortcut to add your own game files as shown below. |
| `BokuNoNatsuyasumi2-Windows-x64-v1.0.0.zip` | Extract the archive. Find the folder containing `BokuNoNatsuyasumi2.exe` and add your own game files there. |

**For the last two packages,** use files you are authorized to use. Create the `data` folder if needed, then launch `BokuNoNatsuyasumi2.exe`.

```text
BokuNoNatsuyasumi2.exe
ps2EntryRunner-unified-v7.exe
SCPS_150.26                    ← original game executable (ELF)
data/
    game.iso                   ← disc image
```

<details>
<summary>Prefer to keep the disc image elsewhere?</summary>

Leave `SCPS_150.26` beside the runner and drag the ISO onto [`play.cmd`](play.cmd). You can also pass the path in PowerShell.

```powershell
.\play.cmd "D:\Games\Boku2\game.iso"
```

</details>

> **Saves** live in `mc0.ps2` beside the game executable. The runtime creates a blank card on first access if the folder is writable. Follow the game’s formatting prompt for a new card.
>
> **Back up an existing card before changing builds or reinstalling.**

<details>
<summary>Check the game files or troubleshoot startup</summary>

Run this in the launcher folder to compare your files with the tested English-language build of SCPS-15026. Other revisions and translations can produce different hashes.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\SCPS_150.26', '.\data\game.iso'
```

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `SCPS_150.26` | 1,751,788 | `ecdac5741e092099e08834ea16b785cdfd70bc750855caa6c4dd28fc689cb6b1` |
| `data\game.iso` | 3,576,135,680 | `12a906c0eb77af89bf64729a6d1241a1f9481973d1d85744a0d54e364de095c2` |

- **Missing runner** — GitHub’s source archive contains patches and build inputs. Use a compiled runner with the launcher.
- **Missing disc** — The Windows launcher checks `data\game.iso`. Pass the ISO path explicitly when using `play.cmd`.
- **Different hash** — Check the disc revision and file integrity. Renaming a different revision cannot make its code addresses match.

</details>

## Controls

- Hold <kbd>W</kbd> to walk, add <kbd>Left Shift</kbd> to sprint and move the mouse to steer.
- In menus and the Picture Diary, use the <kbd>arrow keys</kbd>, <kbd>E</kbd> to confirm and <kbd>Space</kbd> to go back.

| Action | Keyboard and mouse |
| --- | --- |
| Turn or back up | <kbd>A</kbd> / <kbd>D</kbd> to turn, <kbd>S</kbd> to back up |
| Interact · Circle | <kbd>E</kbd>, left click or <kbd>C</kbd> |
| Run or cancel · Cross | <kbd>Space</kbd>, <kbd>Left Shift</kbd>, right click or <kbd>X</kbd> |
| Bug net · Square | <kbd>F</kbd>, middle click, <kbd>Z</kbd> or <kbd>Numpad 0</kbd> |
| Menu · Triangle | <kbd>Tab</kbd>, <kbd>T</kbd>, <kbd>Mouse 4</kbd>, <kbd>V</kbd> or <kbd>Numpad 1</kbd> |
| Start / Select | <kbd>Enter</kbd>, <kbd>P</kbd> or <kbd>Esc</kbd> / <kbd>M</kbd>, <kbd>Backspace</kbd> or <kbd>Mouse 5</kbd> |
| Camera | Mouse or <kbd>I</kbd> <kbd>J</kbd> <kbd>K</kbd> <kbd>L</kbd> |

<details>
<summary>Shoulder buttons, stick clicks and PC shortcuts</summary>

| Input | Action |
| --- | --- |
| <kbd>Q</kbd> / <kbd>R</kbd> or wheel up / down | L1 / R1 |
| <kbd>1</kbd> or <kbd>Left Ctrl</kbd> / <kbd>3</kbd> or <kbd>Right Shift</kbd> | L2 / R2 |
| <kbd>G</kbd> or <kbd>Left Alt</kbd> / <kbd>H</kbd> or <kbd>Right Ctrl</kbd> | L3 / R3 |
| <kbd>F2</kbd> / <kbd>F3</kbd> | Toggle automatic walk input / mouse lock |
| <kbd>F4</kbd> | Cycle FSR1, crisp, smooth and CRT filters |
| <kbd>F5</kbd> / <kbd>Shift+F5</kbd> | Toggle prompts / full controls panel |
| <kbd>F6</kbd> / <kbd>[</kbd> / <kbd>]</kbd> | Mute / volume down / volume up |
| <kbd>F7</kbd> | Show guest speed and audio drops |
| <kbd>F8</kbd> | Cycle 1×, 2×, 4× and maximum speed |
| <kbd>F11</kbd> or <kbd>Alt+Enter</kbd> | Toggle borderless fullscreen |
| <kbd>F12</kbd> | Save a PNG in `screenshots` |
| <kbd>Alt+F4</kbd> | Exit |

</details>

## Progress

The target is **59.94 guest fields per second** at normal speed with responsive input, matching pixels and matching source audio. The window’s frame rate alone cannot confirm game speed.

| Area | What has been verified |
| --- | --- |
| **Gameplay** | Native boot, New Game, the ferry, pier and bedroom, and early gameplay through Day 3. |
| **Picture Diary** | A v7 development build wrote a Day 2 save and loaded it into Day 3 after a fresh start. |
| **Performance** | A short v1.0.0 check recorded 60.1 guest fields/s with zero underruns and zero dropped audio frames in that sample. |
| **Remaining work** | Verify sustained speed, full-game progression and visual and audio parity. An earlier reload test recorded dropped frames even with zero underruns. |

> **For a useful bug report,** include the build, Windows version, CPU and GPU, where the problem starts, the shortest steps to reproduce it, and what you expected. For timing issues, set <kbd>F8</kbd> to **1×** and include the <kbd>F7</kbd> readings.
>
> Leave out game data, saves and personal paths.

## Building from source

[PS2Recomp](https://github.com/ran-j/PS2Recomp) translates the game’s Emotion Engine code to C++. The runner links that code with `ps2xRuntime` and `ps2xIOP`. The CPU handles PS2 graphics emulation, while OpenGL presents and scales the image.

> **This checkout is a patch set.** A fresh clone lacks the generated game code, the complete title configuration and some local optimizations used by the v7 runner. The steps below describe the build process. Reproducing the release binary from a clean clone remains open.

1. Start with Git, CMake 3.21 or newer, MSVC with C++20 support and a Windows SDK. Check out the [pinned upstream revision](https://github.com/ran-j/PS2Recomp/tree/a25c97a4284aab547cbf6f50758238c8cf4ac827).

   ```powershell
   git clone https://github.com/ran-j/PS2Recomp.git
   git -C PS2Recomp checkout --detach a25c97a4284aab547cbf6f50758238c8cf4ac827
   git -C PS2Recomp submodule update --init --recursive
   ```

2. Follow the [startup notes](notes/native-startup.md) for the baseline [runtime patches](patches/). Apply the [31 optional performance patches](notes/native-startup.md#opt-in-runtime-performance-patches) in the documented order.

3. Use the [upstream Ghidra export](https://github.com/ran-j/PS2Recomp/blob/a25c97a4284aab547cbf6f50758238c8cf4ac827/ps2xRecomp/tools/ghidra/ExportPS2Functions.java) to create a TOML configuration and function map for the verified ELF. Merge [`ee-entry-seeds.csv`](ee-entry-seeds.csv) into the map before running `ps2_recomp`. The CSV supplies additional entry points.

4. Compile the generated C++ and patched runtime for Release x64. Launch the resulting runner with [`play.cmd`](play.cmd) or the [Windows launcher](installer/launcher.cpp).

[`build-installer.cmd`](installer/build-installer.cmd) compiles the launcher and invokes Inno Setup. It expects a prebuilt runner, local artwork and a specific Visual Studio installation.

- The [default recipe](installer/BokuNoNatsuyasumi2.iss) also packages the local memory card.
- The [alternate recipe](installer/BokuNoNatsuyasumi2-Public.iss) omits the ISO, ELF and card.

Inspect the compiled file list before sharing any build.

## Credits

**Original game** — Developed by Millennium Kitchen and published by Sony Computer Entertainment.

**English translation** — [Hilltop’s original release and credits](https://www.patreon.com/hilltopworks/posts/boku-no-2-patch-92070798) document the team behind the English patch.

| Contributor | Work |
| --- | --- |
| **Hilltop** | Led the localization, reverse engineering and programming |
| **Cargodin** | Localization support |
| **OldGameBox** | Graphics and video editing |
| **blamerobots** | Graphics editing |
| **SnowyAria** | Additional audio transcription |
| **Oculin and gwendolyn** | Playtesting |

**Tools and references** — Thanks to the [PS2Recomp](https://github.com/ran-j/PS2Recomp), [raylib](https://github.com/raysan5/raylib), [PCSX2](https://github.com/PCSX2/pcsx2), [PS2SDK](https://github.com/ps2dev/ps2sdk) and [Ghidra](https://github.com/NationalSecurityAgency/ghidra) contributors.

[Hilltop’s tools](https://github.com/HilltopWorks/BokuNoNatsuyasumi2) also helped document the game’s archive format.

## Rights and distribution

This is an independent preservation project, unaffiliated with Millennium Kitchen or Sony Computer Entertainment. The original game, artwork, audio and trademarks belong to their respective rights holders.

[PS2Recomp’s GPLv3 license](https://github.com/ran-j/PS2Recomp/blob/a25c97a4284aab547cbf6f50758238c8cf4ac827/LICENSE) applies to its covered code. When distributing covered binaries, provide the required notices, license and corresponding source under its terms. Review [raylib’s license](https://github.com/raysan5/raylib/blob/5.5/LICENSE) as well. These licenses grant no rights to the original game.

> Preservation is the motivation for this work. The [U.S. video game preservation exemption](https://www.copyright.gov/title37/201/37cfr201-40.html) addresses specific access-control restrictions under limited conditions. It does not grant general permission to redistribute games.
