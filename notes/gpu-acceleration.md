# CPU and GPU work for the Windows port

**Release priority.** Verify [image, sound and sustained speed](#acceptance) on the current playable build. Keep the CPU renderer as reference and fallback. Revisit the [native geometry trial](#native-geometry-trial) when profiling identifies a graphics bottleneck or the user requests it. Separate geometry, packet generation, rasterization and presentation costs. Share captures and serialize timed runs.

## Budget

The target is 59.94 guest fields/s, or 16.683 ms per guest field. One displayed frame can cover multiple fields. Count guest progress even when the window refreshes or reuses an image.

| Retained control | Fields | Wall | Time allowed at target | Required speedup | Wall in VU calls | Remaining ms/field if VU were free |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pier, 17520→17560 | 40 | 10.9699 s | 0.667 s | 16.44× | 9.8725 s | 27.44 |
| Bedroom, 24280→24480 | 200 | 28.2781 s | 3.337 s | 8.47× | 16.7218 s | 57.78 |

These are separate retained observations from the [project baseline](../AGENTS.md#vu1-performance-and-session-continuity). The last column holds everything else fixed. It is a limit for a VU-only change, not an estimate of a GPU gain. Other pier recordings have different elapsed times. Never join their counters to this row.

The bedroom spent **83.61 ms/field inside VU calls**. If those spans remain unchanged and serial, even removing every other expense leaves about 12 fields/s. About 6.59 s of GameThread wall time was off CPU over the same 200 fields. That may overlap VU work. The two measured VIF capacity and fence counters both summed to zero. This narrows the search, but misses contention, presentation locks, driver waits and memory traffic. Neither the GS worker's busy percentage nor GPU utilization answers how much time can be saved.

### What the RTX 4050 can change

**Observed on the Ryzen 7 7435HS and RTX 4050 Laptop.** The [local Vulkan check](development-tools.md#local-gpu-tools) returned 64/64 expected values. The native pier log sampled 60 host FPS while the guest advanced at 3.6 fields/s. Track both clocks. The installed tools have yet to establish a gameplay gain.

**Throughput model.** Following [Amdahl's law](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html), split each control into recorded VU wall time `V` and the remaining time `R = wall − V`. With speed factors `a` and `b`, modeled guest fields/s equal `fields / (V/a + R/b)`. This assumes fixed work and overlap. The remainder includes non-graphics work. Treat these as sensitivity checks, never as expected GPU gains.

| Hypothetical change | Pier fields/s | Bedroom fields/s |
| --- | ---: | ---: |
| Retained control | 3.65 | 7.07 |
| All remaining work 5× faster, VU unchanged | 3.96 | 10.51 |
| All remaining work free, VU unchanged | 4.05 | 11.96 |
| VU 10× faster, remaining work 2× faster | 26.04 | 26.84 |
| VU 20× faster, remaining work 4× faster | 52.08 | 53.69 |

**Independent input check.** Compare the first observed samples at each endpoint with Cross held in both controller buffers. In `local/room-motion-20261215/walk-exact-cross/pad.jsonl`, PCSX2 sequence 30088→30146 took 0.9683911 s. In `local/native-start-20261214/bedroom-dma-guard-movement/native-movement-early.jsonl`, native sequence 24194→24252 took 8.1434488 s. The same 58 guest poll increments took 8.41× as long. This measures one movement phase. Verify graphics, audio and sustained field timing separately.

### Reproduce the bedroom numbers

This read-only calculation uses the existing local movement capture. Field labels on `late-vif` mark individual fields in [24280, 24480). The verifier sums 20-field intervals **ending** at 24300 through 24480. Keep those conventions separate. The diagnostic run that stopped at 17445 supplies no room samples.

```powershell
@'
import json, re
from pathlib import Path

run = Path("local/native-start-20261214/bedroom-dma-guard-movement")
record = json.loads((run / "verified-gameplay-early.json").read_text(encoding="utf-8-sig"))
a, b = record["first_field"], record["last_field"]
assert (a, b) == (24280, 24480)
assert record["identity"]["runner_sha256"].lower().startswith("c7e0f7c3")
by_field = {}
for line in (run / "stderr.log").open(errors="replace"):
    if not line.startswith("[late-vif] "):
        continue
    row = dict(re.findall(r"(\w+)=(\d+)", line))
    f = int(row["field"])
    if a <= f < b:
        assert f not in by_field
        by_field[f] = row
assert sorted(by_field) == list(range(a, b))
print("wall seconds", record["measured_seconds"])
for key in ("vu_us", "vu_calls", "capacity_us", "fence_us"):
    print(key, sum(int(row[key]) for row in by_field.values()))
'@ | python -B -
if ($LASTEXITCODE) { throw 'Incomplete or different capture' }
```

Expected totals are 28.2781 seconds, 16,721,833 VU microseconds, 33,600 calls and two zero waits. That is 168 VU calls per field. The same recording contains 33,240 calls across 40 pier fields. Per-call CPU→GPU→CPU round trips would put hundreds of dependencies in a single field. Test bulk, independent work first.

## First experiment

**Would a faster rasterizer let the guest advance sooner?** Use the [shared pier case](development-tools.md#shared-pier-case) to measure the downstream portion of the [architecture trial](performance-research.md#pier-architecture-trial). Identify CPU raster work, driver work or synchronization that delays the guest. A GS replay begins after VU1 packet generation and cannot measure savings from bypassing it. Keep [ordered replay](#ordered-trace-experiment) available for comparison. Match the executable, inputs, isolated card, window size, power settings and driver. Separate diagnostic and throughput runs.

1. **Start with saved evidence.** The handoff's older title-screen profiles around fields 750–751 showed costly texture/depth alias checks and uploads. Later fixes changed those costs. Inspect the current patched build before relying on those numbers. The wooded and pier measurements put more pressure on VU1. The ferry needs its own timing and audio check.
2. **Collect the cheap counters.** The inspected CPU backend checks for the presence of `PS2X_GS_STATS` once. Set it to `1` only in the diagnostic child, and leave it **unset** for controls. Confirm the actual runner emits `[gsstats]`. Its roughly five-second totals rank draw types, flush reasons, texture work and idle time. They cannot resolve a short field interval exactly.
3. **Align the timeline.** Reuse guest markers and the [thread observer](development-tools.md#cpu). For each chosen window record the EE thread, GS worker and presentation thread IDs, field range, QPC times, enqueue and completion sequence, queue depth, reason for each wait, bytes uploaded/read back, and the field actually shown. Split capture/VRAM copy, display conversion, host frame copy, texture upload, draw and swap. If existing counters are insufficient, add only the missing timestamps to a bounded in-memory ring and drain it outside the interval.
4. **Find the dependency.** For each blocked consumer trace back to the producer it needed. Count only the exposed wait on the critical path. A worker can be busy without delaying the game. If GameThread is ready but descheduled, compare quiet runs with different GS worker counts after verifying the effective count. If it is sleeping, identify what wakes it. If it is running inside VU1, optimize that CPU path. Keep the older room interval ending at 24440 as a separate wait investigation.
5. **Measure the host GPU.** In an instrumented GL build bracket upload and draw with [timestamp queries](https://wikis.khronos.org/opengl/GlQueryCounter). Poll [result availability](https://docs.gl/gl3/glGetQueryObject) several frames later. Measure CPU call time and swap blocking separately. Avoid `glFinish`, immediate blocking query reads and per-draw logging. Use [GPUView](https://learn.microsoft.com/en-us/windows-hardware/drivers/display/using-gpuview) for Windows scheduling, or [Nsight Systems OpenGL tracing](https://docs.nvidia.com/nsight-systems/UserGuide/index.html) if available. Check actual trace coverage. A CPU-only WPR capture cannot establish GPU idle time.
6. **Estimate the ceiling before coding.** With wall time `T`, demonstrably removable critical-path time `G` and added exposed costs `C`, the optimistic new time is `T − G + C`. First try `C = 0`. If even that saving is inside repeat noise, keep the CPU path and move on. If attribution is unclear, run a renderer-only comparison before changing production code.

| What repeats above noise | Smallest useful next test | Stop if |
| --- | --- | --- |
| CPU scanout conversion or excessive host copies | Replay the same captured display registers and VRAM through one alternative conversion path. Compare the CPU copy-only baseline first. | Extra traffic or display lag consumes the saving. |
| Costly draw batches, alias flushes or uploads stall a consumer | Replay one ordered segment through the CPU oracle and a GPU prototype. Include completion and transfer costs. | Most work forces a readback or an immediate fallback. |
| Host presentation stalls | Separate swap pacing from upload with the same inputs. Try a bounded upload ring with [fences](https://docs.gl/gl4/glClientWaitSync) if reuse stalls. | The queue merely hides delay or produces stale frames. |
| VU1 or EE work dominates while GS has slack | Continue the [guarded VU work](development-tools.md#gate) and room wait split. Recheck GS after those improve. | The dispatch and synchronization budget exceeds the work removed. |

### Raster worker counts

The fresh runner already has an asynchronous CPU GS thread and persistent raster workers. In `local/ee-replay-turnaround/fresh-runner-source/ps2xRuntime/src/lib/gs/gs_cpu_backend.cpp`, automatic participation caps at eight including the calling thread. The parallel threshold is 16,384 estimated pixels. Texture cache state can force serial work. The launcher's asynchronous mode alone cannot establish how many workers actually drew a batch.

1. Use a graphics-heavy window with proven overlap or exposed waits. Verify the effective participant count and the share of eligible batches. Hold the executable, input, power settings and `PS2X_GS_ASYNC=1` fixed. Keep Windows scheduling unrestricted initially, following [Microsoft's affinity guidance](https://learn.microsoft.com/en-us/windows/win32/procthread/multiple-processors).
2. Compare the current count with `PS2X_GS_THREADS=4` and `2` in separate child processes, omitting duplicate counts. Use `1` to isolate raster parallelism if needed. One participant still allows the asynchronous GS thread. Check results at the same scene boundary.
3. Record guest time, ready time on the limiting thread, queue stalls, worker wakeups, frame tails and output parity. If extra workers add overhead, measure batch size and shared-memory contention before adding another pool. Repeat the best candidate in both orders under [acceptance checks](#acceptance).

## Existing integration points

Source audit used PS2Recomp `a25c97a4284aab547cbf6f50758238c8cf4ac827` and the local patched fixture under `local/gs-ct32-upload-check/ps2xRuntime/`. The fixture and game executable are different artifacts. Check the runner's link map and applied patches before assuming source equivalence.

| Source relative to `ps2xRuntime/` | Implication |
| --- | --- |
| `include/runtime/gs/gs_backend.h` · `GSRasterBackend` | Preserve the frontend and its decoded state. Intercept batches, CLUT changes, transfers, flushes, readback, scanout and completion here. `GSPrimitiveBatch` holds at most three vertices. Aggregate compatible work before submitting to a device. |
| `src/lib/gs/gs_frontend.cpp` · `GS::setRasterBackend` | Backend replacement drains work and snapshots the external 4 MiB GS memory. Select at initialization. Per-draw backend switching would repeatedly pay the handoff cost. |
| `src/lib/gs/gs_cpu_backend.cpp` · `Sync` and `Present` | Async presentation can return from `Sync(Presentation)` without draining the queue. The displayed register snapshot must match the captured memory and tick. Measure the copy and conversion separately. |
| `include/runtime/gs/gs_types.h` · `PresentationFrame` | The current frame owns CPU pixels. A GPU rasterizer that reads back every image for raylib to upload again can lose its advantage. Validate with readback offline, then measure a GPU-resident display path separately. |
| [Queued FINISH patch](../patches/ps2recomp-gs-queued-finish.patch) | The patched backend signals the CSR bit after earlier work completes. The plain upstream interface differs. Submitting a GPU command is too early to signal completion. |

**Proposed offline test before writing shaders.** Record one ordered stream of existing backend calls with immutable arguments, transfer payloads and a complete initial state. Replay it through the CPU backend twice. Verify byte-identical results before benchmarking. For each candidate contiguous segment, count touched physical GS pages, bytes that must return to the CPU, the first consumer and available overlap. Recompute with conservative aliasing. Reject segments whose best case cannot beat the control. This can rule out a costly design without a GPU implementation. A final framebuffer dump alone cannot reconstruct a command stream.

## Texture reuse and batching

**Start with the existing CPU implementation.** The patched fixture under `local/gs-ct32-upload-check/ps2xRuntime/` already has `TexturePageCache`, page snapshots, pending palette generations and batch flush reasons. Inspect `include/runtime/gs/gs_texture_page_cache.h` and `src/lib/gs/gs_cpu_backend.cpp` around lines 1152–1226. Confirm the runner's actual source and link map before extending them.

### Ferry correctness check

In `local/native-start-20261214/ferry-writer-dual-{a,b}/stderr.log`, each run contains 14 textured `[ferry-draw-input]` rows with the same logged texture tuple `6912,16,0,0`, geometry digest and palette field. They produce **seven and eight distinct sample digests**. Target selection alone cannot account for this. The CT32 sprite uses no palette.

1. Align by the exterior cut. At ticks 3179/3177 the samples agree but starting display contents already differ. At 3180/3178 the 5,120-sample hashes differ. This later redraw isolates a test case. The original cause remains open.
2. Reuse `local/ferry-deadline-20261215/deadline-retention/texel-source-probe/`. Confirm trace completeness, then compare phase, UVs, tap addresses, fetched words, safe live words and preceding writes. Treat a potentially overwritten live word as unknown. Do not use a base address or geometry hash alone as proof of reusable content.
3. Predict cache hits while still taking the reference path. Stop on the first false hit. Test indexed textures separately with [palette reload controls](https://israpps.github.io/ps2tek/PS2/GS/Textures.html), palette-only changes and suppressed reloads.

### Ordered trace experiment

**Observed on 21 December 2026.** The CPU upload and palette fixture passed in synchronous and asynchronous modes. The Vulkan residency fixture matched five output words with empty and restored caches. These synthetic tests leave gameplay correctness and performance open. The saved ferry stripe, screenshots and VRAM samples lack a complete command stream.

Capture at the boundary that owns the changed behavior. Use the pinned runner and `local/gpu-coherence/ordered-capture.md` where applicable. [PCSX2's GS dump implementation](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/GS/GSDump.cpp) records initial state, transfers, FIFO reads and field events. Use this pattern for native commands. A trace of OpenGL presentation alone misses the CPU raster work.

**Coverage check, 28 December.** Under `local/testing-accel/`, the `gs-cpu-opt` and `vif1-batch-opt` source files `gs_cpu_backend.cpp` differ. Their `gfx_replay_result.json` records have identical hashes for all five standalone GS test executables. These shared controls do not establish execution of a new backend. Verify the object actually linked and require a branch or backend identifier in a diagnostic run. A synthetic, captured or live result must identify its scope.

**Example to verify.** `gs-cpu-opt/bench_gs_opt.cpp` already exercises shifted bilinear feedback. In `bench_result.json` that case improved only 1.02× while the aggregate improved 3.08×. Before optimizing it for the pier, check the actual draw state, rejection reason, sampled pages and copy counts. If the trace differs, keep a new minimal case for the real input. Apply the same method to uploads, geometry, palette changes and readbacks.

1. Capture the smallest interval containing the producer and the first consumer. For example, the original ferry redraw starts after the field 3168 latch and runs through 3179. For FIFO comparison include retirement at 3191. On another build align by events. Never insert a flush to simplify capture.
2. Save initial physical VRAM, display state, loaded palette and texture page state. Require an idle transfer or capture complete carry and readback state. Record ordered draws, transfer payloads, palette loads and suppressions, flushes, reads, completions and display latches. Reject gaps, overflow and unsupported mutations at the first affected sequence.
3. Replay twice on the matching CPU backend. Compare both with the original capture for exact VRAM, latch and completion order, transfer progress and observed readbacks. Test the comparator with a deliberately wrong palette load order on a palette-sensitive fixture. The CT32 ferry sprite itself has no palette.
4. Only after CPU reproduction, compare a GPU variant on the same inputs. Include waits and transfers. Use [native confirmation](#acceptance) for actual performance. Capture runs are diagnostic.

- **Reuse.** Compare full invalidation on writes with per-page generations. Include relevant format, pitch, sampling state, footprint and the actual loaded palette snapshot. Handle wraparound and aliases by physical bytes. Try sub-page tracking only if false overlaps dominate. Count avoided conversions, tracking CPU time, peak storage and wrong results.
- **Batching.** Count adjacent compatible draws per submission. Preserve order and stop at unresolved dependencies, feedback, palette changes affecting the draw, readback or guest-visible completion. Rank forced splits by reason. If true dependencies dominate, move on.
- **Residency and swizzling.** For a profitable transfer, compare the patched CPU path against one staged upload with GPU layout conversion. Keep the result resident through its consumer. Check fragmented CT32 transfers, VRAM bytes, transfer progress and completion using the [CPU controls](windows-gs-smoke.md#patched-cpu-control). Time preparation, synchronization, display and any forced readback. Preserve CPU fallback.
- **Submission overhead.** When allocations or descriptor updates dominate, reuse compatible descriptors and a bounded per-frame upload buffer. Recycle command pools and buffer regions only after completion. Measure CPU cost before adding recording threads. See [descriptor management](https://docs.vulkan.org/samples/latest/samples/performance/descriptor_management/README.html) and [command buffer usage](https://docs.vulkan.org/samples/latest/samples/performance/command_buffer_usage/README.html).

### Repeated uploads

Four retained runs yielded 352 adjacent field pairs with matching register metadata and 640×448 dimensions. Eight additional pairs lacked complete metadata. Of the valid pairs, 90 had identical active RGBA bytes. On differing pairs, the mean share of changed 32×32 tiles ranged from 62.8% to 76.3% across runs. These sparse captures cannot establish a normal-play duplicate rate or show that the renderer uploaded a duplicate.

First count new content, repeated presents, bytes uploaded and wait time. If redundant uploads occur, test producer-side content versions covering relevant writes, display selection and mode. Reuse only the upload while preserving guest timing and presentation. Compare full and partial uploads including detection and submission costs before adding per-field tile scans. For blocking GL transfers, test a bounded pair of [fenced pixel buffers](https://wikis.khronos.org/opengl/Pixel_Buffer_Object).

## Choosing a GPU path

**Observed on this PC.** The retained movement log identifies an RTX 4050 Laptop GPU, driver 596.21, OpenGL 3.3.0 and 640×448 output. `vulkaninfo` separately reported device API 1.4.329, a 32-lane subgroup, timeline semaphores, 8/16-bit buffer storage and Win32 external memory and semaphore extensions. The reported driver version does not prove SDK installation, full feature compatibility or performance. No integrated GPU was measured. GPUView is under the Windows Performance Toolkit's `gpuview` directory on this PC.

- **Current OpenGL for presentation.** Keep it for profiling. A tightly packed 640×448 RGBA8 buffer is 1.094 MiB. At one per guest field that is 65.56 MiB/s. A complete 4 MiB VRAM mirror transfer per field would be 239.76 MiB/s before any copies back. These are hypothetical payload rates. Measure stall time and actual transferred bytes. [Core compute shaders](https://wikis.khronos.org/opengl/Compute_Shader) require OpenGL 4.3. Do not assume they are available in the recorded 3.3 context.
- **Vulkan compute for an isolated renderer trial.** Prefer this if the trace shows material raster work with enough independence. Use integer addressing, ordered tile lists and a persistent GS memory buffer. The [paraLLEl-GS design analysis](https://themaister.net/blog/2024/07/03/playstation-2-gs-emulation-the-final-frontier-of-vulkan-compute-emulation/) explains page hazards and framebuffer feedback. Its [standalone replayer](https://github.com/Arntzen-Software/parallel-gs) provides a feasibility comparison. Check the exact dump version and subgroup operations. Results are not a hardware-accuracy oracle. Keep this external reference separate from port code.
- **Direct3D 12 for a Windows-specific alternative.** Consider it if Vulkan driver support, tooling or display integration proves limiting. Use [queue fences](https://learn.microsoft.com/en-us/windows/win32/direct3d12/user-mode-heap-synchronization) and [PIX timing captures](https://devblogs.microsoft.com/pix/timing-captures/). [Mapping a D3D12 readback buffer](https://learn.microsoft.com/en-us/windows/win32/direct3d12/readback-data-using-heaps) does not wait for the GPU. Prototype one API at a time.
- **Reference comparisons.** [PCSX2 GSRunner](https://github.com/PCSX2/pcsx2/pull/13751) offers an uncapped `-perf` mode in builds containing that change. Check the actual tool version. Compare the same compatible GS dump and settings across renderers, separate cold shader compilation from steady playback, then recheck in the native route. The native backend stream described above is a different format.

### Shader precompilation and pipeline caching

**Scope.** In the retained `native-door-route-first`, `bedroom-dma-guard-movement` and `native-loop-carry-gate-door` runs, `stdout.log` lines 31–34 show raylib loading its default OpenGL shader program at startup. No later shader compilations were logged. Keep VU1 and replay work active. Apply the following to the first real Vulkan pass. The [local probe](development-tools.md#vulkan-pipeline-probe) measures creation cost only.

1. **Build shaders once.** Compile fixed sources and required variants with `glslc` for the backend's minimum Vulkan target. Run `spirv-val` with the same target and fail the build on errors. Track includes, defines, entry point, compiler version and flags so incremental builds invalidate changed modules. Package the validated [SPIR-V](https://docs.vulkan.org/guide/latest/what_is_spirv.html). The driver can still compile device code during pipeline creation.
2. **Reuse live objects.** Start with the first pass's pipeline. Key each live `VkPipeline` by the shader content, entry points, specialization values, layout and relevant fixed state. For graphics include attachment formats, sample count and blend/depth state. Deduplicate concurrent requests. Keep a small manifest of configurations seen in verified scenes, separate from driver data. Warm frequent configurations during loading. Avoid generating every possible permutation.
3. **Persist locally.** Restore a [Vulkan pipeline cache](https://docs.vulkan.org/guide/latest/pipeline_cache.html) before warmup. Keep the binary in a per-user cache directory outside tracked files. Check size, integrity, format, renderer version, driver, device/vendor and [pipeline cache UUID](https://docs.vulkan.org/refpages/latest/refpages/source/VkPipelineCacheHeaderVersionOne.html). Ignore missing, incompatible or corrupt data and retry with an empty cache on rejection. Once writers finish, save through a temporary file and atomically replace the previous cache. Never distribute a workstation's cache as portable shader code.
4. **Handle first use correctly.** Prepare known pipelines before their draws. If misses stall the render thread, [compile asynchronously](https://developer.nvidia.com/blog/vulkan-dos-donts/) with bounded CPU work. Where enabled, [compile-required control](https://docs.vulkan.org/refpages/latest/refpages/source/VkPipelineCreateFlagBits.html) can detect a request needing compilation. Use a verified general shader while a specialization builds, or wait and record the stall. Never skip a draw or switch to stale CPU state. Consider [graphics pipeline libraries](https://docs.vulkan.org/samples/latest/samples/extensions/graphics_pipeline_library/README.html) only for measured graphics variant costs.
5. **Verify on real content.** Compare fresh processes with empty and restored application caches in both orders on identical inputs. Keep driver cache conditions fixed and disclose them. Test a missing variant, changed shader and truncated cache. Record startup to first playable field, [valid cache hit feedback](https://docs.vulkan.org/refpages/latest/refpages/source/VkPipelineCreationFeedbackFlagBits.html), compilation time, first-use stalls, p50/p95 frame time and steady guest fields/s. Apply the same [correctness checks](#acceptance) to cached and uncached paths. Check that background compilation does not starve VU1 or audio.

**Later options.** If rare variants still cause measured stalls, compare a [general fallback shader](https://docs.godotengine.org/en/stable/tutorials/performance/pipeline_compilations.html) with [specialization constants](https://docs.vulkan.org/samples/latest/samples/performance/specialization_constants/README.html) for frequent modes. Keep fast-changing values in ordinary data. Verify identical output and measure GPU time as well as compilation latency. Graphics pipeline libraries only apply to graphics pipelines. Defer [explicit pipeline binaries](https://docs.vulkan.org/features/latest/features/proposals/VK_KHR_pipeline_binary.html) until ordinary caching leaves a demonstrated load-time or storage problem.

### CPU and GPU overlap

1. Keep EE, IOP, audio, input, VIF, VU architectural state, GIF arbitration and guest event ordering on the CPU. The CPU prepares the next independent batch while the GPU completes already-issued work. Start with one queue and a two-slot ring with explicit completion values. Reuse a slot only when its last reader has finished. Two slots do not authorize two extra fields of input latency.
2. Prove one narrowly defined segment first, such as opaque untextured CT32 rectangles on disjoint targets. Preserve command order within a tile. Handle uploads, palette generations, framebuffer and depth aliases, swizzled pages, wrapping and masked writes conservatively. A format change does not make overlapping physical bytes independent.
3. Keep one authoritative version of each changed region. Before an unsupported operation, resolve the entire affected state in order. If that is impossible, replay the **whole offline segment** on CPU from the saved state. Never silently continue with stale CPU bytes. Start with opt-in, whole-run selection and CPU default. No mid-game switching until transfer, CLUT, pending commands, registers and memory can all be reconciled.
4. Use [Vulkan synchronization examples](https://docs.vulkan.org/guide/latest/synchronization_examples.html) for transfer→compute, compute→compute and compute→host visibility. Use barriers within a queue, semaphores between queues and completion checks for host consumption. Respect noncoherent mapped-memory flush/invalidate requirements. Avoid device-wide waits per draw. Preserve guest-visible FINISH order, local-to-host reads, resets and snapshot semantics.
5. For a successful raster prototype, test a same-API display path or [external memory and synchronization](https://docs.vulkan.org/guide/latest/extensions/external.html) with proven support on **both** APIs and the same adapter. Vulkan Win32 extensions alone do not establish GL interoperability. Compare against a readback control, including copy time, frame age and presentation blocking. Test [shared-memory and discrete devices](https://docs.vulkan.org/guide/latest/memory_allocation.html) separately.
6. Check [queue timestamp width](https://docs.vulkan.org/refpages/latest/refpages/source/VkQueueFamilyProperties.html) and [timestamp period](https://docs.vulkan.org/samples/latest/samples/api/timestamp_queries/README.html). This adapter reported 32 and 64 valid bits across queues and a 1 ns period. A 32-bit counter wraps in about 4.295 seconds. Use short same-queue deltas, handle wrapping and reject ambiguous intervals. Use [calibrated timestamps](https://docs.vulkan.org/refpages/latest/refpages/source/VK_KHR_calibrated_timestamps.html) to correlate host and device clocks where supported. Add a second queue only after the timeline shows useful overlap.

### VU1 is a separate decision

Keep the interpreter as the reference for the [whole-operation test](performance-research.md#whole-operation-test). Before changing scheduling, trace from each VU launch to its first dependent register read, VIF overwrite, memory conflict, PATH1 consumer or interrupt. Measure the independent CPU work in that interval. [PCSX2's MTVU source](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/MTVU.cpp) illustrates a CPU worker with explicit synchronization. Its timing assumptions need validation against this title.

At 831 calls per pier field the entire 16.683 ms budget averages about 20 µs per call before any other work. Avoid a dispatch and readback per invocation. If a complete transformation or lighting pass is independent, compare a batched shader against its captured CPU outputs and include synchronization costs. [OpenGOAL's terrain work](https://opengoal.dev/docs/porting-info/drawable_and_tfrag/porting_tfrag/) illustrates extracting a whole graphics operation. Its performance does not predict this title's results.

Consider a GPU VU experiment only if a trace demonstrates many independent invocations with enough work to amortize upload, dispatch, completion and state reconciliation. Start offline. Prove exact bit results including signed zero, denormals, saturation and flags, pending pipeline state, budget splits and cycle-stamped PATH1 order. [Vulkan float controls](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceFloatControlsProperties.html) describe device capabilities. They cannot establish PS2 parity. If the first consumer immediately needs the result, keep that chain on CPU.

### Native geometry trial

**First prove where the bytes go.** In the [joined pier case](development-tools.md#shared-pier-case), the recorder filled eight slots with MSCNT sequences 2–9. The short `0x0530` fixture came from attempt 407 of that entry, sequence 479, PATH1 cycle 287761125. Its `pier-gs-479-287761125.bin` is missing. Exact interpreter packet replay still leaves GS acceptance, draw order and VRAM unverified.

On the next necessary diagnostic, verify that the selected recorder in `local/shared-pier-replacement/gs/receipt-selected/` is linked. For this matched route only, set `PS2X_PIER_GS_ATTEMPT=407` in the diagnostic child. Use `python -B local/shared-pier-replacement/gs/receipt-selected/check-selected.py <new-run-directory> --attempt 407` from the port root after normal exit. Reidentify the target if inputs or build change. The attempt is a selection hint. Verify actual image, caller, sequence, field, cycle and bytes in the new run. A different selected call cannot fill the old gap. The checker establishes accepted bytes and first queued draws for the selected `0x0530` only. Check `0x0288` separately.

**Decide whether to bypass packets.** Trace the first read of each written range through the following batch and fallback. Include overlapping framebuffer, depth, texture and palette addresses, copied cache pages, readback, FIFO status and completion events. [ParaLLEl-GS's hazard analysis](https://themaister.net/blog/2024/07/03/playstation-2-gs-emulation-the-final-frontier-of-vulkan-compute-emulation/) describes texture feedback that explicit flush commands alone can miss. Preserve the existing packet path whenever a reader or ordering constraint remains unresolved. A matching screenshot cannot clear this check.

For a stable repeated packet family, consider preparing static geometry once and moving a verified transform to the GPU. [OpenGOAL's terrain port](https://www.opengoal.dev/docs/porting-info/drawable_and_tfrag/porting_tfrag/) used reference renderers before offline conversion. [Unleashed Recompiled](https://github.com/hedge-dev/UnleashedRecomp#high-performance-renderer) describes parallel resource and shader preparation. Apply those ideas only where a matching input, version and render state guarantee reuse. Keep generated assets local and retain the CPU path for dynamic data or unsupported effects.

1. **Trace before choosing a pass.** Follow one recurring EE call through DMA ranges, VIF input, VU1 state, PATH1 packets and GS draws to the first consumer. Check register and memory reads, feedback, interrupts, FIFO order and completion times. If the game requires packet bytes, try a [native CPU routine](performance-research.md#vu1-replacement-options) feeding the existing GS. If it reads intermediate state, end a compiled region at the first observation.
2. **Guard entry.** Identify the code image, input layout, draw state and supported effects. Track writes to reusable geometry, textures and palettes. Refresh dynamic inputs each batch. On a mismatch or unknown dependency, take the original path before changing guest state or submitting any work. Preserve observable writes, guest clocks, packet order and synchronization.
3. **Compare offline.** Run the reference, candidate and forced fallback from identical snapshots. Check vertices, attributes, ordered register effects and packet contents wherever observable, then compare RGBA and full VRAM. Change one guarded input to verify rejection before any side effect. Follow an accepted batch with a fallback and check the next consumer for stale state. [OpenGOAL's shadow renderer](https://opengoal.dev/blog/progress-report-may-2023/) and [SoulCalibur III's direct draws](https://github.com/TheBozos/SoulCaliburIII_Recomp/blob/main/RECOMP_NOTES.md) illustrate two ways to isolate graphics work.
4. **Time one change.** Gate the pass independently. Keep unrelated VU modes, scheduler and renderer settings fixed. Include decoding, batching, transfers, waits, readback and fallback in end-to-end guest time. Avoid a GPU round trip per call. Require [acceptance](#acceptance) and a second workload with different inputs before widening coverage. If the pass fails, record the first mismatch or blocking dependency and retain the reference.

## Visual regression isolation

Reuse one ordered capture when display and rendering symptoms overlap. Align the guest state before attributing a difference. Include clean fields before and after the fault, both field parities and a repeated control. Preserve input polls, guest tick, display register changes, framebuffer choice, draw order, transfers and completion order. [PCSX2 GS dumps](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/GS/GSDump.cpp) retain field and register events. [Mesa trace testing](https://docs.mesa3d.org/ci/local-traces.html) demonstrates replay with checksums. Reuse the [ordered replay](#ordered-trace-experiment) and keep local captures private.

**Find the first differing stage.** Compare the same work on a trusted control and candidate. Label the first mismatch and narrow the interval before changing a later stage.

| Observation | Investigate first | Independent check |
| --- | --- | --- |
| Geometry, colors, texture coordinates or draw state already differ | VU1 outputs, VIF and GIF decoding, PATH1 ordering or lost state across batches | Replay a different packet using the same operation. Compare the next consumer. |
| Packets match but raster output differs | Scalar versus vector interpolation, perspective division, texture addressing, palette state, shading, blending, depth, dithering and write masks | Vary triangle X alignment and span length across SIMD lanes and tails. Check edge pixels, neighboring primitives and a different texture. |
| Raster output matches but displayed fields differ | Feedback, flush order, asynchronous completion, buffer selection and display latch | Compare synchronous and asynchronous output across consecutive odd and even fields, including repeated buffers and a transition. |
| Native scanout matches but the window flickers | Uploaded source tick, texture updates, interlace handling, scaling and host presentation | Trace presented tick and parity against the expected sequence. Distinguish deliberate repeats or fades from accidental stale, black, missing or reordered fields. |

Use the launcher's effective settings. Confirm each toggle actually controls the branch before testing it. For example isolate `PS2X_GS_ASYNC`, `PS2X_FAST_GS_RASTER`, `PS2X_FAST_PATH1`, `PS2X_FAST_GIF_DECODE` or `PS2X_VU1_FAST_MATH` at the relevant stage. A compiled-in optimization needs a matched control build. Preserve exact arithmetic. If only a combination fails, use [interaction checks](development-tools.md#coverage-by-behavior). Restore the intended configuration for acceptance.

**Use comparable references.** Match event, pose, guest field, field parity, display region, pixel format, color range and deinterlacing. [PCSX2 display processing](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/GS/Renderers/Common/GSRenderer.cpp#L146-L224) can change field offsets. Compare lossless native-size outputs before host scaling. Treat a crop, best shift, tolerance or similar scene as a diagnostic only. If the references cannot be aligned, mark the comparison inconclusive. Never tune a color, coordinate or field offset to a single screenshot.

Test the comparator with a changed pixel and an intentionally repeated or swapped changing field. Store the first bad field, differing pixel count, small diagnostic region and full-frame result. An isolated screenshot cannot prove flicker is fixed. Require the [same behavior on an independent input](development-tools.md#coverage-by-behavior) before enabling the shared fix.

## Graphics worker verification

Test queue submission and wakeup policies together in the smallest backend harness. Use [explicit mode combinations](development-tools.md#combinatorial-testing) in fresh processes. Verify the linked backend, successful fast-path reservation or actual fallback, notification decision, worker progress and FINISH visibility at the caller. An enabled option alone cannot show that the queue took that path.

Force legal [wait and submission orders](development-tools.md#release-and-concurrency-checks) with bounded synchronization in the test harness. Check completion before any later drain that could hide a missed wakeup. Track every submission through completion or documented cancellation. Suppress a known completion and require the exact failure. Distinguish a watchdog exit from the expected rejection. Preserve unconstrained stress and a clean integrated run for promotion.

## Ordered visual and audio evidence

Use one guest timeline for [offline verification](development-tools.md#offline-checks-before-a-replay). Bind each observation to the launch, input cursor, guest event, field parity and exact source-sample range. Keep the original PS2 reference, emulator comparisons and earlier native results separately identified.

- **Video.** Compare every required field before host scaling. Record display latch, source buffer, active region, stride and format. Keep blank and repeated fields in order even when they share stored pixels. Compare full VRAM and registers at required boundaries. Never align away an unexpected repeat, skip or swap.
- **Audio.** Use actual source cursors and guest-clock positions. Compare equal-length PCM in channel order before resampling, independent of callback chunk sizes. Check silence, cue timing, transitions and drift. Retain [playback accounting](#audio-accounting) separately. Test a one-sample shift and delayed cue as well as a changed sample.
- **Storage.** Compare in bounded buffers. Preserve the first mismatch and surrounding context. Deduplicate identical payloads only while retaining every observation and its timing. Verify lossless round trips. Digests can locate differences. Missing bytes required for a new comparison need recapture. Reject gaps, overwrites and truncated tails, including the same omission in both runs.

Recheck the complete planned sequence after changing a comparator. Keep similarity scores diagnostic. Require [independent acceptance evidence](#acceptance) for original-game parity and clean real-time performance.

## Restoring graphics and audio

Apply the [native state transfer rules](performance-research.md#native-state-transfer) to the linked backend and actual audio path. A model of either device can test a serializer in isolation. Live qualification requires output from the native renderer and mixer after reconstruction.

**Check coverage before comparing.** Declare required field IDs, field parity, dimensions, pixel format, register and VRAM captures, audio format and sample boundaries in the [test plan](development-tools.md#evidence-required-for-a-pass). Require actual output buffers, the expected byte lengths and verified digests from every run. Reject a shared missing frame, blank digest or missing samples even if every result agrees. Silent PCM still contains frames. A planned audio-free interval needs independent evidence and cannot certify sound continuity. Zero underruns alone cannot prove playback.

- **Freeze at an ordered boundary.** Stop submissions from every producer, including staged packets and host presentation. Record the target sequence, verify completion of work due at that instant and account for pending batches, in-flight raster tasks, readbacks and display latches. In the async CPU path, `Flush()` and `Sync(Presentation)` can return without waiting. A queue wait covers its observed target only. Reject a boundary that requires completing future guest work.
- **Reconstruct the first visible field.** Preserve GS registers, VRAM, transfer carry, FIFOs, palette state, copied texture pages, generations, framebuffer selection and field parity. Rebuild host resources without losing guest-visible stale copies. A VRAM-only restore can sample the wrong texture. Test an omitted copied page, a changed palette and reordered presentation. Compare the first fields and subsequent draw on both parities.
- **Reconstruct the first audible sample.** Quiesce the callback without blocking it on producer locks. Preserve decoder and mixer state, source cursor, ring contents, resampling phase, pending samples and clock relationships. Recreate the host device and verify the first sample, cue timing and A/V sync across restart. Detect a dropped or duplicated sample. Use [queue accounting](#audio-accounting) and keep muted or headless checks separate from playback acceptance.

## Acceptance

- **Visual target.** Use the original PS2 release as the reference for menus, gameplay, effects, movies and transitions. Record the reference source and settings. Align inputs, guest field, field parity, resolution and display region. Compare lossless output before host scaling or enhancements. Require zero differing pixels for directly comparable captures. Keep the first differing field and image diff. Label emulator comparisons and CPU fallback checks separately. Tolerances can locate a scene but cannot certify an exact match.
- **Audio target.** Match the original PS2 music, dialogue, sound effects, channel balance, cue timing and loops. Check audio against video at the start and end of each sequence and across transitions to catch drift. For directly comparable digital captures, align by guest event and field, record the source sample rate, format and channel order, then compare PCM before host resampling. Require equal frame counts and bit-exact samples over the entire interval. Preserve the first differing sample and its guest field. A match against an earlier port build establishes regression coverage only.
- **Playback.** Require zero underruns and zero dropped audio frames from the start of playback through the end of each release test, including transitions. Report [whole-run counts and window deltas](#audio-accounting) separately. A clean window cannot clear earlier losses. Check playback even when source PCM matches.
- **Combined result.** Verify visuals, audio and sustained speed on the same build, rendering path and quality settings. Use separate capture and clean timing runs on the same workload. Track which cases passed all three checks. Keep missing or incomparable evidence open.
- **Synthetic control.** Run the [four headless graphics tests](windows-gs-smoke.md#patched-cpu-control). A future backend must actually be selected and identified in the test. The current CT32 test constructs the CPU backend directly. Add an early-FINISH negative case, partial transfers, CLUT changes, texture/depth feedback and forced fallback before trusting a new path.
- **Offline comparison.** Match display registers and actual source tick, exact RGBA, full VRAM at selected boundaries, transfer state and completion order. Stop at the first mismatching command and preserve its smallest reproducer. Debug readbacks count as diagnostic overhead. Use [validation layers](https://docs.vulkan.org/guide/latest/validation_overview.html) for correctness and separate release runs for timing.
- **Gameplay comparison.** Repeat the control to estimate noise. Compare CPU/GPU and GPU/CPU orders with identical guest input, starting card, settings and checkpoints. Measure critical-path wall time, guest fields/s, host frame p50/p95, 20-field intervals, input-to-display age, CPU/GPU time, peak memory, source PCM and underruns. Report cold startup separately. Reject a faster renderer that slows guest progress, delays input, regresses audio, drops required fields or fails another scene.
- **Full speed.** Require sustained 59.94 guest fields/s with correct pacing, responsive controls and continuous audio through representative gameplay, cutscenes and transitions. Verify ordinary diary save and reload independently. A faster title screen or a successful GPU test alone establishes neither playability nor full speed.

Record the result and next decision in the [handoff format](../AGENTS.md#recover-interrupted-port-work). Keep captures, driver traces, dumps and generated artifacts local.

### Audio accounting

Apply these checks to each backend and to changes in guest clocks, decoding, scheduling and presentation. Use a shared guest anchor and host time interval. Snapshot related counters together at a settled boundary. Report startup, steady playback, transitions and totals through the final drain. Keep pre-roll visible and identify when playback begins.

- Count source frames offered and the actual write result. Verify `offered = accepted + rejected` and `opening queue + accepted = consumed + trimmed + discarded on reset + closing queue`. Use source-frame units on both sides. Track any source data lost before submission separately.
- Count device frames requested, rendered and replaced by starvation silence. Separate rebuffer silence from intentional silence in the source. Record underrun events, missing frames, queue depth, rate changes and drift. Compare device and source clocks in their own units. On WASAPI use [device position with its frequency](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudioclock-getposition) when available. Keep [blocking calls, allocation and logging outside the callback](https://portaudio.com/docs/v19-doxydocs/writing_a_callback.html).
- Replay a startup burst, partial write, wraparound, steady state, starvation, recovery and reset offline. Force a missing or duplicated frame and require detection. Verify order, sample identity at nominal rate and the first audible cue. Test timing through transitions and pitch after rate changes. Preserve all required audio. Never hide a deficit by resetting counters, discarding startup or slowing playback.
- When the queue empties, compare source frames per guest field, guest fields/s and callback demand. Distinguish a sustained production deficit from burstiness, queue loss or a late callback. Recheck delivery even after guest speed recovers.
