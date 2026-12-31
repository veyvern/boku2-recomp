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

The new regression reproduced the exhaustion error on the original runtime. The patched kernel and interrupt suites passed **49/49** (`scheduler-verified.tests.log`). An incremental Release build reused translated title objects and advanced past syscall `0x83` to four EE threads. In the 15-second run, ticks 240–720 sampled guest PC `0x002138C0`, return address `0x0022A588`, six VIF writes, and no DMA starts, GIF copies, or GS writes (`scheduler-verified-run.log`). The captured frame was uniformly magenta; no menu was verified.

## Startup SIF handshake

Static analysis of the pinned ELF found that the initializer sends system command `0x80000002` at `0x002138B4`, then polls SIF software register 0 at `0x0036BB00` until it becomes nonzero. The receive table installs `0x002199E0` for `SET_SREG` (`0x80000001`). That handler reads the register index and value at packet offsets `0x10` and `0x14` and stores at `0x002199F8` to `0x0036BB00 + 4*index`.

An instrumented native run found an earlier failure: SIF register `4` returned ready (`0x00020000`), but register `2` (`SIF_REG_SUBADDR`) had no entry and returned zero at guest return PC `0x00219C6C`. IOP readback confirmed that both `0x80000002` packets landed at address zero: a 20-byte option-0 packet advertising EE receive buffer `0x0036B900`, followed by a 16-byte option-1 packet. Pinned `ps2xRuntime/src/lib/Kernel/Stubs/SIF.cpp:89–104` initializes the ready flag without publishing the IOP receive address. Local evidence: `sif-startup-probe/run.stderr.log` and `run.stdout.log` under the same scratch root.

The pinned runtime's EE-to-IOP DMA path copies the packet and notifies `IopSubsystem`, but the IOP RPC service notification is a no-op (`ps2xIOP/src/emulator/services/iop_rpc.cpp:340`). The inspected IOP `InitCmd` and `InitRpc` paths are stubs, and the implemented command sender goes in the reverse direction, IOP to EE. No reusable consumer was found on the inspected path. Publishing a nonzero address alone would not establish command handling.

A full BIOS-backed PCSX2 2.8.2 reference run confirmed both EE breakpoints:

| Breakpoint | Observed |
| --- | --- |
| `0x00219C6C`, after reading register `2` | `$v0 = 0x0001D1E0`, the reference IOP receive address. |
| `0x002199F8`, before the `SET_SREG` store | `$v0 = 0x0036BB00`, `$v1 = 1`. The EE packet at `$a0 = 0x00081F30` contained command `0x80000001`, index `0`, value `1`. After stepping, the guest word contained `1`. |

Local evidence: screenshots and `debug-full-boot.emulog.txt` in `%LOCALAPPDATA%\Temp\opencode\pcsx2-reference-f630592b`. The reference trace did not capture which IOP code publishes the receive address or handles the two startup options. The native acceptance check is that the runtime advertises a usable IOP buffer and the title's own EE receive handler writes the flag through the reply path.

## Native SIF startup fix

Apply [`ps2recomp-sif-startup.patch`](../patches/ps2recomp-sif-startup.patch) after the callback stack patch on the pinned PS2Recomp source. The runtime advertises an allocated IOP command buffer and delivers the startup `SET_SREG(0, 1)` reply through the existing EE SIF0 interrupt handler. The regression fails on the original runtime; the patched SIF DMA suite passes **11/11**.

The incrementally linked Windows runner executed the game's store at `0x002199F8`, wrote `1` to `0x0036BB00`, and left the polling loop at `0x002138C0`. The main thread then waits on semaphore `9` for a synchronous RPC bind (`0x80000009`), with resume PC `0x00213EB0`. The sampled PC `0x00233068` is from another thread. No menu was verified. Local evidence is under `sif-startup-fix` in the native scratch directory: `tests-red.log`, `tests-green.log`, `native.stdout.log`, `trace.stderr.log`, and `wait-trace.stderr.log`.

## First blocking RPC bind

The caller at `0x00217DAC` requests IOP Heap (SID `0x80000003`) in synchronous mode with client `0x0036AC40`. Native IOP RAM readback confirmed the bind packet at `0x00010000` (`sif-startup-fix/bind-id3.stderr.log`), with no IOP modules loaded or RPC servers registered. The current bridge drops the bind before lookup and sends no completion. A miss reply alone would leave startup retrying at `0x00217DC4`.

The title's `FILEIO` IRX in `IOPRP242.IMG` (offset `0x16C80`, 19,573 bytes) passes this SID to `sifcmd` ordinal 17 (`sceSifRegisterRpc`). A standalone pilot loaded and started the exact IRX with no additional modules. The empty registry then contained IOP Heap; IOP RAM readback showed descriptor `0x14048`, handler `0x12964`, and buffer `0x14090` for that run. The unhandled `ioman:31` v1.04 import did not prevent registration. Reproduce from the native scratch root with `cmd /d /c fileio-pilot\run.cmd`; evidence is `fileio-pilot\probe.log` and `input.log`. The next check is to use the real descriptor in a bind completion and verify the EE main thread wakes in the Windows title.

Boot-order evidence limits where that disc module can be used. The first heap bind follows the call at `0x0022A588`; the later path at `0x0022A5D8` reads `IOPCONF.CNF`, which names `/modules/ioprp242.img`. The reference BIOS lists a distinct `FILEIO` in `IOPBTCONF`.

A full PCSX2 boot confirmed that **BIOS `FILEIO` answers the first bind**. The EE received `RPC_END` (`0x80000008`) at `0x00213AD4`, carrying bind request `0x20368040`, client `0x0036AC40`, server descriptor `0x00044EE8`, buffer `0x00044F30`, and a null callback buffer. Stepping confirmed the client field writes. In IOP RAM, the descriptor contained SID `0x80000003` and handler `0x000442F0`. The first eight handler words matched BIOS `FILEIO` at text offset `0xEC0`; the same loaded base resolves its descriptor and buffer offsets to the captured addresses. Both variants statically dispatch allocate, free, and load; the disc variant has an additional allocation path. Live heap-operation parity and semaphore wakeup were not checked.

Reference evidence: `heap-full-boot.emulog.txt` and `heap-*.png` under `%LOCALAPPDATA%\Temp\opencode\pcsx2-reference-f630592b`. The native runtime needs a pre-reboot IOP Heap provider and a bind completion; the disc module must remain in its later boot phase.

### Native cold-boot bind fix

Apply [`ps2recomp-sif-bind.patch`](../patches/ps2recomp-sif-bind.patch) after the callback stack and SIF startup patches. The cold-boot provider advertises IOP Heap from allocated IOP RAM without a BIOS. Guest IOP reboot clears it. A separate post-reboot probe confirmed that the disc `FILEIO` registration subsequently answers with its own descriptor and buffer.

The SIF DMA suite passed **12/12** with the patch; the new regression failed on the baseline. The native game stored the reply in client `0x0036AC40`, consumed the signal on semaphore `9`, and left the bind retry at `0x00217DCC` with zero IOP modules loaded. The next bind requests SID `0x80000592` from `0x0021E1C4` with client `0x0036E768`; the main thread waits on semaphore `10` at `0x00213EB0`. No heap operation or menu was reached. Local evidence: `sif-bind-fix/tests-red.log`, `tests-green.log`, and `trace-followup.stderr.log`.

### Second bind: CDVD Init

