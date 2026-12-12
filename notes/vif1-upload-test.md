# VIF1 D1 RET-tag MPG regression

**Result — passed.** On Windows x64, MSVC 19.51.36246.0 Release built the fixture and CTest passed 1/1 test with four scenarios. The executable compiles seven unmodified runtime translation units directly from [PS2Recomp `a25c97a`](https://github.com/ran-j/PS2Recomp/tree/a25c97a4284aab547cbf6f50758238c8cf4ac827). All seven and the runtime's 34 headers matched the source archive byte for byte. The archive comment matched the pin and its SHA-256 was `074ad7e5941e02605402190c7da569e3c74cb96d8c069b9018158bd71f45751a`.

## Cases

| Case | Checked result |
| --- | --- |
| TTE enabled, empty-stack RET | MPG in the second upper tag word reads two synthetic instructions from the inline payload. Other VU1 code bytes keep their sentinel. A decoy tag placed after the payload has no effect. |
| TTE disabled, empty-stack RET | The tag's MPG has no effect. The quadword consists of synthetic no-op words as VIF input, and all VU1 code bytes and the code generation counter retain their initial values. |
| TTE enabled, ASR0 set | The RET payload is processed before the END tag at the return address. Both intended uploads land in their assigned slots, and the decoy tag has no effect. |
| TTE enabled, full transfer geometry | A generated RET packet uses 986 inline quadwords, with the first MPG in the upper tag half and seven subsequent MPG words in the payload. All eight ranges match after writing 1,965 synthetic microinstructions. Bytes outside the destinations retain their sentinel. |

The fixture checks the whole 16 KiB of VU1 code RAM and the exact number of code-generation updates. The three focused cases also verify D1 start, address-stack, QWC, and completion status. [Fixture source](../tests/vif1-upload/vif1_upload_test.cpp) · [Static packet cross-check](ps2recomp-support.md#exact-vif1-dma-packet-cross-check)

## Reproduce

From the project root on Windows, point at an unmodified source tree of the pinned upstream revision. This focused target needs CMake and the Visual Studio C++ desktop toolchain. It builds out of tree and has no external package fetch. The recorded run used the Visual Studio 18 generator and bundled CMake.

```powershell
$upstream = 'C:/path/to/PS2Recomp-at-a25c97a'
$build = Join-Path $env:TEMP 'vif1-upload-test'
cmake -S tests/vif1-upload -B $build -G 'Visual Studio 18 2026' -A x64 "-DPS2RECOMP_SOURCE=$upstream"
cmake --build $build --config Release
ctest --test-dir $build -C Release --output-on-failure --verbose
```

The captured MSBuild run emitted warning MSB8029 about incremental builds under the Windows temporary directory. A fresh out-of-tree directory is suitable for an independent repeat.

## Boundary

The fixture uses generated data and exercises D1 chain processing plus the VIF1 upload in the linked upstream code. The title's actual D1 configuration and subsequent microprogram launch need their own evidence. The fixture leaves the uploaded words unexecuted. It provides no rendering parity, frame-time, memory-budget, or integrated-GPU performance measurements.
