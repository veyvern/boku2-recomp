# SCPS-15026 VU1 launch trace

**Identity 2 · 2026-12-12 · static artifact**

## Result

The EE builds a separate **MSCAL to microinstruction 0**. The code that queues the [first vector upload](function-map.md) also calls an initializer that sets the same renderer flag tested by this launch builder. The flag links the two paths statically. The submitted DMA buffer, command order during execution, and VU micro-memory at launch still need runtime verification.

| Site | Static evidence |
| --- | --- |
| `0x00109080` and `0x0010909C` | In `FUN_00108fd8`, the first call appends the DMA CALL for the mapped upload. The second calls `FUN_00109be8` after the upload tag is queued. |
| `0x00109BFC` and `0x00109C0C` | The initializer dereferences the renderer-state pointer at `0x00257138` and sets field `+0x0C` to 1. The initial ELF pointer value is `0x002A62C0`, and Ghidra resolves the field to `0x002A62CC`. |
| `0x00117008` and `0x001ACBF8` | Two direct call sites target launch builder `FUN_001105e8`, whose exported range is `0x001105E8–0x00110D08` with exclusive end. Neither call site occurs in the upload routine itself. |
| `0x0011063C–0x0011064C` | The builder loads the same pointer and field and branches past the launch tag unless the field is 1. Ghidra resolves both the pointer slot and field to the same addresses as in the initializer. |
| `0x00110664–0x00110670` | The fall-through path writes a CNT DMA tag with zero payload quadwords. The two upper tag words are **MSCAL 0** and **FLUSH**, in that order. FLUSH distinguishes this VIF1 path. Microinstruction 0 lies within the first uploaded range. |

This is a launch command built in EE memory. Delivery to VIF1 requires a DMA chain that consumes those upper tag words, with tag transfer enabled. The upload path establishes that setting for its own chain. Static analysis has yet to connect this launch tag to an observed DMA submission or to establish that no later upload replaced slot 0. [PS2 DMA and VIF command definitions](https://israpps.github.io/ps2tek/#vifcommands)

## Reference check

The hash-matching ELF contains `4C 00 00 40 FF 02 00 00` at file offset `0x153270`, the first eight bytes of the first upload to VU1 slot 0. This is the expected slot content if the upload completed and nothing overwrote it before launch.

Official portable PCSX2 v2.8.2 accepted the local SCPH-39001 USA v01.60 BIOS and executed `cdrom0:\SCPS_150.26;1` at guest entry `0x00100008` (serial `SCPS-15026`, emulator CRC `CE128B18`). The Windows reference run used D3D12 with MTVU disabled and exited cleanly after about 19 seconds. The log proves entry execution; a rendered menu was not verified. Local evidence: `%TEMP%\opencode\pcsx2-reference-f630592b\retail-boot.emulog.txt`, lines 38, 53–55, 65–79, and 92–94.

The retail build did not expose the VIF1 tag-transfer trace, and its EE debugger rejected reads of VU1 micro-memory. For a reference build with access to both, capture `$s0` at EE `0x00110674` with MTVU disabled to identify this builder's launch tag. Track that tag through VIF1 DMA with `CHCR.TTE` set, then read slot 0 at its `MSCAL 0` dispatch and compare the eight bytes above. Matching the tag address distinguishes this launch from the other builder. Delivery and slot contents remain unverified.

## Other bounded candidates

- `FUN_00110e20` writes another zero-payload CNT tag with MSCAL 0 and FLUSH at `0x00110E50` and `0x00110E54`. Caller `FUN_0010b418` reaches it directly at `0x0010B4A4`. The caller also reads the renderer flag later at `0x0010B4E4`. The tag writer itself has no equivalent flag gate. Its queue and ordering relative to the mapped upload remain open.
- `FUN_00125950` forms an MSCALF command with an argument-supplied immediate at `0x00125954–0x00125960` and calls a generic tag writer. An aligned immediate J/JAL scan in EE `.text` found no direct caller of this wrapper. Indirect calls remain possible.

## Reproduce

1. Verify the boot ELF SHA-256 is `ecdac5741e092099e08834ea16b785cdfd70bc750855caa6c4dd28fc689cb6b1`. The loaded ELF segment maps guest `0x00100000` to file offset `0x1000`. Subtract `0x000FF000` to convert the listed file-backed guest addresses to file offsets. The field at `0x002A62CC` is a runtime address.
2. Open the saved Ghidra R5900 analysis described in the [function map](function-map.md). At the producer and consumer sites, check the references to `0x00257138` and `0x002A62CC`. Confirm the compared value, the branch target `0x00110678`, and both direct edges into the launch builder.
3. Follow the fall-through stores to tag offsets 0, 8, and 12. Decode DMA tag ID and QWC from offset 0, then decode VIF command ID and immediate of each upper word. Repeat for the separate writer at `0x00110E20`. Treat immediate J/JAL scans as direct edges only.

The local read-only listing audit is `ps2-function-map/output/vu-launch-audit.txt` in the same scratch tree as the function-map export. Its SHA-256 is `cdc2b61291182b0656bb77a5015526e078da0175e34e647db381183a5454e6b2`. The audit, original payload, and unfiltered disassembly are local artifacts.