[PS2SDK identifies](https://github.com/ps2dev/ps2sdk/blob/master/ee/rpc/cdvd/src/libcdvd.c) SID `0x80000592` as `CD_SERVER_INIT`. The title's `sceCdInit` path binds at `0x0021E1BC` and, once a server is present, calls RPC function 0 at `0x0021E250` with a 4-byte mode and a 16-byte reply. The first call uses mode 0 before `IOPCONF.CNF` is read. Both the BIOS and the later disc image contain distinct `CDVDFSV` modules which statically register this SID; the initial provider is inferred to be the BIOS module. The existing native EE stub does not cover the title's raw SIF message path.

A full PCSX2 v2.8.2 cold boot confirmed BIOS `CDVDFSV` owns the first descriptor: at EE `0x0021E1C4`, client `0x0036E768` held IOP descriptor `0x00042C70` and buffer `0x00043220`; its handler at `0x0003CC34` matched BIOS `CDVDFSV` text offset `0x204`. At `0x0021E258`, RPC function 0 with mode 0 returned successfully and the 16-byte EE reply at `0x0028B8C0` held four little-endian words `{1, 0, 0, 0}`. The title wrapper then returned `2`, so the caller did not retry at `0x0022A4D8`.

Local evidence: `cdvd-*.png`, `cdvd-rom-match.txt`, and `cdvd-full-boot.emulog.txt` under `%LOCALAPPDATA%\Temp\opencode\pcsx2-reference-f630592b`. Mode 1 remains unverified. The native check is to reproduce the bind and mode-0 reply and advance past the same retry branch.

Apply [`ps2recomp-cdvd-init.patch`](../patches/ps2recomp-cdvd-init.patch) after the cold-boot Heap bind patch. The cold provider allocates its descriptor and buffer in IOP RAM, calls the existing CDVD initialization logic, and sends the mode-0 data before RPC completion. Guest IOP reboot clears it. The SIF DMA suite passed **13/13**; the new test failed on the Heap-only baseline.

The Windows build matched the reference reply `{1, 0, 0, 0}` and left the CDVD Init retry, advancing to `0x0022A4E0`. It next waits on the CDVD SCMD bind (SID `0x80000593`, client `0x0028C108`, semaphore `15`, resume PC `0x00213EB0`). No menu was verified. Native logs and frame capture are in `cdvd-init-fix` under the native scratch root.

### CDVD SCMD before the first IOP reboot

The same full-BIOS PCSX2 reference bound SCMD SID `0x80000593` to BIOS `CDVDFSV` (descriptor `0x00042D90`, handler `0x00040BE8`). It issued two synchronous calls before the first IOP reset request. Both returned four bytes at EE `0x0028B8C0`.

| EE call | Function and input | Observed reply |
| --- | --- | --- |
| `0x0023CBFC` | `0x03` (`sceCdGetDiskType`), no input | `0x14` (`SCECdPS2DVD`) |
| `0x0021E630` | `0x22` (`sceCdMmode`), mode `2` | `0x14`, retained from the previous result |

The BIOS SCMD handler rejects `0x22` without changing media mode or writing the shared result buffer. The title ignores that return at `0x00230A34`. The pinned `cdvdman` import's MMODE setter has different behavior and is not a substitute for this cold RPC. The reference reached reset preparation at `0x00218E84`, with command `0x80000003` and argument `rom0:UDNL cdrom0:\MODULES\IOPRP242.IMG;1`. The run stopped before submission; later SCMD behavior remains unverified. Local reference evidence: `scmd-*.png` and `scmd-full-boot.emulog.txt`.

Apply [`ps2recomp-cdvd-scmd.patch`](../patches/ps2recomp-cdvd-scmd.patch) after the CDVD Init patch. The cold runtime provider reproduces both replies; the extended SIF DMA test failed on the CDVD Init baseline and the patched suite passed **13/13**. With the exact ISO, the native build returned `0x14` for both calls and reached reset preparation at `0x00218E84`. The diagnostic stopped before submission, so it did not exercise reboot or disc module startup. Local evidence: `scmd-fix/verified.stderr.log` under the native scratch root.

### First IOP reboot request

A follow-up native run submitted command `0x80000003` at EE `0x00218E9C` (size `0x68`, attribute `0x44`, mode `0`). DMA returned ID `9`; IOP RAM at `0x00010120` contained the reset packet. No disc modules started, and the cold services remained registered. The main thread waited at `0x0022FAB8` for register 4's `BOOTEND` bit (`0x00040000`) and did not resume at `0x00218F28`. Local evidence: `reset-probe/run.log`.

The pinned command bridge rejects the packet at its size filter. The runtime already has an IOP reset primitive and a working individual IRX loader but no UDNL/ROMDIR boot loader. The disc's `IOPRP242.IMG` has no `IOPBTCONF`; archive order is not a verified module start order.

The PS2 reference naturally left the wait: SMFLAG was `0x00050000` at the successful branch at `0x00218F48`, and the EE reached `0x0022FAC8`. The first successful poll had 24 resident IOP modules and an empty SIF RPC server queue. A later snapshot found LOADFILE, FILEIO, Heap, and CDVDFSV servers. Publish reboot completion when the boot phase is ready; RPC registration is a separate milestone. The later controller, memory-card, and sound modules were absent at `BOOTEND`.

The effective order inferred from live module IDs was `SYSMEM`, `LOADCORE`, `EXCEPMAN`, `INTRMANI`, `SSBUSC`, `DMACMAN`, `TIMEMANI`, `SYSCLIB`, `HEAPLIB`, `THREADMAN`, `VBLANK`, `IOMAN`, `MODLOAD`, `ROMDRV`, `STDIO`, `SIFMAN`, `SIFCMD`, `REBOOT`, `LOADFILE`, `CDVDMAN`, `CDVDFSV`, `FILEIO`, `SECRMAN`, `EESYNC`. The export-registration log corroborates order for modules that register exports; individual `_start` calls were not traced. Reference evidence: `bootend-pass/run.log:849–900` and `bootend-pass/{before-modules,bootend-modules,rpc-chain-and-reset}.txt` under the PCSX2 scratch root.

### BIOS-free reboot pilot: TIMEMANI

A scratch native build copied the reset request during DMA, consumed it once at the IOP cycle boundary, and cleared all three cold providers. The focused tests passed **14/14**; the new test failed on the SCMD baseline. Malformed requests left the cold state intact. `BOOTEND` remained clear throughout the partial boot.

The pilot found the original `TIMEMANI` by name in the mounted ISO's reboot image (offset `0x37900`, 5,813 bytes). At IOP `0x00010008`, `mfc0` read processor ID (PRId) `0`. The module took the early exit at `0x00010014`, returned nonresident status `1` after 11 instructions, and never registered `timrman`. A positive loader ID did not imply a successful start.

Local evidence: `reboot-pilot/pilot.stderr.log:16–25` and `reboot-pilot/pilot.scratch.patch`. The pilot was diagnostic; it did not start later modules or add a production reboot path.

Apply [`ps2recomp-iop-prid.patch`](../patches/ps2recomp-iop-prid.patch) after the committed SCMD patch; it does not depend on the scratch pilot. The fix initializes the shared IOP CPU state to PRId `0x1F`, matching [PCSX2 v2.8.2](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/R3000A.cpp#L37-L43) and the saved PS2 reference state. The scheduled-thread `mfc0` regression failed before the fix, and all five IOP suites passed on Windows with a scratch-only shim for the existing `localtime_r` call.

In the rerun, `TIMEMANI` read `0x1F`, passed the check, returned resident status `0`, and registered `timrman` v1.02 (`prid-check/iop-prid.stderr.log:20–25`). The next pilot checks the remaining disc modules in order. `BOOTEND` still remains clear during partial bring-up.

### Ordered disc module pilot

Ten original modules returned resident in reference order: `TIMEMANI`, `SYSCLIB`, `THREADMAN`, `IOMAN`, `MODLOAD`, `ROMDRV`, `STDIO`, `SIFMAN`, `SIFCMD`, and `LOADFILE`. Each registered its expected exports, with none expected for `LOADFILE` at this phase. The pilot used the runtime's bootstrap loader and did not execute disc `LOADCORE` with the ordinary IRX entry ABI. ROMDIR had no `HEAPLIB` member.

On the original runtime, `CDVDMAN` registered its export table but did not return from startup within 2,000,000 instructions. At IOP `0x0002CE3C` (`CDVDMAN+0x2F3C`) it polled byte `0xBF402017` for bit `0x40`. The pinned IOP memory path had no handler for that register; [PCSX2 identifies it as SREADY](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/CDVD/CDVD.cpp#L1784-L1786). Baseline logs and rerun scripts are under `reboot-pilot/ordered` in the native scratch root.

Apply [`ps2recomp-iop-cdvd-ready.patch`](../patches/ps2recomp-iop-cdvd-ready.patch) after the IOP processor-ID patch. It routes SREADY and SDATAOUT byte reads to `IopCdvd` and gives the reset output FIFO its documented empty status. A focused regression failed before the fix; all five IOP suites passed afterward. The patched pilot cleared the poll, `CDVDMAN` returned resident after 980 instructions, and `CDVDFSV`, `FILEIO`, and `EESYNC` also returned resident. `BOOTEND` stayed clear.

Residency did not prove command behavior. The first missing result is the eight-byte Read RTC reply for SCMD `0x08`, written at IOP `0x0002CE90`. The same trace also saw command `0x03` with input byte `0x00` after that. The replay has no command reply yet and continues despite the empty output. Evidence: `reboot-pilot/cdvd-ready/{red.stderr.log,green-confirmed.stderr.log,test-green.log}`.

Apply [`ps2recomp-iop-cdvd-clock.patch`](../patches/ps2recomp-iop-cdvd-clock.patch) after the SREADY patch. It reuses the existing clock packer for SCMD `0x08`. The focused regression failed before the fix and passed afterward. In the ordered pilot, `CDVDMAN` drained eight bytes and SREADY returned to `0x40`. The byte layout matches the reference protocol; the patch retains the runtime's host-local clock, and timezone parity was not checked. Evidence: `reboot-pilot/cdvd-clock/clock.stderr.log:48–90`.

Apply [`ps2recomp-iop-cdvd-version.patch`](../patches/ps2recomp-iop-cdvd-version.patch) next. SCMD `0x03` with input `0x00` returns `03 06 02 00`, matching the local PCSX2 `.mec` and log. The focused regression failed on the clock-only baseline and passed with the patch, including invalid input and FIFO reset checks. The ordered pilot drained the RTC and version replies and reached `EESYNC` with `BOOTEND` clear. After `FILEIO`, the log reported an unknown device before `EESYNC` returned resident. The device and whether it affects post-boot callback registration have not yet been verified. Evidence: `reboot-pilot/cdvd-version/version.stderr.log:48–98`.

### EESYNC post-boot handoff

The original `EESYNC` opened `rom0:SECRMAN` read-only and got `-19` from the runtime's IOMAN. It still called `loadcore:20` with a callback at module offset `+0x80`, priority `2`, no status pointer, and its module GP. The current import returns zero without retaining the callback. The callback itself calls `sifman:24` with `0x00040000`, the `BOOTEND` bit; the current HLE import does not propagate that flag. The ROM open failure did not prevent `EESYNC` from requesting callback registration. Evidence: `reboot-pilot/eesync-evidence/cpu.stderr.log:90–106`.

A scratch build retained and dispatched the callback at successful boot completion with its original GP. The focused regression passed for deferred and one-shot dispatch, saved GP and arguments, EE clear writes, failed boot, and reset discard; it failed when guest callback dispatch was disabled. The native title read `BOOTEND` at `0x00218F38` and advanced to the CMDINIT wait at `0x00219C58`. SMFLAG was `0x00040000` in that native title run, versus `0x00050000` on the PS2 reference. The standalone pilot retained an earlier CMDINIT bit and reported `0x00060000`, which is not a title comparison.

The change is scratch-only because it depends on the ordered loader pilot. Evidence and replayable diff: `reboot-pilot/postboot/{title-queue.stderr.log,standalone-ordered.log,postboot.scratch.patch}`. The next check is to identify which boot stages own `SIFINIT` (`0x10000`) and `CMDINIT` (`0x20000`) before making the handoff a production path.

The PCSX2 IOP write watch captured the three writes to `0xBD000030` in order:

| Flag | Observed writer |
| --- | --- |
| `SIFINIT` (`0x10000`) | Disc `SIFCMD` calls disc `SIFMAN:sceSifInit`; the IOP store is at `0x0001A06C`. |
| `BOOTEND` (`0x40000`) | Disc `EESYNC` calls `sifman:24`; the IOP store is at `0x0001ACB8`. The EE sees `0x00050000` at its successful poll. |
| `CMDINIT` (`0x20000`) | ROM `REBOOT` worker calls disc `SIFCMD:sceSifInitCmd` through `0x0001EE98 → 0x0001EFDC → 0x0001B8F8`, reaching the same SIFMAN store. The EE then leaves its CMDINIT poll. |

Disc `SIFCMD` already advertised its mailbox (`SUBADDR = 0x0001D1E0` in this run) by `BOOTEND`. The BIOS-free native pilot skips ROM `REBOOT`. Reference evidence: `smflag-pass/trace.md` under the PCSX2 scratch root.

The native follow-up located the first divergence at import dispatch. Disc SIFCMD takes the correct initialization branch, but `sifman:5` at native IOP `0x00024E78` reaches the high-level import handler instead of the resolved disc export at `0x00021D48`. The handler sets only an internal initialized flag; the guest SIFINIT store at `0x00021E3C` never runs. The `sifman:27` call at `0x00024FB0` also reaches a high-level handler that drops the mailbox publication. Changing dispatch alone would leave the guest MMIO registers and EE-facing command bridge with separate state. The original ROM worker's eventual call is the disc `sifcmd:4` export, which calls `sifman:24` with `0x20000`. Native evidence: `reboot-pilot/sifinit-id3/native-watch.stderr.log`.

The shared-state scratch pilot passed twice. The original SIFMAN armed SIF1 before writing `0x10000`, `EESYNC` raised the value to `0x50000`, and a scheduled call to the original `sifcmd:4` raised it to `0x70000`. The first post-reboot option-0 init packet (20 bytes, command `0x80000002`) reached the shared mailbox `0x00024FB0`; the bridge accepted EE receive address `0x0036B900` once per run. The reference's EE-side MSFLAG bit comes from a BIOS bootstrap store at `0x800062F4` and is already present before the title requests reboot.

Evidence: `reboot-pilot/sif-handoff-id3/` under the native scratch root, including `assert-handoff.ps1`. These runs reused the compiled game and stopped after the first init packet. The work still depends on the ordered-loader pilot; the next step is to package the verified reboot path for a clean build and test the remaining SIF/RPC exchange.

The packaging check reproduced two failure paths: a missing image removed the cold providers while leaving stale CMDINIT (`0x20000`); a late missing `EESYNC` left provisional SIFINIT (`0x10000`) and SUBADDR (`0x00024FB0`) visible. The latter left `BOOTEND` clear. Before publishing the patch, validate the image and required members before reset, then discard provisional state if a module, boot callback, or worker fails. [PS2SDK issue #694](https://github.com/ps2dev/ps2sdk/issues/694) documents a separate image-open failure during reboot; the native reproductions establish the cleanup needed here.

The same review extended the healthy native run past the first init packet. It then stalled on disc `CDVDFSV` Init, SID `0x80000592`, function `0`, while waiting on semaphore `20` at EE `0x00214158`. The cause of that later stall was not verified. Evidence: `reboot-pilot/sif-handoff-id3/id3-clean-review-81d8b89a.stderr.log` and `release-check-81d8b89a/`.

The archived native trace shows that the bind succeeded: the client used the disc server descriptor `0x00046850` and request buffer `0x00047850` when it sent the 64-byte CALL. The corresponding bridge source answers BIND from the registered server table, but its raw CALL branch handles only cold-boot providers and returns before dispatch for the disc server. That branch is inferred from the source; the log does not trace the return itself. [PS2SDK's RPC implementation](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/sifcmd/src/sifrpc.c) queues the call by its registered descriptor, invokes the guest handler, and sends the result with `RPC_END` for `rmode=1`. Native acceptance is the real disc handler running, its reference-matching payload arriving, and the main thread resuming.

The source review identified a safe execution boundary for this call: capture the command and its already-transferred input after DMA, then execute at an IOP cycle boundary using the existing guest executor and the registration's GP and priority. Match the live descriptor and its request buffer, and guard the drain against reentry during guest waits. The existing SID-based host wrapper is not a wire completion path. For the verified synchronous call, copy any non-null guest result to EE before issuing a fresh SIF0 completion that echoes the client and request identity. A focused test should verify that the handler does not run inside `SetDma`, then observes one execution, `{1, 0x219, 0x219, 0}` before `RPC_END`, and semaphore `20` waking the main thread. This is a design checkpoint; the deferred call and completion remain untested.

### Reference calls after BOOTEND

A PCSX2 replay of the reference checkpoint naturally reached the wait-loop fall-through at `0x0022FAC8`. The title cleared EE word `0x00288FD8`, rebuilt SIFCMD/RPC, and sent command `0x80000002` with option `0` (20 bytes) and option `1` (16 bytes). It then attempted the Heap bind twice (SID `0x80000003`, command `0x80000009`, 64-byte packet).

A separate replay confirmed the post-reboot 24-byte `SET_SREG(0, 1)` reply `{0x18, 0, 0x80000001, 0, 0, 1}`. Disc SIFCMD's option-1 handler sets event bit `0x800`; it does not send the reply. Disc CDVDFSV's `InitRpc` call sends it before waiting on that bit. The IOP rearmed SIF1 for option 1 before dispatch, and the EE rearmed SIF0 before its handler stored `1` at `0x0036BB00`. The first Heap bind completed with a null server pointer, so the title retried. Evidence: `post-bootend-pass/second-init-replay/trace.md`.

The next two completed calls were disc `CDVDFSV` Init (SID `0x80000592`, function `0`, 4-byte request and 16-byte reply) and GetDiskType (SID `0x80000593`, function `3`, no request data and a 4-byte reply). Both ran before any observed EE LOADFILE call. A second replay captured the replies at EE `0x0028B8C0`: Init returned four little-endian words `{1, 0x219, 0x219, 0}`, unlike the cold-boot reply `{1, 0, 0, 0}`. GetDiskType returned `0x14` in both phases. Both post-reboot binds had nonzero disc server descriptors and null callback buffers. The replay stopped at the second reply; the first module path was not captured.

Local evidence: `post-bootend-pass/trace.md` and `post-bootend-pass/disc-rpc-replay/` under the PCSX2 scratch root.

### Verified reboot patch

Apply [`ps2recomp-iop-reboot.patch`](../patches/ps2recomp-iop-reboot.patch) after the nine prerequisite patches on the pinned PS2Recomp source. The runtime validates the mounted image and required module ranges before resetting. The patch covers the verified disc boot plan and does not implement a general UDNL loader.

The rebuilt Windows runner matched the reference's three readiness transitions and accepted the first option-0 packet once. The focused suite passed **14/14**. A missing image preserved the cold providers, mailbox, flags, and IOP RAM. Separate injected late failures in the EESYNC module, a deferred callback, and the SIFCMD worker all ended with no ready flags, mailbox, modules, or RPC servers left over. None accepted an init packet. Evidence and test commands are in `reboot-pilot/sif-handoff-id3/fail-closed/` under the native scratch root.

The next acceptance check is the real disc `CDVDFSV` CALL and completion. The title menu has not rendered.

### Deferred disc RPC pilot

The native scratch runner executed the original `CDVDFSV` Init handler, woke the main thread on semaphore `20`, and left `0x00214158`. Its reply was `{1, 0x219, 0x226, 0}`; the reference returned `{1, 0x219, 0x219, 0}`. The trace identifies the differing word: the handler's `cdvdman:50` call with argument `-9` went through the existing high-level import and returned `0x226`. Native startup completed GetDiskType afterward and reached another bind (`0x80000001`, semaphore `24`). Its service identity requires checking against the title's actual request path.

The initial focused suite passed **15/15** and the new test failed on the reboot-only baseline. It verifies deferred execution, single dispatch, payload visibility before SIF0 completion, and reset discard. Evidence: `reboot-pilot/sif-handoff-id3/disc-rpc-id3/native-import-proof.stderr.log:213–231`.

### Verified disc RPC patch

Apply [`ps2recomp-iop-disc-rpc.patch`](../patches/ps2recomp-iop-disc-rpc.patch) after the reboot patch. With a compatible disc provider registered, the runtime calls the original `sceCdSC(-9)` export, which returns the version from the module's IRX ID. The cold HLE fallback remains `0x0226`. With the fix, the Windows game received `{1, 0x219, 0x219, 0}`, woke semaphore `20`, and received `0x14` from GetDiskType. The focused suite passed **16/16**; the provider regression failed on the prior candidate.

The packaged runner stops at FILEIO bind (SID `0x80000001`). A separate scratch probe allowed the bind and open RPC, but the caller still waited on semaphore `28`. That probe is not part of the patch and did not reach LOADFILE. Evidence: `disc-rpc-id3/provider-fileio-traced.stderr.log` under the SIF handoff scratch directory.

### Reference path from FILEIO to the first loose module

The scratch FILEIO trace distinguishes two waits: the disc open handler returned a result pointer and `RPC_END` woke semaphore `29`, but the outer caller still waited on semaphore `28` at EE `0x002151B8`. Neither the open result value nor the missing outer notification was verified in that run.

The PS2 reference completed FILEIO's version query (`2420`), opened and read `cdrom0:\IOPCONF.CNF;1`, then opened and closed `cdrom0:\MODULES\SIO2MAN.IRX;1` to check the file. The subsequent LOADFILE service (SID `0x80000006`) reported version `2420` and loaded `SIO2MAN.IRX` with function `0`: a 512-byte request with zero argument bytes, and an 8-byte reply containing module ID `25` and start result `0`. The live IOP module list confirmed `sio2man` was resident. The native test should confirm successful registration; the reference module ID is evidence, not a fixed requirement. Evidence: `post-bootend-pass/first-loadfile-pass/trace.md` under the PCSX2 scratch root.

The native follow-up separated RPC acknowledgment from file completion. FILEIO's actual open result was `-19` (unknown device), delivered later by its worker via SIF command `0x80000011`. The bridge copied the result payload but used its host handler table. A scratch reroute to the EE SIF0 mailbox reached the title's handler at `0x00214820` and woke semaphore `28`; the title then retried the failed open. Separately, routing `cdrom` registration to the original IOMAN let the request reach original CDVDMAN, where it polled N-READY at `0xBF402005` from IOP `0x0002A1DC` and read zero. These scratch experiments did not produce a successful open. Evidence: `disc-rpc-id3/{fileio-completion-run,fileio-mailbox-run,fileio-ioman-run}/stderr.log`.

The PCSX2 replay confirmed the same two-stage open protocol. `RPC_END` delivered acknowledgment `1`; a subsequent `0x80000011` delivered the actual handle `2`. The title's handler at `0x00214820` copied the result before signaling the outer semaphore. The wrapper stored the IOP handle in its descriptor table and returned descriptor `0` to the title. The reference used semaphores `15` and `14`, corresponding to native waits `29` and `28`; neither pair is a protocol constant. Evidence: `post-bootend-pass/fileio-open-identity2/`.

[PS2Tek](https://israpps.github.io/ps2tek/PS2/IOP/CDVD/IO_Ports.html) documents N-READY bit 6 as ready and bit 7 as busy; [PCSX2](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/CDVD/CDVD.cpp#L1704-L1706) returns device state for that read. A PCSX2 replay hit the matching CDVDMAN instruction at IOP `0x0002190C` (module offset `+0x2DC`). The register returned `0x4C`, which passed `(N_READY & 0xC0) == 0x40`. No new N-command or parameter writes occurred between the EE open call and this poll. Afterward the driver wrote the 11 parameter bytes `10 00 00 00 01 00 00 00 10 83 00` to `0xBF402005`, then command `0x08` to `0xBF402004`. The replay stopped at the command write; transfer and completion were not traced. Evidence: `post-bootend-pass/fileio-open-identity2/nready-*.png`.

Apply [`ps2recomp-iop-cdvd-nready.patch`](../patches/ps2recomp-iop-cdvd-nready.patch) after the disc RPC patch. Both N-READY byte aliases now report the reset idle value `0x4C`, separately from SREADY. The focused regression failed before the fix; all five Windows IOP suites passed afterward. In the isolated FILEIO/IOMAN probe, CDVDMAN cleared the ready poll but reported `open fail name \IOPCONF.CNF;1` before writing any normal-command parameters. Evidence: `%LOCALAPPDATA%\Temp\opencode\ps2-cdvd-nready-id3\probe-stop.stderr.log:281–293`. This patch covers reset readback only; normal-command execution, busy timing, and successful open remain unverified.

### Verified FILEIO transport

Apply [`ps2recomp-iop-fileio.patch`](../patches/ps2recomp-iop-fileio.patch) after the disc RPC patch. It binds to the registered disc FILEIO server and delivers the worker's separate result through the negotiated EE mailbox. The Windows runner received version `2420` and immediate acknowledgment `1`; the worker then delivered the actual result `-19` once via `0x80000011`. The title copied that result, woke its outer waiter, and retried the open. All five IOP suites and 16 EE SIF checks passed, and the new transport regression failed on the baseline. Evidence: `disc-rpc-id3/fileio-transport/native-assertions.log`. This verifies notification delivery; disc file access remains blocked.

Apply [`ps2recomp-iop-cdvd-type.patch`](../patches/ps2recomp-iop-cdvd-type.patch) after N-READY. The original driver read `0x00` from TYPE (`0xBF40200F`) before the patch and `0x14` afterward at IOP `0x0002FCA4`. The hardware register now uses the same image handle as sector reads and reports no disc if the image cannot be opened. The mounted-image path supports the verified PS2 DVD case. All five Windows IOP suites passed (with a scratch-only shim for the pre-existing `localtime_r` test call). The patched probe passed the disc-type check and entered more driver code, but still returned an open error before any normal-command write. Evidence: `type-baseline.stderr.log` and `type-fixed.stderr.log` under `%LOCALAPPDATA%\Temp\opencode\ps2-cdvd-type-id3`.

### First DVD read on the PS2 reference

The first `NCMD 0x08` for the `IOPCONF.CNF` open reads one sector at LBA `16`. The reference arms DMA3 before issuing the command (`MADR=0x0002E310`, `BCR=0x002B000C`, `CHCR=0x41000200`). DMA delivers a 2,064-byte DVD frame. With the frame already in IOP RAM, CDVDMAN reads `I_STAT=0x01` and `N_READY=0x4C`, acknowledges `I_STAT` by writing `0x01`, and signals the read event. It copies 2,048 bytes beginning at frame offset `12`, then successfully checks the primary volume descriptor's `CD001` signature.

[PS2Tek](https://israpps.github.io/ps2tek/PS2/IOP/CDVD/NCMD.html) documents the framing, while [the pinned PCSX2 implementation](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/CDVD/CDVD.cpp#L1374-L1416) completes the transfer and restores ready status. The guest trace establishes payload visibility and acknowledgment order but does not independently time both interrupt assertions. Reference evidence: `post-bootend-pass/first-ncmd08-identity2/` under the PCSX2 scratch root.

The isolated [`ps2recomp-iop-cdvd-dma.patch`](../patches/ps2recomp-iop-cdvd-dma.patch) implements the observed single-sector layer-0 read with DMA3 armed before the command. The focused regression failed before the patch and passed afterward; all five IOP suites passed. The registered IRQ2 handler observed the payload, completed DMA registers, ready state, and `I_STAT=0x01` before acknowledging it. The local ISO probe matched LBAs 16 and 17 at different destinations, and the LBA 16 payload matched the reference SHA-256 `271c58029e8d137729333f8407d1d9033008d5e40bca30ad754160b126dce630`. Title execution of this path, DMA interrupt-controller behavior, and hardware timing remain unverified.

### Disc driver's media-mode gate

After the TYPE fix, the native original `sceCdRV` still returned zero before issuing NCMD: at IOP `0x0002ED84` its mode gate rejected `0`. The original module accepts mode `2` or `0xFF`. A PCSX2 replay observed that post-reboot CDVDFSV SCMD `0x22` sent mode `2` to the disc `sceCdMmode` export (ordinal 75). The export stored `2` at its guest mode word and returned `1`, and the later read passed the gate. The pinned native high-level import writes a separate host field. Native evidence: `ps2-cdvd-post-type-id3/read-gate.stderr.log`; reference evidence: `post-bootend-pass/mmode-gate-identity2/trace.md`.

The initial media-mode probe never issued post-reboot SCMD `0x22`: GetDiskType woke its waiter, but `sceSifCheckStatRpc` still reported `rec_id=0x00010005` as active. The preflight returned zero at EE `0x0021E5E8` and skipped the command. Evidence: `ps2-cdvd-mmode-id3/mmode-checkstat.stderr.log:263–291,359–372` under the approved scratch root.

[Pinned PS2SDK's EE RPC code](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/ee/kernel/src/sifrpc.c#L291-L309) frees the client's request packet in the completion handler. Its [packet-free routine](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/ee/kernel/src/sifrpc.c#L29-L37) clears the RPC ID and allocation bit; [`sceSifCheckStatRpc`](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/ee/kernel/src/sifrpc.c#L676-L691) checks both. Use that as a lead: capture which packet the exact retail handler releases before changing the native bridge.

The retail reference confirmed the order. After signaling the GetDiskType semaphore, the EE handler freed the client's active packet (`0x20368040` in the replay): `0x002139E4` zeroed the packet ID at `+0x18`, `0x002139F0` cleared allocation bit 0 at `+0x10` (`0x5 → 0x4`), and `0x00213B04` nulled the client packet pointer. The media-mode preflight then returned `1` and proceeded. Evidence: `post-bootend-pass/rpc-release-identity2-104503/` under the PCSX2 scratch root.

### Verified RPC packet release and media-mode patches

The native scheduler switched to the GetDiskType waiter at `0x002139D8`, before any of the three guest cleanup stores. [`ps2recomp-iop-rpc-packet-release.patch`](../patches/ps2recomp-iop-rpc-packet-release.patch) defers thread preemption until the EE interrupt handler returns, including across generated function boundaries. The scheduler regression failed on the baseline (48/49) and passed with the fix (49/49).

[`ps2recomp-iop-cdvd-mmode.patch`](../patches/ps2recomp-iop-cdvd-mmode.patch) routes ordinal `75` to the compatible original export and retains the host fallback. Its focused regression covers both paths. In the instrumented Windows x64 replay using the local ISO, CPU GS backend, and isolated cards, the client pointer cleared before preflight and both post-reboot SCMD `0x22` calls reached original `sceCdMmode(2)` and returned `1`. With the scratch IOMAN routing in place, CDVDMAN passed its `2 == 2` mode check and the probe stopped at the first `NCMD 0x08` write during `IOPCONF.CNF` open. That routing is still required for the runner to reach the read. Evidence: `ps2-rpc-release-id3/combined-live.stderr.log:273–350,408–440`. All five IOP suites passed on a freshly patched upstream source build with the scratch Windows clock test shim.

On a fresh pinned GitHub source archive, the verified order after disc RPC is N-READY, FILEIO, TYPE, DVD DMA, RPC packet release, then media mode. Apply the DVD DMA patch with `git apply --ignore-space-change` because its context has mixed line endings; the other patches apply normally.

### Verified native DVD read and FILEIO open

**Source and regression.** The [PS2Dev discussion of `AddDrv`](https://forums.ps2dev.org/viewtopic.php?t=11500) identifies it as an IOMAN export. In pinned PS2SDK, [`io_AddDrv`](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/ioman/src/ioman.c#L154-L181) registers the device in the table used by [`io_open`](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/ioman/src/ioman.c#L312-L341). The native trace found CDVDMAN registering `cdrom` through `ioman:20` and FILEIO opening through `ioman:4`. Registration was intercepted in host IOMAN, leaving the guest IOMAN used by FILEIO without the device. Apply [`ps2recomp-iop-disc-ioman.patch`](../patches/ps2recomp-iop-disc-ioman.patch) after media mode. It preserves cold-boot behavior and lets a compatible disc IOMAN handle its own registration. The focused dispatch test failed before the fix and all five IOP suites passed afterward.

**Runtime observed.** A Windows x64 relink with the patched IOP library, the existing EE translation, CPU GS backend and isolated cards reproduced the diagnostic replay. CDVDMAN consumed LBA 16 through DMA3, acknowledged `I_STAT=0x01`, signaled the read event and accepted `CD001`. Both the DMA frame's payload and the guest copy matched the reference SHA-256 above. The title advanced past `IOPCONF.CNF` open and sent FILEIO seek (`fn=4`, 28-byte input, 4-byte acknowledgment); the numeric open handle was not captured. The first divergence is the wait for seek's `RPC_END`, on semaphore 34 at EE `0x00214158`. Neither read/close nor LOADFILE was reached. Evidence: `ps2-pristine-stack-6f53a119/packaged-ioman.stderr.log:344–356,413–422` and `packaged-ioman.summary.log`, with the initial replay in `ps2-rpc-dma-live-id3-c6dc0cd/native-dvd.assertions.log`.

**Seek blocker.** Does the disc FILEIO worker enter a guest mailbox wait that the host IOP scheduler cannot see? The reference completes the same blocking seek and returns from `CallRpc` at EE `0x00215568` (`first-loadfile-pass/22-fileio-next.png` and `23-seek-return.png`). The native probe verified the exact 28-byte DMA and enqueued fn `4` for FILEIO handler `0x0005417C` at priority `96`. The bridge found a ready IOP thread with an unfinished interrupt-disabled slice; the EE mailbox was free, with no replies queued. The call never entered the handler. The preceding FILEIO worker repeatedly called `ReceiveMbx` and `FreeSysMemory(NULL)`. The [pinned PS2SDK `ReceiveMbx`](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/threadman/src/thmsgbx.c#L157-L207) puts the current thread in a wait state on an empty mailbox, then [`thread_leave` invokes syscall `0x20`](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/threadman/src/thcommon.c#L145-L160). Evidence: `ps2-pristine-stack-6f53a119/seek-gate.stderr.log:421–425` and `ps2-rpc-dma-live-id3-c6dc0cd/native-dvd.stderr.log:583–611`.

The native worker probe observed FILEIO thread `9` (entry `0x00053E9C`, priority `96`) execute `syscall` with `$v0=0x20` at IOP `0x00013078`, interrupt control `0`, and message-result pointer `0x0005DCD8`. The CPU vectored through `0x80000080`, but the host scheduler kept the worker ready and interrupt-disabled; its later slices returned to the same syscall. Keep the physical CALL gate intact. A useful next regression must prove that an empty mailbox blocks the worker, restores runnable scheduling, and resumes it with the sent message, then replay seek through both `RPC_END` and `0x80000011`. Evidence: `ps2-pristine-stack-6f53a119/seek-worker.stderr.log:412–440`.

### Verified FILEIO mailbox wait

Apply [`ps2recomp-iop-fileio-mailbox.patch`](../patches/ps2recomp-iop-fileio-mailbox.patch) after disc IOMAN. It handles the FILEIO mailbox imports in the same scheduler that owns the worker. An empty receive leaves its output untouched and lets another thread run. A send writes the message pointer before making the receiver ready. The focused IRX regression failed on the baseline; all five Windows x64 IOP suites passed with the patch.

With the existing EE translation, CPU GS backend and isolated cards, the Windows replay completed both seeks and issued FILEIO read (`fn=2`). The EE advanced through the read's `RPC_END` to its worker-result wait (`0x00215834`, semaphore 37), and CDVDMAN transferred and acknowledged the requested LBA `0x894`. The read result, file close and LOADFILE were not observed. Evidence: `ps2-mailbox-native-6f53a119/mailbox-live.stderr.log:419–474`, `clean-red.tests.log`, and `clean-green.tests.log`.

### Verified FILEIO read completion

The retail read worker sends CID `0x80000011` with a 16-byte command and 164 bytes of extra data, distinct from the 32-byte open/seek status. The result includes a signed byte count and head/tail alignment fixups; the aligned middle travels separately. The [pinned SIFCMD source](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/sifcmd/src/sifcmd.c#L219-L235) sends extra data before the command. Retail evidence: `smflag-pass/FILEIO.asm:616–654` and `smflag-pass/SIFCMD.asm:270–297`. The native worker retried the 164-byte send because the bridge rejected it (`ps2-mailbox-native-6f53a119/read-probe.stderr.log:481–486`).

Apply [`ps2recomp-iop-fileio-read-result.patch`](../patches/ps2recomp-iop-fileio-read-result.patch) after the mailbox patch. It queues both observed result sizes and writes exactly the header's declared payload before interrupting the EE. The new 164-byte regression failed on the baseline; both sizes and all five IOP suites passed with the fix. The Windows x64 replay passed the `IOPCONF.CNF` read and close and the subsequent open/close check of `SIO2MAN.IRX`. It then waited on LOADFILE bind for SID `0x80000006` at EE `0x00213EB0`. Evidence: `ps2-mailbox-native-6f53a119/read-fixed.stderr.log:444–485,576–582`. The exact bytes in the EE read buffer and module startup have not yet been compared.

### Verified LOADFILE bind and reply

The retail LOADFILE thread registers SID `0x80000006` through `sceSifRegisterRpc`, matching [pinned PS2SDK](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/loadfile/src/loadfile.c#L307-L323). Pinned [SIF RPC bind handling](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/sifcmd/src/sifrpc.c#L288-L315) returns the registered server. The native probe found descriptor `0x00028B58`, handler `0x00027210`, and buffer `0x00028BA0` already registered at bind time; the bridge did not admit the SID. Apply [`ps2recomp-iop-disc-loadfile-bind.patch`](../patches/ps2recomp-iop-disc-loadfile-bind.patch) after the FILEIO read result patch. The BIND regression failed before the fix and all five Windows IOP suites passed afterward.

With isolated cards and the existing EE translation, the title verified version `2420` and submitted fn `0`, 512 bytes in and 8 out, for `cdrom0:\MODULES\SIO2MAN.IRX;1`. LOADFILE returned module ID `4`, start result `0`, and the EE progressed. A probe also captured all 160 bytes of `IOPCONF.CNF` in EE RAM before close; SHA-256 `5554341bd7b243f819433edc2670f5c9d8beb488b9e2690324b8a699a17aad05` matched the ISO member.

The module's four-sector DVD command (LBA `0x393CA`, DMA3 `BCR=0x00AC000C`, `CHCR=0x41000200`) fell outside the one-sector implementation: `N_READY=0x4D`, no completion interrupt and unchanged DMA registers. The RPC reply alone does not establish that the original IRX bytes loaded or that its exports registered. The run later waited for another FILEIO open result. Evidence: `ps2-mailbox-native-6f53a119/{loadfile-probe,bind-fixed,milestone-content}.stderr.log`, and `disc-milestone-content/iopconf-ee.bin`.

### Verified four-sector DVD transfer

The [PS2Dev CDVDMAN discussion](https://forums.ps2dev.org/viewtopic.php?t=718) points to the SDK's CDVD exports. Pinned PCSX2 [frames each sector separately](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/CDVD/CDVD.cpp#L1126-L1209) and [completes the command after its last sector](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/CDVD/CDVD.cpp#L1368-L1440). Apply [`ps2recomp-iop-cdvd-multi-sector.patch`](../patches/ps2recomp-iop-cdvd-multi-sector.patch) after LOADFILE bind. It extends the existing synchronous transfer to layer-0 reads with DMA3 already armed for the whole command. The focused four-frame regression failed before the fix; all five Windows IOP suites passed afterward. Per-sector timing, DMA-controller IRQ parity and DMA rearming remain open.

The Windows replay captured frame IDs `20 06 93 CA` through `20 06 93 CD` with all 8,192 payload bytes matching the ISO. The transfer finished with `MADR=0x00038C20`, `BCR=0x0000000C`, `CHCR=0x40000200`, `N_READY=0x4C`, and `I_STAT=0x01`. The payload begins with the original 6,553-byte `SIO2MAN.IRX` (SHA-256 `d02dd7bcf83a802c388b6ce1fdd447b4d5c29dcc7ba11000ccd66f8f14714fd6`). LOADFILE now returns `-201` and the title retries. The `sio2man` export did not register. Next, trace the IOMAN result and buffer MODLOAD actually receives, then locate the first error return; the DMA capture does not establish what the loader consumed. Evidence: `ps2-mailbox-native-6f53a119/multi-proof.stderr.log:592–623` and `disc-multi-proof/first-module-dma.bin`.

The follow-up captured all 6,553 bytes at MODLOAD's actual `ProbeExecutableObject` input (`0x00061D40`); the hash matches the ISO member above. The native runtime leaves `loadcore:22` unhandled at `0x0001F338` and returns zero. At MODLOAD return PC `0x0001E8C0`, the retail caller accepts types `1`, `3` and `4`; for zero it stores `-201` at `0x0001E8E4`. The [pinned PS2SDK probe](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/loadcore/src/loadcore.c#L1139-L1195) returns the executable type and fills `FileInfo`. The next fix must supply both from the validated IRX; a positive return alone does not let MODLOAD load and start the module. Evidence: `ps2-mailbox-native-6f53a119/loadcore-proof.stderr.log:627–640`, `disc-loadcore-proof/sio2man-at-probe.bin`, and the exact MODLOAD ELF from `IOPRP242.IMG+0x127C0`.

Retail MODLOAD allocates `FileInfo.MemSize + 0x30`, sets `FileInfo.text_start` to the allocation plus `0x30`, then calls `loadcore:23` at `0x0001DB48`. The relocatable SIO2MAN object has `FileInfo` words `{4, 0x634, 0x8F80, 0, 0xF10, 0x80, 0x30, 0xFC0, 0xF80}` in [SDK field order](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/loadcore/include/loadcore.h#L56-L66). A successful start must execute `text+0x634` and register `sio2man` version `0x0203` before LOADFILE returns success. Static evidence: matching retail IRX and MODLOAD from `IOPRP242.IMG`. As a baseline, all 22 patches applied to a fresh upstream archive, all five Windows x64 IOP suites passed, and a relink reproduced the zero probe result with all nine words unchanged (`ps2-loadcore-coordinator-0daa3fb/clean-baseline/stderr.log:627–640`).

### Verified LOADCORE object probe

Apply [`ps2recomp-iop-loadcore-probe.patch`](../patches/ps2recomp-iop-loadcore-probe.patch) after multi-sector DVD DMA. It implements `loadcore:22` for ELF/IRX, validating the image and writing the nine-word `FileInfo` on success. Its focused regression failed before the patch; all five Windows IOP suites passed on the freshly patched upstream source.

An instrumented Windows relink with the existing EE translation, CPU GS backend and isolated cards returned type `4` with all nine expected SIO2MAN words at `0x0001E8C0`. MODLOAD then reached `loadcore:23` (`LoadExecutableObject`) at `0x0001F340`, which is still unhandled. LOADFILE reported `{0, 0}` and the title continued to PADMAN and MCMAN, but no `sio2man` registration was observed. The next check is relocation into the address allocated by MODLOAD, followed by a real module entry and export registration. Evidence: `ps2-loadcore-coordinator-0daa3fb/candidate/stderr.log:592–632,702–904`.

### Verified LOADCORE IRX placement

Apply [`ps2recomp-iop-loadcore-placement.patch`](../patches/ps2recomp-iop-loadcore-placement.patch) after the object probe. `loadcore:23` now copies, zero-fills and relocates the IRX in MODLOAD's allocation, rebases `FileInfo`, and populates the `ModuleInfo` prefix. This follows [pinned PS2SDK](https://github.com/ps2dev/ps2sdk/blob/f59ffda0353e847c113978693cf4bce13bf6c22b/iop/system/loadcore/src/loadcore.c#L1202-L1243); the patch stages the segment so an invalid relocation leaves caller RAM unchanged. The focused regression covers the caller address, metadata, a relocated pointer, BSS, and rejection without writes. All five Windows IOP suites passed.

In the Windows relink with CPU GS and isolated cards, original SIO2MAN startup registered `sio2man` version `0x0203` with 63 exports at IOP `0x00064340`. LOADFILE reported start result `0`, but the module ID was still `0`. The native `loadcore:16` stub does not publish the resident module record. Later module requests advanced, and their replies also used ID zero. Evidence: `ps2-loadcore-coordinator-0daa3fb/placement/stderr.log:627–632,778–907` and `placement-final-tests.log`.

### Verified RX sound service bind

Retail `RXSNDDRV.IRX` calls `sceSifRegisterRpc` with SID `0xD000` at text offset `+0xBE0`; its handler is at `+0xC00`. The native driver registered descriptor `0x0005D8E0`, handler `0x000C8990` and buffer `0x000D63E4`. The physical BIND allowlist omitted the SID even with that registration present.

Apply [`ps2recomp-iop-rx-sound-bind.patch`](../patches/ps2recomp-iop-rx-sound-bind.patch) after LOADCORE placement. The regression now checks that an unregistered RX service returns a null descriptor and a registered service binds. All five Windows IOP suites passed. In the existing instrumented Windows replay with isolated cards, the EE received the BIND reply and sent its first 64-byte payload to the original driver buffer. No sound RPC completion or audible output was observed. Evidence: `ps2-loadcore-coordinator-0daa3fb/{sound-baseline,sound-candidate}/stderr.log` and `sound-tests.log`.

### Verified polled RPC completion and module registration

After the RX sound bind patch, apply
[`ps2recomp-iop-rpc-polled-completion.patch`](../patches/ps2recomp-iop-rpc-polled-completion.patch)
and then
[`ps2recomp-iop-loadcore-registration.patch`](../patches/ps2recomp-iop-loadcore-registration.patch).
The first returns a freed request packet for `rmode=0`, and interrupt-driven calls
retain RPC_END. The second publishes LOADCORE's module records and ID counter.
Clean-build after the registration patch because it changes the IOP object layout.
All five IOP suites passed. A native replay observed original module IDs 15–20
and all four polled sound completions. Local evidence
`ps2-loadcore-coordinator-0daa3fb/codex-rx-consumption-20261213/stderr.log:1293–1312`.

### Verified startup path to the first native splash

Apply [the cooked DMA3 read patch](../patches/ps2recomp-iop-cdvd-cooked-read.patch)
and then [the original startup services patch](../patches/ps2recomp-iop-original-startup-services.patch)
after the two IOP prerequisites above. On the EE side, apply
[the boot-priority patch](../patches/ps2recomp-ee-main-thread-boot-priority.patch)
after RPC packet release, then
[the alarm preemption patch](../patches/ps2recomp-ee-alarm-preemption.patch).
Add the [missing translation entry](../ee-entry-seeds.csv) to the function map.

The clean IOP build passed all five suites. A Windows x64 replay with the generated
thunk reached the visible Sony splash at 640×448 using the CPU GS backend. Colored
blocks appeared below the splash text. The title menu is still unverified.
Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-rx-original-services-visible-20261213-02`.

### Verified VIF1 framing restores the title overlay

Apply [the VIF1 DIRECT framing patch](../patches/ps2recomp-vif1-direct-framing.patch)
to the pinned PS2Recomp source. VIF1 DMA chains with tag transfer enabled now
decode DIRECT and DIRECTHL before forwarding pending GIF IMAGE bytes. A
partial DIRECT resumes across DMA submissions, and VIF1 reset clears it.

Configure [the VIF1 test project](../tests/vif1-upload/CMakeLists.txt) with
`-DPS2RECOMP_SOURCE=<patched source tree>`, build Release, and run CTest.
The new regression covers exact image bytes, the following draw and MARK,
split DIRECTHL, reset, and the legacy raw continuation path.

The native Windows x64 CPU GS replay restored the title logo, Start prompt,
and copyright. Both sampled fields matched all nine PCSX2 image-upload
hashes, including the missing 24,576-byte group. The lower half of the
native frame duplicated the lake background. Field composition and
controller progression remain open.
Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-vif-production-20261213`.

### Verified CPU GS interlaced title scanout

Apply [the GS scanout patch](../patches/ps2recomp-gs-interlaced-frame-scanout.patch)
to the pinned source. Interlaced frame mode reads half the output height
from GS memory and expands those rows to the configured presentation size.
Progressive and interlaced field modes retain their full source height.

The native CPU GS replay presented all four sampled title fields at 640×448
with the logo and Start prompt and without the adjacent-buffer rows. The
Release GS test project passed both tests. The scanout test failed on the
pinned baseline at the first expected repeated row. The native replay used
one synchronous GS worker and isolated memory cards. Exact visual parity
and controller progression remain open.
Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-scanout-mode-20261213`.

### Verified short EE deadline waits

Apply [the short-deadline wait patch](../patches/ps2recomp-ee-short-deadline-wait.patch)
after the alarm-preemption patch. The scheduler yields with the event mutex
released when a runnable EE thread reaches a host pacing deadline within
two milliseconds. It checks for incoming events and stop requests between
yields and retains the scheduled guest cycle and event order.

The isolated Windows title replay used the same 640×448 CPU GS renderer and
default async settings as the earlier benchmark. Across fields 775–1050,
the median guest rate rose from 7.6 to 11.2 VBlanks/s on the Ryzen 7 7435HS
reference host, with a byte-identical title capture. Candidate samples in
that window ranged from 8.6 to 13.2 VBlanks/s. All 51 EE scheduler and five
IOP tests passed.
This change reduces one source of slowdown. Full-speed title progression and
playable input remain open.
Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-ee-precise-production-20261213`.

### Verified opt-in SIF DMA tracing

Apply [the SIF logging patch](../patches/ps2recomp-sif-dma-trace-opt-in.patch)
after the SIF transport patches. Trace-enabled builds emit the verbose
`sceSifSetDma` call and descriptor lines only when `PS2X_SIF_DMA_TRACE`
is set. Leave it unset for normal play and performance measurements.

In a serial A/B using the same native executable, the median title rate
over guest fields 825–1177 rose from 12.95 to 22.05 VBlanks/s with tracing
disabled. Median audio production rose from 10,364 to 17,640.5 stereo
frames/s. The title capture and the common prefix of 1,187,840 frames
of generated PCM matched byte for byte. The 48 kHz host stream still
underruns below full guest speed.
Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-sif-quiet-20261213`.

### Verified queued GS FINISH

Apply [the GS FINISH patch](../patches/ps2recomp-gs-queued-finish.patch)
to the pinned runtime. The async CPU GS backend completes FINISH in command
order and publishes the CSR bit after pending raster work completes.
Synchronous backends complete the command before returning.

On the Ryzen 7 7435HS Windows 11 host with CPU GS, OpenGL presentation and
640×448 output, queueing FINISH raised median guest throughput from 22.65
to 36.05 VBlanks/s in replay windows ending at fields 900–1250. Matching
scanout fields 750–752 had identical registers, RGBA and VRAM. The GIF
capture and 1,261,568 common stereo PCM frames also matched. Median PCM
production rose from 18,111 to 28,869 stereo frames/s. Host audio still
underruns at 48 kHz. Three GS and five IOP tests passed.

Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-gs-finish-queue-20261213`.

### Verified texture wrap bounds

Apply [the texture bounds patch](../patches/ps2recomp-gs-texture-wrap-bounds.patch)
to the pinned runtime. Raster batching and texture snapshots now use the same
coordinate bounds as the GS sampler. In the captured title draw, region clamp
limits texture reads to VRAM pages 235–310. The previous estimate wrapped
through the depth buffer and sent those draws down the standalone path.

On the Ryzen 7 7435HS Windows 11 host with CPU GS, OpenGL presentation and
640×448 output, a serial same-executable A/B increased median guest throughput
from 34.8 to 48.1 VBlanks/s across title windows ending at fields 900–1550.
Median PCM production increased from 27,854 to 38,446 stereo frames/s. The
exact-patch replay matched scanout fields 750 and 752, captured GIF traffic,
and the common 1,683,968 stereo PCM frames of the queued-FINISH baseline.
Host playback at 48 kHz still underruns. Three GS tests, a focused address
coverage check with 75,264 samples, and five IOP tests passed.

Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-gs-texture-bounds-final-20261213`.

### Verified CT32 upload batching

Apply [the CT32 upload patch](../patches/ps2recomp-gs-ct32-upload.patch).
CT32 uploads with no live texture-cache page use the existing swizzled
writer and advance transfer state once per chunk. The per-pixel path
handles live cached pages and partial pixels carried from a prior chunk.

On the same Ryzen 7 7435HS Windows 11 host with CPU GS and OpenGL
presentation at 640×448, a serial same-executable A/B at title fields
900–1550 raised median guest throughput from 44.3 to 47.6 VBlanks/s
and PCM production from 35,464 to 37,871 stereo frames/s. The exact patch
matched fields 750 and 753 in RGBA, VRAM and display registers, as well
as the GIF capture and 1,636,864 common PCM frames from the preceding
release replay. The 48 kHz host stream still underruns. Four GS tests
and five IOP suites passed.

Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-gs-ct32-upload-final-20261213`.

### Verified GIF FIFO status cleanup

Apply [the GIF FIFO pending patch](../patches/ps2recomp-gif-fifo-pending.patch)
after the VIF1 DIRECT framing patch. Guest writes and DMA publication mark
the FIFO count for cleanup. The next positive-cycle EE checkpoint clears
the count after IPU service, preserving DMA re-entry order.

A serial title A/B on the Ryzen 7 7435HS Windows 11 host with CPU GS
and OpenGL presentation at 640×448 improved median guest throughput from
47.2 to 51.0 VBlanks/s. PCM production rose from 37,650 to 40,834 stereo
frames/s across windows ending at fields 900–1550. The exact patch replay
matched release field 750 in display registers, RGBA and VRAM. The title
GIF capture and 1,636,864 common PCM frames matched. Host audio still
underruns. The VIF/GIF suite passed three tests and IOP passed five.

Local replay `ps2-loadcore-coordinator-0daa3fb/coordinator-title-gif-status-final-20261213`.

### Verified VU pipeline retirement

Apply the [VU cycle-boundary patch](../patches/ps2recomp-vu-cycle-boundary-retirement.patch)
from the pinned PS2Recomp source root. The interpreter commits ready pipeline
writes when advancing a cycle, before XGKICK reads VU memory. Fresh execution
starts with empty pipelines. Resumed execution starts at a committed boundary.
The patch removes the second scan at the start of each instruction pair.

On the Ryzen 7 7435HS Windows 11 host with asynchronous CPU GS and OpenGL
presentation at 640×448, the median VIF1 DMA start store in the wooded-path
scene fell from 434.6 to 349.1 ms over 40 matched guest fields. All 508 sampled
VU1 call records retained the same entry and exit PCs, guest cycle counts,
and stop reasons. Display registers, RGBA, and VRAM matched at fields 750,
753, 2160, 2241, and 2251. All 91 focused VU tests passed on both builds.
The exact patch relink also passed all 91 tests. Its median was 338.9 ms
in the same field window, with matching display registers, RGBA, and VRAM
at captured fields 750, 753, 2160, and 2251.

Entry `0x0288` still hit the 65,536-cycle budget in 213 of the 508 sampled
calls. The next check is the counter feeding its `IBNE` at `0x0DE0`.
Local replay labels `coordinator-postfade-vu-cycles-20261213` and
`coordinator-postfade-vu-retire-20261213`.

### Verified VU register jump targets

Apply the [VU register jump patch](../patches/ps2recomp-vu-register-jump-target.patch)
from the pinned PS2Recomp source root. JR and JALR read the current VI
register value. Conditional branches retain their existing backup rule.
The focused test writes a new VI value in a branch delay slot and checks
the immediately following register jump, its delay slot, and JALR's link.
The original runtime failed this test. The patched VU suites passed 91/91.

In the wooded-path replay, the instruction at `0x0138` writes the address
used by the JR at `0x0170`. The original runtime dispatched to `0x0DA0`
and repeated the same countdown. The corrected target is `0x10C0`.
[PCSX2 register jump implementation](https://github.com/PCSX2/pcsx2/blob/v2.8.2/pcsx2/VUops.cpp#L1503-L1523)

On the same Windows host and graphics settings, 213 of 508 matched VU1
calls hit their cycle limit before the change. All 508 ended afterward.
Median VIF1 store time across fields 2241–2280 fell from 349.1 to 79.1 ms.
Fields 750, 753, and 2160 matched in GS registers, RGBA, and VRAM. At
field 2251, the corrected replay shows the character on the wooded path.
Post-fade reference parity and smooth audio remain unverified. Local replay
`coordinator-postfade-vu-live-jump-20261214`.

### Verified sparse VU integer register scans

Apply the [sparse VI mask patch](../patches/ps2recomp-vu-sparse-vi-masks.patch)
after the cycle-boundary and register-jump patches. It checks the integer
registers named by the decoded pair. VI0 remains excluded from readiness
and writeback tracking. The split-budget regression waits for both loaded
operands before issuing an integer add.

On the Ryzen 7 7435HS Windows 11 host with asynchronous CPU GS and OpenGL
at 640×448, two serial comparisons in opposite run order measured guest
progression over fields 2240–2280. The candidate ran at 10.35–10.52 fields/s
versus 9.16–9.28 on control. Host presentation stayed near 60 FPS on both.
Median VIF1 DMA store time fell from 82.0–82.8 ms to 71.1–71.2 ms.

The 508 VU call records and each pair's common scanouts matched. PCM matched
sample for sample, including over two million common stereo frames per pair.
Source production rose from 7.38–7.48 to 8.34–8.49 thousand stereo frames/s.
Both candidates still recorded 14 underrun starts and zero latency drops
over the 40-field interval. Playback remains below the 48 kHz demand.
The exact patch passed 92 VU checks and five IOP suites.
Local replay `coordinator-vu0530-matched-ab-20261214`.

### Verified VU operand normalization inlining

Apply the [operand normalization patch](../patches/ps2recomp-vu-inline-operand-normalization.patch)
after the previous VU patches. It moves the existing normalization into
the private VU header shared by the core, upper and lower interpreter
sources. The floating-point bit rules stay the same. The MSVC upper-op
object had 14 references to the out-of-line function before the patch and
zero afterward.

In two wooded-path comparisons on the Ryzen 7 7435HS Windows host with
asynchronous CPU GS and OpenGL at 640×448, median time for the 3,885-cycle
VU1 calls fell from 727 to 686 µs and from 742 to 676 µs. Guest progression
over fields 2240–2280 improved from 9.57 to 10.80 fields/s and from 10.07 to
10.41 fields/s. Host presentation stayed near 60 FPS. Each pair matched
the results of 508 VU calls and all common scanout captures.

Source PCM matched over 2,052,608 and 2,035,712 common stereo frames.
Production rose from 7,721 to 8,706 and from 8,118 to 8,393 stereo
frames/s. Both pairs recorded 14 underrun starts and zero latency drops
per matched interval. Playback still falls short of 48 kHz demand.
All 92 VU checks and five IOP suites passed.
Local replay `coordinator-vu0530-normalize-ab-20261214`.

#### Remaining VU performance work

Rotating samples of 249 calls ranked pair issue first and the retirement
sweep second. Only 12.1% of retirement sweeps in the additional 186-call
sample found no due entry. This bounds a global deadline guard on this
scene. A narrower occupancy mask can skip empty slots even when another
pipeline group has work. [Recomp-Domination deadline experiment](https://github.com/pedrohenrique505/Recomp-Domination/blob/main/docs/performance.md#L44-L48)

PCSX2 and Play! precompute dependency work in compiled blocks. The
Soulcalibur III port reports a larger gain from compiling VU microcode
and verifies timed state and PATH1 output. Evaluate that approach against
an interpreter replay of this game's resident microcode. Capture the
architectural state, cycles, VU memory and ordered PATH1 bytes before
considering a block compiler. [PCSX2 microVU](https://github.com/PCSX2/pcsx2/blob/v2.8.2/pcsx2/x86/microVU_Compile.inl#L649-L746) · [Play! VU blocks](https://github.com/jpd002/Play-/blob/master/Source/ee/VuBasicBlock.cpp#L606-L704) · [Soulcalibur III VU notes](https://github.com/TheBozos/SoulCaliburIII_Recomp/blob/main/RECOMP_NOTES.md)

### Verified VU vector write occupancy

Apply the [VF occupied-slot patch](../patches/ps2recomp-vu-vf-occupied-slots.patch)
after the preceding VU patches. The interpreter reconstructs a run-local
mask from the 16 vector write slots on entry or resume. It allocates the
lowest free slot and walks occupied slots in the existing retirement order.
The regression covers partial-lane supersession, slot reuse and the E-bit
drain across split budgets.

Two opposite-order comparisons on the Ryzen 7 7435HS Windows host with async
CPU GS and OpenGL at 640×448 measured 10.88 → 11.29 and 10.89 → 11.39 guest
fields/s over fields 2240–2280. Median time for the 3,885-cycle VU1 calls
fell from 675 and 677 µs to 651 µs in both pairs. Host presentation stayed
near 60 FPS. Each pair matched 508 VU call records and every common field
capture in RGBA, GS registers and VRAM.

The two comparisons matched 2,057,728 and 2,035,712 common stereo PCM frames
sample for sample. Source PCM arrived faster, and all four runs recorded 14
underrun starts and zero latency drops in the matched interval. Playback
still falls short of 48 kHz demand. All 93 focused VU tests and five IOP
suites passed. Local replay `coordinator-vu0530-slot-ab-20261214`.


### Verified VU integer and accumulator write occupancy

Apply the [VI/ACC occupied-slot patch](../patches/ps2recomp-vu-vi-acc-occupied-slots.patch)
after the VF occupancy patch. The run-local mask also tracks eight integer
and eight accumulator slots. Queue allocation and retirement keep the same
slot order. The split-budget check exercises concurrent ILW and ACC writes
and resumed forwarding. All 93 VU checks passed with the patch applied to
the pinned stack. The five original-disc IOP suites passed with library
SHA-256 227ED17D8577A14810FE68DDBC1531B141EFBDB8A1FB8F9C0BB1ED2848D4CEEC.

On the same Ryzen 7 7435HS Windows host with async CPU GS and OpenGL at
640×448, two opposite-order comparisons over guest fields 2240–2280 ran
at 10.32 → 11.88 and 11.04 → 11.72 fields/s. The 3,885-cycle VU1 call median
fell from 658 to 610 µs and from 676 to 611 µs. Each pair matched all 508 VU
call records, all common RGBA and VRAM captures, and 2,038,784 and 2,066,432
common stereo PCM frames, respectively. The reverse-order black fade
sample at field 2160 differed in GS register capture origin. Source PCM
delivery rose to 9,579 and 9,452 frames/s. Each run recorded 14 underrun
starts and zero latency drops over the measured interval.

PCSX2 v2.8.2 on the same machine, with D3D12 at 1× and MTVU off,
advanced its EE clock at 1.00× real time during a 1.80 s paced sample.
A separate short uncapped sample advanced at 3.55× over 0.35 s.
Both endpoint screenshots show the wooded-path attract scene.
These are clock-based rates over visually matched scene segments.
Backend, exact field boundaries, and audio instrumentation differ.
Local evidence is in the sparse-write-bank replay and the PCSX2 aligned
capture folders listed in HANDOFF.md.

### Verified VU store retirement scan

Apply the [store retirement patch](../patches/ps2recomp-vu-store-retirement-scan.patch)
after the VI/ACC occupancy patch. One lower instruction can enqueue a store
per pair, and the next cycle commits it before XGKICK reads VU memory.
Retirement stops at the first invalid slot, preserving queue layout and cycle
order. All 93 VU checks passed, including the PATH1 store visibility check.
All five original-disc IOP suites passed with library SHA-256
227ED17D8577A14810FE68DDBC1531B141EFBDB8A1FB8F9C0BB1ED2848D4CEEC.

On the Ryzen 7 7435HS Windows host with async CPU GS, automatic raster
workers, and OpenGL at 640×448, opposite-order comparisons over fields
2240–2280 improved from 11.76 to 12.05 and from 11.20 to 11.80 guest
fields/s. Median time for the sampled 3,885-cycle calls at 0x0530 fell
from 620 to 586 µs and from 607.5 to 586.5 µs. Each pair matched all
508 VU call records and every common RGBA, GS register, and VRAM capture.
The common source PCM matched across 2,041,856 and 2,049,536 stereo frames
respectively. Delivered source PCM rose from 9,481 to 9,715 and from
9,034 to 9,519 frames/s. Each measured interval had 14 underrun starts
and zero latency drops. Local replay `coordinator-vu0530-store-retirement-20261214`.

### Verified MSVC link-time optimization for VU execution

Apply the [VU link-time optimization patch](../patches/ps2recomp-msvc-vu-ltcg.patch)
after the store retirement patch. Visual Studio x64 Release compiles the three
VU interpreter sources with `/Ob3 /GL` and links consumers with `/LTCG` when
`PS2X_ENABLE_LTO` is enabled. Keep the normal floating-point settings.
[MSVC whole-program optimization](https://learn.microsoft.com/en-us/cpp/build/reference/gl-whole-program-optimization)

In four offline `0x0530` captures, VU state, cycle counts, memory, and
cycle-stamped PATH1 output matched. At 3,885 guest cycles the median host
time fell from 544.8 to 490.8 µs and from 554.5 to 482.1 µs in opposite-order
runs with 220 timed repetitions per case.

In the 640×448 wooded-path scene on Ryzen 7 7435HS with async CPU GS and
OpenGL, fields 2240–2280 improved from 12.34 to 13.21 and from 11.99 to
13.02 guest fields/s. The median sampled 3,885-cycle VU call fell from
595 to 518 µs and from 600 to 522 µs. Both pairs matched 508 VU call records
and every common RGBA and VRAM capture. Field 2160 in the reverse-order
pair used different GS capture origins during the black fade. The common
source PCM matched across 2,037,760 and 2,045,440 stereo frames.
Source delivery rose to 10,650 and 10,498 frames/s. All four measured
intervals reported 14 underrun starts and zero latency drops.
Local replay `coordinator-vu0530-issue-schedule-20261214/game`.

The patched pinned CMake project completed a clean Visual Studio x64 Release runner build. All 93 focused VU checks passed when linked with the CMake-built VU objects, and all five original-disc IOP suites passed.

### Verified x64 SIMD VU operand normalization

Apply the [SIMD operand normalization patch](../patches/ps2recomp-vu-simd-normalize.patch)
after the VU build optimization. The four-lane SSE2 path maps input bits to
the same signed zero, normal value, or signed finite maximum as the scalar
path. The scalar path remains available on other architectures. All four
0x0530 offline captures matched state, memory, cycles and PATH1 bytes.
The 3,885-cycle case median fell from 482.2 to 428.8 µs and from 483.7 to
429.7 µs. All 93 focused VU checks, 14,784 synthetic arithmetic comparisons,
and five original-disc IOP suites passed.

Native replays on the Ryzen 7 7435HS Windows host with async CPU GS and
OpenGL at 640×448 covered fields 2240–2280. Guest speed went from 12.76 to
13.93, 13.17 to 13.17, and 12.68 to 14.12 fields/s. The hot 3,885-cycle
call median fell in all three pairs, from 516.5 to 468.0, 517.0 to 476.5,
and 540.0 to 471.0 µs. Each pair matched all 508 VU records, all common
RGBA and VRAM captures, and at least 2,036,224 stereo PCM frames. A black
fade capture in the first pair selected different GS register metadata.
All six runs logged 14 audio underrun starts and zero latency drops in
the measured window. Local replays are under
`coordinator-vu0530-issue-schedule-20261214/simd-normalize/game` and
`coordinator-vu0530-issue-schedule-20261214/followup`.

### Verified FMAC reuse of normalized operands

Apply the [FMAC operand reuse patch](../patches/ps2recomp-vu-fmac-operand-reuse.patch)
after SIMD operand normalization. FMAC's wide-precision result and product
sticky flags use the same pre-write normalized inputs as the upper operation.
Operand selection and arithmetic remain the same. The four offline captures
matched cycles, state, memory and PATH1. In the 3,885-cycle capture, median
time fell from 427.2 to 387.7 µs and from 434.9 to 394.3 µs versus SIMD alone.
All 93 VU checks and 14,784 arithmetic boundary comparisons passed.

Native guest speed went from 14.12 to 14.53 and from 13.45 to 15.44 guest
fields/s over fields 2240–2280 in opposite-order comparisons against SIMD
alone. The hot VU call median went from 471.0 to 408.0 and from 478.5 to
407.5 µs. All 508 VU records and all common RGBA and VRAM files matched
in each pair. A black fade capture in the first pair differed in GS
register metadata. Source PCM matched across 2,046,464 and 2,038,272
stereo frames respectively. Each measured interval had 14 underrun starts
and zero latency drops. These runs use the same Ryzen 7 7435HS and 640×448
async CPU GS/OpenGL setup. Local runs are under
`coordinator-vu0530-issue-schedule-20261214/followup` and
`coordinator-vu0530-issue-schedule-20261214/combined-repeat`.

### Verified SIO2 reply preservation

Apply [the SIO2 transfer patch](../patches/ps2recomp-iop-sio2-start-reply.patch)
after the original-disc IOP patches. When SIO2MAN sets START in control word
0x3BD, keep the pad reply already queued by the data writes. The original
control value retains 0x0C; treating those bits as a new FIFO reset during
START discarded replies before PADMAN read them. A control write without
START retains the existing FIFO reset behavior.

The focused PIO regression writes 0x3BD and reads back the full digital pad
reply. It fails before the patch and passes after it. The isolated clean
MSVC Release build passes all five IOP suites. A native no-input replay
reaches field 2300, saves the exact wooded-path field 2251, and matches
control across 508 VU trace records, 38 common captures, and 2,045,952
source PCM stereo frames. The standalone patch is the SIO2 fix. The
separate native Start diagnostic uses an experimental VBlank callback and
host input connection that still require integration.

### New Game and diary scene callbacks

Merge the [EE entry seeds](../ee-entry-seeds.csv) into the title's function map
before recompiling the pinned ELF. The new ranges cover five callbacks from
the original tables at 0x0026E5B0 and 0x0026E5D0. Their boundaries stop before
the next callback or existing entry.

The native replay first stopped at 0x001B6E50 when selecting New Game and at
0x001B6E70 when confirming the diary. The pinned recompiler produced identical
callback code from the combined seeds and the focused test inputs. With all
five entries linked, a deliberate Start followed by New Game and diary
confirmation displayed the August 1 card and ferry opening. The replay reached
guest field 4600 with no missing-target report. All five Release IOP suites
passed. This validation used a local controller diagnostic.

### Fresh runner reaches the pier

A fresh Windows x64 MSVC Release build reproduced the neutral August 1
opening on the local Japanese disc. The runner reached stable scene
0x00260480, previous scene 0x00260690, at guest field 18496. Boku's position
(-544, 0, 443, 0) matched the retained PCSX2 pier checkpoint. A captured
native frame showed the arrival at the dock. Both guest pad buffers
advanced with neutral input throughout the opening watch.

The runner exited normally, and the disposable blank memory card was
unchanged. The same linked IOP library passed all five Release test suites.
This checkpoint covers arrival at the pier. Fresh-build bedroom movement,
ordinary diary save and cold reload remain open.

### EE event queue during the ferry opening

Apply [the EE event batch patch](../patches/ps2recomp-ee-event-batch.patch)
after the previous scheduler patches. The EE dispatcher allocates a temporary
deque only when it has queued events. Timer IRQ handling, FIFO dispatch,
the checkpoint publication, and preemption retain their order.

On the Ryzen 7 7435HS with async CPU GS at 640×448, the same executable
traversed the exterior-to-wake shot in 38.28 to 30.93 seconds and
45.17 to 30.92 seconds in opposite run orders. The cut was within one field
across the four replays. Aligned source audio matched and all four runs
recorded 127 underrun starts. On the retained build with fewer probes the
same stretch took 24.65 seconds, with 126 underrun starts. PCSX2 v2.8.2
ran the comparable stretch in about six seconds. Host A/V cue drift
remains unmeasured.

The queue allocation and dispatch regression, 51 scheduler tests, and all
five IOP suites passed. The retained native replay displayed the ferry
shots at the expected guest landmarks. The minor differences between
asynchronous display samples are recorded separately from the guest cut
timing and source audio checks.

### Original IOP DMA delivery during interrupt suspension

Apply the [IOP DMA interrupt-control patch](../patches/ps2recomp-iop-dma-interrupt-control.patch)
after the original-disc IOP and SIO2 patches. A due DMA interrupt stays pending
while global IOP interrupt delivery is suspended. The original guest handler
can run when the guest resumes interrupts.

The original sound driver updates its refill queue inside an interrupt-suspended
section. The earlier native replay called a completion handler twice for the
same ticket and underflowed the pending-byte counter. The focused SPU DMA test
observed one callback during suspension on the earlier runtime. With the guard,
it observed zero during suspension and exactly one after resume. The unmasked
control and all five IOP suites passed.

Two guarded replays cleared the room dialogue. The local pressure-enabled
controller build then held Boku's position fixed through 90 neutral PADMAN
polls. A deliberate Cross press moved him 105.59 world units, and both PADMAN
buffers reported the press and its release. Fields 24280–24480 advanced at
7.07 fields/s, with 61 underrun starts across the five complete audio buckets.
The gameplay capture establishes movement in this scene. Sustained traversal
and diary save/load remain untested.


### Opt-in runtime performance patches

Apply these thirty-one patches sequentially after the baseline runtime patches above
on the pinned PS2Recomp `a25c97a4284aab547cbf6f50758238c8cf4ac827` source tree:

1. [`ps2recomp-gs-fast-path1.patch`](../patches/ps2recomp-gs-fast-path1.patch) — opt-in `PS2X_FAST_PATH1=1`: packet-level GS staging, double-buffered `FastCommand` vector, lock-free `RunQueue()`.
2. [`ps2recomp-gs-fast-cpu-raster.patch`](../patches/ps2recomp-gs-fast-cpu-raster.patch) — opt-in `PS2X_FAST_GS_RASTER=1`: parallel `DrawAlone` sprites, SSE2 `WriteSpanFor`, fast `UploadImageNow` row loops, and `QueuePrimitive` fast-submit cache (requires `ps2recomp-gs-fast-path1.patch`).
3. [`ps2recomp-gs-fast-gif-decode.patch`](../patches/ps2recomp-gs-fast-gif-decode.patch) — opt-in `PS2X_FAST_GIF_DECODE=1`: specialized PACKED/REGLIST fast loops, hoisted `GSDrawState`, and inline `fastKickPrim` in `gs_frontend.cpp` (requires `ps2recomp-gs-fast-path1.patch`).
4. [`ps2recomp-gs-multi-tri-batch.patch`](../patches/ps2recomp-gs-multi-tri-batch.patch) — multi-triangle `FastCommand` batch handoff across `gs_frontend.cpp` and `gs_cpu_backend.cpp` when `PS2X_FAST_PATH1=1` and `PS2X_FAST_GIF_DECODE=1` (requires patches 1–3).
5. [`ps2recomp-gs-fast-alone-sprite.patch`](../patches/ps2recomp-gs-fast-alone-sprite.patch) — SSE2 `lerpTexels`, parallel upfront-snapshot self-aliasing sprites, and deferred-write CT32 feedback under `PS2X_FAST_GS_RASTER=1` (requires patches 1–4).
6. [`ps2recomp-gs-fast-tri-batch.patch`](../patches/ps2recomp-gs-fast-tri-batch.patch) — idle batch coalescing, 4-wide SSE2 triangle barycentric/STQ, direct-VRAM `CT32`/`T8`/`T4` texel fetch, and direct `T8`/`T4` page-table uploads under `PS2X_FAST_GS_RASTER=1` (requires patches 1–5).
7. [`ps2recomp-vif1-fast-unpack.patch`](../patches/ps2recomp-vif1-fast-unpack.patch) — opt-in `PS2X_FAST_VIF1_UNPACK=1`: unrolled/vectorized `cl == wl && !mask && mode == 0` VIF1 UNPACK fast path in `ps2_vif1_interpreter.cpp`.
8. [`ps2recomp-ipu-bulk-fifo.patch`](../patches/ps2recomp-ipu-bulk-fifo.patch) — bulk IPU output FIFO draining (always active; changes `ps2_ipu.h` layout, rebuild affected units).
9. [`ps2recomp-ee-ipu-chcr-cache.patch`](../patches/ps2recomp-ee-ipu-chcr-cache.patch) — opt-in `PS2X_FAST_IPU_CHCR=1`: epoch-cached `fromIPU` CHCR and `GIF_STAT` pointers in `ps2_memory.cpp`.
10. [`ps2recomp-ee-fast-timer-step.patch`](../patches/ps2recomp-ee-fast-timer-step.patch) — opt-in `PS2X_FAST_TIMER_STEP=1`: skips disabled EE timers and idle IPU/DMA ticks (requires `ps2recomp-ee-ipu-chcr-cache.patch`).
11. [`ps2recomp-ee-monotonic-pacing.patch`](../patches/ps2recomp-ee-monotonic-pacing.patch) — opt-in `PS2X_MONOTONIC_PACING=1`: continuous guest-epoch deadline pacing with 100 ms lag clamp.
12. [`ps2recomp-ee-fast-event-poll.patch`](../patches/ps2recomp-ee-fast-event-poll.patch) — opt-in `PS2X_FAST_EVENT_POLL=1`: lock-free fast path in `EeScheduler::processPendingEvents()`.
13. [`ps2recomp-ee-fast-deadline-poll.patch`](../patches/ps2recomp-ee-fast-deadline-poll.patch) — opt-in `PS2X_FAST_DEADLINE_POLL=1`: lock-free/QPC-free guard in `EeScheduler::processDueDeadlines()`.
14. [`ps2recomp-ee-fast-dispatch.patch`](../patches/ps2recomp-ee-fast-dispatch.patch) — opt-in `PS2X_FAST_DISPATCH=1`: 256-entry direct-mapped `pc -> fn` cache and tight same-thread dispatch loop.
15. [`ps2recomp-ee-fast-checkpoint.patch`](../patches/ps2recomp-ee-fast-checkpoint.patch) — opt-in `PS2X_FAST_CHECKPOINT=1`: exact deferred `advanceEeTimers` across idle `checkpointDue()` calls with MMIO/IOP/deadline flush (requires patches 9–14).
16. [`ps2recomp-dma-pool-gs-notify.patch`](../patches/ps2recomp-dma-pool-gs-notify.patch) — opt-in `PS2X_FAST_DMA_POOL=1` and `PS2X_FAST_GS_NOTIFY=1`: thread-local `PendingTransfer::chainData` buffer pool in `ps2_memory.cpp` and mutex-protected `workerWaiting` conditional `cv.notify_one()` in `gs_cpu_backend.cpp` (requires patches 1–6 and 9–15).
17. [`ps2recomp-ee-fast-checkpoint-ipu.patch`](../patches/ps2recomp-ee-fast-checkpoint-ipu.patch) — keeps `PS2X_FAST_CHECKPOINT=1` active during Ferry FMV once `ipuPendingCycles == 0` after `advanceEeTimers()` drains released IPU output (requires patches 9–16).
18. [`ps2recomp-boot-audio-drops.patch`](../patches/ps2recomp-boot-audio-drops.patch) — opt-in `PS2X_PACE_BOOT_SPU=1`: paces host audio ring pushes during initial all-zero IRX boot silence (`vsync 0..300`) while keeping `PS2X_AUDIO_CAPTURE` bit-exact and latching normal playback on the first non-zero sample.
19. [`ps2recomp-ps2-log-fast.patch`](../patches/ps2recomp-ps2-log-fast.patch) — startup-cached `detail::g_trace_calls_enabled` with `noinline` `log_entry_slow`/`log_exit_slow` in `ps2_log.h` (eliminates per-call TLS guard + stack cookie overhead when `PS2X_TRACE_CALLS` is disabled).
20. [`ps2recomp-ipu-sse2-fast.patch`](../patches/ps2recomp-ipu-sse2-fast.patch) — zero-header-change SSE2 `emitMacroblock`, IEEE-754 bit-exact SSE2 `double` IDCT (`cosineT`, zero-row/coeff skip), and `_byteswap_uint64` bitstream reads in `ps2_ipu.cpp` (requires patch 8).
21. [`ps2recomp-ferry-zero-underrun.patch`](../patches/ps2recomp-ferry-zero-underrun.patch) — hoisted `EeScheduler` env flags, inlined `fastCkpt` dispatch fast path in `EeScheduler::run()`, fast `<0x20000000` `translateAddress`, zero-alloc `processToScratchpadChain`, and bulk quadword `pullToIpu`/`serviceIpuDma` (requires patches 9–17).
22. [`ps2recomp-gs-async-present-sync.patch`](../patches/ps2recomp-gs-async-present-sync.patch) — executes `SnapshotVramNow()` in exact FIFO order on `gs-thread` via `FastCmdKind::Present` (and legacy `CaptureFrame` fallback) so `Present()` never reads live VRAM mid-draw or mid-clear under `PS2X_GS_ASYNC=1` (requires patches 1–6 and 16).
23. [`ps2recomp-gs-gouraud-rounding.patch`](../patches/ps2recomp-gs-gouraud-rounding.patch) — rounds Gouraud `r,g,b,a,fog` barycentric interpolation (`+ 0.5f`) in all three `DrawTriangle` paths in `gs_cpu_backend.cpp`, fixing `127.99999f -> 127` alpha truncation that skipped Z-buffer writes (`ATST=GEQUAL, AREF=0x80, AFAIL=RGB_ONLY`) on 3D characters (requires patch 22).
24. [`ps2recomp-pad-wasd-analog.patch`](../patches/ps2recomp-pad-wasd-analog.patch) — maps all PS2 DualShock 2 controls in `ps2_pad.cpp` to native PC keyboard + mouse (`WASD` -> D-Pad + Left Stick + auto-`Cross` walk/sprint with `F2` toggle, `W` + horizontal mouse movement -> smooth Left Stick X + D-Pad steering, Arrow keys -> pure D-Pad + Left Stick for menus, `Space`/`Left Shift`/`RMB`/`X` -> Cross, `E`/`LMB`/`C` -> Circle, `F`/`MMB`/`Z` -> Square, `Tab`/`T`/`V`/`Mouse4` -> Triangle, `Enter` (non-Alt)/`P`/`Esc` -> Start, `M`/`Backspace`/`Mouse5` -> Select, `Q`/`R` + Mouse Wheel -> L1/R1, `1`/`3` + `Left Ctrl`/`Right Shift` -> L2/R2, `G`/`H` + `Left Alt`/`Right Ctrl` -> L3/R3, Mouse movement/`IJKL` -> Right Stick), merges keyboard/mouse input alongside an idle gamepad, gates input on `IsWindowFocused() && !IsWindowMinimized()`, and suppresses focus-regain mouse clicks until released.
25. [`ps2recomp-gs-weave-448i.patch`](../patches/ps2recomp-gs-weave-448i.patch) — opt-in `PS2X_GS_WEAVE_448I=1`: sidecar 640×448 interlaced field-weave buffer in `GSCpuBackend::Present()` weaving consecutive even/odd fields (`vsyncTick & 1`) when `smode2.interlaced && smode2.frameMode` (requires patch 23; keep OFF by default because naive weaving causes horizontal combing on moving scenes).
26. [`ps2recomp-gs-sprite-seam-fix.patch`](../patches/ps2recomp-gs-sprite-seam-fix.patch) — fixes global GS sprite/texture accuracy in `gs_cpu_backend.cpp`: integer `XYOFFSET` (`>> 4`) ceiling (`gsSpriteAxisCeil`, eliminating 1 px sprite seams and 448i UI/text vertical bounce), exact 10.4 `FST=1` UV interpolation without double-counted `+0.5f` center offset (eliminating bitmap font glyph-bleed hairlines), swapped-bounds UV mirroring, zero-area sprite skip, `std::floor` nearest-mode negative UV wrap, 32-row-banded parallel `deferredSelf`, and VSync-only async `Present()` anti-flicker (requires patch 25).
27. [`ps2recomp-low-latency-audio.patch`](../patches/ps2recomp-low-latency-audio.patch) — opt-in `PS2X_LOW_LATENCY_AUDIO=1`: reduces `Spu2AudioOutput` ring prebuffer/target/max latency to `1440`/`2400`/`4800` frames (`30`/`50`/`100 ms`) in `ps2_audio_stream.cpp` (requires patch 18; keep OFF by default for zero-underrun headroom on Windows WASAPI).
28. [`ps2recomp-iop-sio2-pressure-masks.patch`](../patches/ps2recomp-iop-sio2-pressure-masks.patch) — fixes swapped `PAD_LEFT` (`0x0080`) and `PAD_DOWN` (`0x0040`) DualShock 2 pressure-byte bitmasks, adds `ps2xIopSetCrossPressure` walk/sprint pressure support, auto-backs up existing non-empty memory card images to `<path>.bak` on open, and batches `IopMemoryCard` OS file flushes on SIO2 `0x81`/`0x23` (`mc.sync()`) instead of per-128B chunk in `ps2xIOP/src/emulator/core/iop_sio2.cpp`/`iop_sio2.h`, updating `iop_import_tests.cpp`.
29. [`ps2recomp-iop-disc-rpc-budget.patch`](../patches/ps2recomp-iop-disc-rpc-budget.patch) — raises synchronous disc-RPC IOP instruction budget from `2M` to `100M` in `ps2xIOP/src/emulator/iop_emulator.cpp` (preventing large `MCSERV::mcWrite` memory-card saves from aborting silently before `RPC_END`), advances `spu2Cycle` across synchronous disc RPCs to prevent audio-ring bursts during saves, and logs a warning if any disc RPC exhausts its budget.
30. [`ps2recomp-runtime-esc-no-exit.patch`](../patches/ps2recomp-runtime-esc-no-exit.patch) — calls `SetExitKey(KEY_NULL)` after `InitWindow(...)` in `ps2xRuntime/src/lib/ps2_runtime.cpp` so pressing `Esc` pauses via `PAD_START`, opens centered at 2× PS2 (`1280×896`) when the monitor fits, adds `F3` cursor lock toggle (auto-unlock on `Esc`/focus-loss/exit), `F4` GPU GLSL 330 upscaler (`FSR1 12-tap EASU+RCAS` default -> `Crisp` -> `Smooth` -> `Subtle CRT`, with automatic fallback), `F5` always-on `Auto` Controls HUD (full vector side HUD in fullscreen pillarbox, compact 24 px bar when windowed), `F6`/`[`/`]` host audio mute/volume, `F7` mini guest-`f/s`/drops badge, `F8` Fast-Forward (`1×`/`2×`/`4×`/`Max` via `EeScheduler` `MonotonicPacingClock`), `F11`/`Alt+Enter` borderless fullscreen toggle, and `F12` clean framebuffer `.png` screenshot.
31. [`ps2recomp-iop-rpc-end-queue.patch`](../patches/ps2recomp-iop-rpc-end-queue.patch) — queues `RPC_END` in `IopRpcBridge::completeDiscCall()` (`ps2xIOP/src/emulator/services/iop_rpc.cpp`) into `m_eeSifReplies` when the EE SIF0 mailbox is busy instead of dropping the completion reply.

All opt-in toggles default to OFF (`0`), preserving baseline behavior until explicitly enabled in the launch environment.
