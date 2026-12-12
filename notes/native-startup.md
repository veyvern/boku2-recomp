# First native Windows startup

**Build and runtime result:** The Windows x64 runner built with MSVC 19.51 and PS2Recomp `a25c97a4284aab547cbf6f50758238c8cf4ac827`. All 28,621 accepted function-map starts were present in the generated dispatch table. Three launches of the pinned disc build entered guest code at `0x00100008` and stopped before the title menu. The renderer configuration was the CPU GS backend with one synchronous raster thread and raylib/OpenGL 3.3 presentation on an RTX 4050.

## First reproducible failure

```text
async callback stack rejected: size=0x4000 candidate=[0x1efc000,0x1f00000) floor=0x1f00000
EE invocation stack: pc=0x219158 thread=1 depth=0 allocated=0
Error during program execution: EE invocation stack space exhausted
```

The callback allocation follows syscall `0x83` at guest PC `0x00219154`, with resume PC `0x00219158`. The title's earlier `SetupThread` call requests a 1 MiB main stack at the top of RAM. At the observed failure the callback allocator's top and floor both equal `0x01F00000`, so it rejects the first 16 KiB allocation. The baseline runner returns exit code 0 despite this failure; check the guest progress and stderr.

## Reproduce and advance

The current workstation retains `REPRODUCE.md`, the pinned dependency list, startup patches, and the `build-tools.ps1`, `build-title.ps1`, and `run-title.ps1` scripts under `%LOCALAPPDATA%\Temp\opencode\ps2-native-id3-a25c97a`. In that directory, the verified sequence was `.\build-tools.ps1`, `.\build-title.ps1`, then `.\run-title.ps1 -Iso '<full path to my ps2 game.iso>'`. The two baseline launches and the third, instrumented launch are recorded locally; the quoted diagnostics come from `startup-blocker.stderr.log`.

## Callback stack fix

Apply [`ps2recomp-ee-callback-stacks.patch`](../patches/ps2recomp-ee-callback-stacks.patch) with `git apply` from the pinned PS2Recomp source root. The patch places the callback arena below the main stack and caps the heap at the arena floor. For this title the heap ends at the exclusive limit `0x01E00000`, callbacks occupy `[0x01E00000, 0x01F00000)`, and the main stack occupies the top 1 MiB.

The new regression reproduced the exhaustion error on the original runtime. The patched kernel and interrupt suites passed **49/49** (`scheduler-verified.tests.log`). An incremental Release build reused translated title objects and advanced past syscall `0x83` to four EE threads. In the 15-second run, ticks 240–720 sampled guest PC `0x002138C0`, return address `0x0022A588`, six VIF writes, and no DMA starts, GIF copies, or GS writes (`scheduler-verified-run.log`). The captured frame was uniformly magenta; no menu was verified. Next, identify the writer of the polled guest word at `0x0036BB00` and check whether it runs on both the PS2 reference and the Windows build.
