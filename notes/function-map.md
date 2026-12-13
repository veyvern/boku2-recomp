# SCPS-15026 EE function map

**Identity 2 · 2026-12-12 · static artifact evidence**

## Build and export

Ghidra 12.2 with [Emotion Engine Reloaded v2.1.39](https://github.com/chaoticgd/ghidra-emotionengine-reloaded/releases/tag/v2.1.39) analyzed the local boot ELF using `r5900:LE:32:default`. SHA-256 of the ELF was `ecdac5741e092099e08834ea16b785cdfd70bc750855caa6c4dd28fc689cb6b1`. The Ghidra 12.2 extension archive matched GitHub’s release digest `68a5657c54252ebd6075ebeb26d7bdec1881d18da4d053f62d9a040cb1de70c6`.

The [pinned PS2Recomp exporter](https://github.com/ran-j/PS2Recomp/blob/a25c97a4284aab547cbf6f50758238c8cf4ac827/ps2xRecomp/tools/ghidra/ExportPS2Functions.java) reported 5,338 analyzer-detected functions and 23,354 executable labels. All 28,692 CSV rows had unique, four-byte-aligned starts and positive end-exclusive ranges. Among them, 71 starts were outside EE `.text`, and 150 rows had a body size differing from the end-minus-start span. Labels are entry seeds. Gaps and overlaps in the exported ranges need review before relying on them as function bodies.

| Local artifact | SHA-256 |
| --- | --- |
| `map.csv` | `65c0f9be257abe838308be7735e3c46ab9b81a25949aff054efadd17e7a40de5` |
| `map.toml` | `abee094c49f56f37d4a1a637d5c1114de6c72853d79bea7f8f94e1c63b2ee3ab` |

The Windows workstation retains these exports in Codex scratch under `ps2-function-map/output/`. The scratch suffix beneath the local visualizations root is `2026/12/12/01a26a98-bf9f-7570-939e-cc82a8240d4e/ps2-function-map/output/`. The TOML uses local paths. To regenerate it, import the hash-matching ELF with the R5900 profile and run `ExportPS2Functions.java` with TOML and CSV output paths. Cross-check the ELF entry and the rows below before handing it to a loader.

## Selected ranges

Ranges use guest virtual addresses with exclusive ends. Function names are the analyzer’s labels. Roles were assigned from the cited instruction sites or call edges.

| Function | EE range | Evidence |
| --- | --- | --- |
| `entry` | `0x00100008–0x001000B4` | Matches the ELF header entry. |
| `FUN_00124fd0` | `0x00124FD0–0x00125050` | Store at `0x00124FE0` to timer 0 mode `0x10000010`. |
| `FUN_0012b6f8` | `0x0012B6F8–0x0012B920` | Calls the packet-building path at `0x0012B778` and chain-submit path at `0x0012B7A0`. |
| `FUN_00108fd8` | `0x00108FD8–0x00109148` | Forms the first `.vutext` packet pointer and forwards its descriptor to the DMA tag writer. |
| `FUN_001253e0` | `0x001253E0–0x001254A8` | Stores the source pointer at descriptor offset four. Ghidra reports two body ranges. |
| `FUN_001254d0` | `0x001254D0–0x001254EC` | Writes a zero-payload DMA CALL tag and its target address. |
| `FUN_00117460` | `0x00117460–0x00117628` | Sets up DMA lane pointers. Sets the tag-transfer enable bit for lane 1 at `0x00117594`. |
| `FUN_00117800` | `0x00117800–0x00117884` | Selects the current lane pointer and tail-calls the DMA launcher at `0x0011787C`. |
| `FUN_0020dd88` | `0x0020DD88–0x0020DDB0` | Looks up the DMA register base by lane. Table `0x0027EF08[1]` contains VIF1’s base, `0x10009000`. |
| `FUN_0020e0d8` | `0x0020E0D8–0x0020E1B0` | Programs the tag address at `0x0020E178` and starts source-chain DMA while preserving tag-transfer enable at `0x0020E198`. |
| `FUN_0020b140` | `0x0020B140–0x0020B1A8` | Store at `0x0020B150` to VIF1 force-break/reset control `0x10003C10`. |
| `FUN_0020bea0` | `0x0020BEA0–0x0020C01C` | Store at `0x0020BF50` to GIF DMA channel control `0x1000A000`. |
| `FUN_0023e988` | `0x0023E988–0x0023EA44` | Store at `0x0023EA34` to IPU control `0x10002010`. |

The GS CSR address construction at `0x00106834` was checked directly in the ELF. Ghidra left that site undecoded and outside the exported ranges, so its owning function remains open.

## VU upload trace

1. At `0x0010905C–0x00109068`, the EE forms the `.vutext` packet pointer `0x00252260` and passes it to the descriptor constructor at call site `0x00109074`. The constructor stores the pointer at descriptor offset four at `0x001253F4`.
2. At `0x00109080`, the EE passes the same descriptor to the tag writer. The tag writer emits a DMA CALL targeting `0x00252260`. The outer routine subsequently calls chain submit. The launcher programs tag address and channel control through the lane pointer. Initialization selects lane 1 and sets tag-transfer enable, so the static route resolves to VIF1 DMA.
3. The target tag at file offset `0x00153260` is RET with 986 payload quadwords. Its upper half slots contain NOP followed by the first MPG command. The tag and its payload encode eight contiguous MPG uploads at instruction offsets `0x0000` through `0x0700`. Seven commands encode 256 instructions each and the last encodes 173, totaling 1,965 microinstructions. The packet demonstrates upload. Launch and rendering still require separate tests. [PS2 VIF command format](https://israpps.github.io/ps2tek/#vifcommands)

Ghidra reported unmapped DVP overlay blocks and decompiler warnings on uninitialized memory. The trace above is anchored in the loaded EE code and first mapped `.vutext` packet. Exact runtime lane state, indirect calls, overlay dispatch, and visual output remain unverified.

## Additional translation entries

Merge the rows in [ee-entry-seeds.csv](../ee-entry-seeds.csv) into the Ghidra CSV selected
by `[general].ghidra_output`, keeping one header and one row per start address. Use the
SCPS-15026 ELF hash and pinned PS2Recomp version above, then regenerate and relink the runner.

The original map ended its preceding range at `0x001A69D0` without a seed there. In a
Windows x64 replay, a guest `JALR` at `0x0012D8A8` reached this missing entry and left
the main thread dormant. The seed covers a 12-byte thunk. It sets `a0` to `0x003555F0`
in the jump delay slot and tail-jumps to the existing entry `0x0012DCA0`, preserving
the caller return address. The pinned translator generated this thunk with zero reported
errors or correctness-critical fallback failures.

A scratch relink with the generated entry and the existing disc-service candidates
advanced to the Sony Computer Entertainment splash. The captured window showed
visible graphics corruption below the splash text. The title menu remains unverified.
Local replay label `coordinator-rx-thunk-replay-20261213`.

The post-splash replay stopped at a guest `JALR` from `0x0012D788` to
`0x001A69E0`. The 104-byte callback ends after its return delay slot at
`0x001A6A44`. Translating it advanced the same boot to a second table
dispatch from `0x0012D8A8` to `0x001A7640`. This 12-byte thunk sets
`a0=0x003556C8` in the jump delay slot and tail-jumps to `0x0012DCA0`.

The targeted trace confirmed entry to `0x001A7640`. The two new seeds
carried startup past the previous stop at GIF packet 435. At tick 5760 the
native replay had submitted 861 GIF packets and showed the animated
title background. The PCSX2 reference showed the game logo and Start
prompt over that background. Both overlays were absent in the native
capture. Local replay labels `coordinator-splash-exit-long-20261213`,
`coordinator-scene-dispatch-proof-20261213`, and
`coordinator-scene-frame-proof-02-20261213`.

### Title timeout transition

On the Windows x64 no-input replay, the baseline stopped submitting graphics
after the title fade. These indirect EE targets were reached in order. Each
successive relink executed the previous target and advanced to the next call.

| Call site | Target | End (exclusive) |
| --- | --- | --- |
| `0x0012D788` | `0x001A7650` | `0x001A76EC` |
| `0x0012D8A8` | `0x001664E8` | `0x001664F4` |
| `0x0012D788` | `0x001664F8` | `0x0016655C` |

The three-entry replay matched the baseline field 750 RGBA, GS registers, and
VRAM byte for byte. By field 2200 it had submitted 1,882 GIF packets versus
1,877 on the baseline. Its next unresolved call was `0x0012DD2C` to
`0x00161410`. Local replay labels
`coordinator-title-ee-thread-transition-20261213` and
`coordinator-title-scene-three-seeds-20261213`.

The fourth seed, `[0x00161410,0x00161438)`, is a 40-byte leaf with a
return at `0x00161430` and a NOP in the delay slot. Adding it let the replay
submit 1,917 GIF packets by field 2200 and 1,954 by field 2240. The replay
reported zero missing indirect targets before its cap, and the field 750
RGBA, GS registers, and VRAM still matched. Local replay
`coordinator-title-scene-four-seeds-20261213/run-async`.

A longer replay captured the wooded path and its Start prompt, then reached
the missing call `0x0012D71C → 0x00166560` around field 2300. The fifth
seed `[0x00166560,0x00166628)` includes the stack restore in the return
delay slot at `0x00166624`. At runner tick 4560, the five-entry replay
had submitted 2,170 GIF packets versus 2,012 on the four-entry replay.
RGBA, GS registers, and VRAM matched at captured fields 753, 2160, 2241,
and 2251. Field 750 used different presentation sources. Local replay
labels `coordinator-postfade-scanout-20261213` and
`coordinator-postfade-fifth-20261213`.
