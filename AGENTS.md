# AGENTS.md — PS2 Windows Port

Open the existing **PS2 Windows Port** Git root. In Antigravity read `ANTIGRAVITY.md` once if present. Use the newest `## Resume` in this root's `HANDOFF.md` for current state. A handover does not lift a pause. Use [README.md](README.md) for pinned inputs and [development tools](notes/development-tools.md) for procedures.

## First decision on every resume

1. Apply current user scope and any pause first. The coordinator checks [branch, dirty paths, newest local `## Resume` and owners](notes/development-tools.md#resume) once. Use the same checkout across accounts. For status only, verify the relevant result or owner and report changes without starting jobs. If context is missing, search older entries by run label or topic. Skip historical quick starts. On a clean clone, use [native startup](notes/native-startup.md) and tracked tests. Treat absent local evidence as unknown.
2. Match the run manifest and actual outputs. **Verified** → reuse. **Live or queued** → follow the owner. **Partial** → preserve the prefix, identify the missing interval. **Absent** → reproduce only the necessary prerequisite. [Reuse the build tree](notes/development-tools.md#resume-an-interrupted-build), generated C++, PCH and tracking logs. Never force reuse by copying objects or touching timestamps.
3. State the decision, control and evidence gap. Follow the [edit and verification workflow](notes/development-tools.md#edit-and-verification-workflow) for every subsystem. Target a useful first verdict in 60 seconds. Count build, queue and analysis time. A timeout or skipped check is inconclusive.

## Continue through benchmarks

During authorized port work, [checkpoint](#recover-interrupted-port-work) before long jobs and keep the turn active. Do independent work or wait for completion with a bounded timeout suited to the next expected event. Inspect only changed output, the first failure or the missing endpoint. A timeout alone proves nothing. Avoid duplicate launches and repeated unchanged status reports.

Verify exit, required artifacts and comparisons. Advance immediately to the next authorized milestone. On failure preserve evidence, isolate the first mismatch and recover or continue another unblocked task. Stop only for completion, user pause, a genuine blocker or a session limit. Save the next step before yielding when possible.

## Goal and current baseline

**Release goal — 100% visual and audio parity with the original PS2 game at native Windows x64 performance.** The same build and settings must sustain 59.94 guest fields/s with correct pacing and responsive input. Require zero differing pixels and bit-exact source PCM where directly comparable. Match music, dialogue, sound effects and their timing to the PS2 reference. Keep audio synchronized with video throughout playback with zero underruns and zero dropped audio frames. Never trade fidelity or guest work for speed.

Deliver a buildable C++ Windows x64 port of `SCPS_150.26` with build and launch instructions. Statically recompile EE code and link `ps2xRuntime` and `ps2xIOP`. Load the owner's `../my ps2 game.iso` or local extraction. Verify clean launch without the development checkout or a separate emulator. Keep the missing-disc diagnostic and CPU fallback. Exclude PCSX2, BIOS, profiling tools and captures from the release.

Completion requires working menus, gameplay, cutscenes, audio, controller input, ordinary diary save and cold reload on the owner's PC. Check rendering, audio and timing against the PS2 reference. Preserve known inputs and resolve controller mismatches before comparing routes.

- **Performance first during development.** Keep fast offline checks. Apply the [visual, audio and speed criteria](notes/gpu-acceleration.md#acceptance) to every optimized path. Report verified coverage, remaining differences and untested cases. A matching sample cannot establish game-wide parity. Keep enhancements separate from the original presentation.
- **P0 — Make each iteration trustworthy.** Select tests by [changed behavior and dependencies](notes/development-tools.md#select-tests-by-changed-behavior). Rebuild the smallest valid target. Verify that the selected tests ran against the changed implementation and rejected a known bad input. Missing commands, stale executables and unexercised paths leave coverage open.
- **P0 — Reuse work.** Prefer a focused test, then an ordered subsystem replay, then a [validated checkpoint](notes/performance-research.md#checkpoint-decision) or the shortest live comparison that answers the question. Retain the first divergence as a regression case. Use long routes for named gaps, integration and release checks.
- **Build and test speed.** Isolate development artifacts from Release. [Benchmark old and new workflows](notes/development-tools.md#benchmark-development-turnaround) on matched changes and coverage. Report first verdict, full verification and game speed separately. Preserve cold starts, all required suites and ordinary save and reload.
- **P0 — Native VU1.** Keep the translation and runtime. Rank [whole operations](notes/performance-research.md#whole-operation-test) by caller, inputs and first consumer. Test C++ packet generation offline. Vectorize independent work. Bypass packets only for a proven draw-only pass. Compile safe spans for live state. Retain interpreter fallback.
- **P0 in parallel — CPU.** Test the largest recoverable delay outside VU1. Keep the [clock shortcut](notes/performance-research.md#fresh-runner-ferry) off by default. Counts alone cannot justify it.
- **Multicore execution** — Keep one authority for guest time and event order. Separate simulation from presentation. Give existing workers independent batches with stable inputs, bounded queues and ordered results. Start early and wait at the first dependency. See the [native PC design](notes/performance-research.md#native-pc-multicore-design).
- **Baseline.** PS2Recomp `a25c97a4284aab547cbf6f50758238c8cf4ac827`. Record any new pin. The [fresh pier arrival](notes/native-startup.md#fresh-runner-reaches-the-pier) is verified. Keep [older windows](notes/development-tools.md#gate) separate. Check the latest evidence before claiming fresh bedroom movement, ordinary save or cold reload.

### When to replace guest work

Preserve working paths and avoid a rewrite or engine migration. Check [dispatch coverage](notes/development-tools.md#dispatch-coverage) first. Limit manual analysis to missing targets, measured costs or reproduced failures. A quiet trace cannot establish unused hardware.

- Preserve pre-reboot BIOS services, first IOP reboot module order and original IRX server priority. Use supported fallbacks for unhandled RPCs. Surface unknowns. Never fabricate success or skip guest work.
- Remove redundant work first. For EE replacement verify image, entry, code and calling convention. Prove the measured calls reach a build-specific [override](https://github.com/ran-j/PS2Recomp/wiki/Game-Override-Hooks). Keep generation reproducible.
- Guard before effects. Apply memory writes, status, errors, timing, callbacks and live I/O once. [Compare isolated copies](notes/performance-research.md#native-compatibility-layer), including unsupported inputs. Keep the original callable.

## Language and lower-end hardware

Prioritize lower-end Windows PCs and integrated GPUs at PS2-equivalent resolution. Record device, OS, runtime, backend, scene and settings. Measure frame p50/p95, stalls and peak working set. Claim only tested hardware and workloads. Verify game events, input latency and continuous audio. Measure [completed guest fields per wall second](notes/performance-research.md#real-time-play-and-pcsx2-comparisons) separately from window FPS. Start wider playtests when responsive. Compare PCSX2 separately on matched hardware and settings. A benchmark win is optional for playtesting.

Choose [representative windows](notes/development-tools.md#when-to-play) by measured cost. Reuse [runners and comparators](notes/performance-research.md#7-shorten-the-edit-to-evidence-loop) and matched PCSX2 evidence. Test checkers on good, mismatched and incomplete cases. Reserve local fixes for proven scene-specific causes.

Require equivalent guest work before comparing time. Keep profiling separate. Stop on regression or noise. Confirm survivors beyond variation in both orders, including dispatch, conversion, sync and fallback costs. Check other windows before publishing. Track edit latency and launches avoided separately.

### CPU and GPU work

- The runner uses asynchronous CPU GS rasterization and OpenGL presentation. Separate geometry and packet costs from [raster and presentation](notes/gpu-acceleration.md#first-experiment). Test the largest exposed stall. For raster work start with the [four CPU checks](notes/windows-gs-smoke.md#patched-cpu-control) and an ordered offline `GSRasterBackend` segment. Include readback.
- Use [local GPU tools](notes/development-tools.md#local-gpu-tools) and `PS2X_GS_STATS=1` only in diagnostic children. Time opt-in GPU changes against repeated CPU controls in a clean shell with stats unset, validation and capture off. Link the metrics from the handoff. Require [output, audio, latency and speed checks](notes/gpu-acceleration.md#acceptance). Retain CPU support. Keep VU1 scheduling and visible state on CPU until independence, overlap and exact parity are proven. Avoid per-call GPU waits.
- With the first GPU pass, [compile and validate SPIR-V offline](notes/gpu-acceleration.md#shader-precompilation-and-pipeline-caching), reuse live pipelines, warm observed variants and test empty, restored and invalid local `VkPipelineCache` data. Synthetic results cover preparation only.

### VU1 performance and session continuity

Target **59.94 guest fields/s (16.683 ms/field)**. The [980-field pier recording](notes/performance-research.md#vu1-speedup-scenarios) left 27.84 ms/field outside VU calls. Recompute on the current build. Rank work by recoverable ms/field and report the remaining gap. Label projections separately.

- Keep [loop carry](README.md#performance-checkpoint) off by default. The fresh results varied. [Rejected instruction schedules](notes/performance-research.md#whole-operation-test) and newer whole passes can share addresses. Reopen instruction tuning only for new measured cost or a whole-operation dependency.
- Rank `0x0530` and `0x0288` by current caller and host cost. Use the [short pier sample](notes/development-tools.md#pier-sampling-check) for packets, long variants at both TOP positions for coverage. Verify image, generation, entry, pipeline and budget. Preserve cycles, pending writes and stamped PATH1. Reject before effects or at an exact exit. Test the next interpreter call.
- Preserve [guest arithmetic](notes/performance-research.md#floating-point-changes). Avoid global `/fp:fast`, fast-math and blanket FMA contraction. Verify flags and defer only across proven unobserved intervals with pending tails intact. Add runtime workers only for [measured independent work](notes/performance-research.md#vu1-overlap-test) exceeding queue and synchronization costs. Confirm gains in guest time.

Use the handoff in this repository. Files in the parent workspaces describe earlier work or unrelated projects.

## Organized identities

Use these ownership labels in assignments and handoffs. A single agent may switch roles at a handoff. Keep one writer per file.

- **Identity 1 — senior engineer / coordinator** owns scope, pins, build, integration, shared edits, verification, GitHub, `HANDOFF.md` and the timed slot.
- **Identity 2 — senior reverse engineer** owns hash-bound ELF/IRX maps, addresses, uploads, launches, MMIO and IOP evidence. Report unresolved calls.
- **Identity 3 — senior systems / rendering / performance engineer** uses verified mappings for runtime, DMA, graphics, I/O, movie and pacing tests. Report first divergence and coverage.

### Parallel performance work

After explicit resume use a coordinator and three parallel workers when available. For workflow acceleration, the coordinator records the unchanged baseline first, owns shared integration, serializes measurements and publishes the [comparison table](notes/development-tools.md#benchmark-development-turnaround). Assign separate files and output trees. Without workers use the same order locally.

| Worker | Owns | First deliverable |
| --- | --- | --- |
| Test selection and coverage | Affected callers, harnesses, execution records | Verify commands exist, changed code ran and negative controls fail for the intended reason. Compare selected checks with the full required set. |
| Replay and checkpoints | Deterministic fixtures, state boundaries, input and outputs | Capture a costly behavior. Match a trusted reference offline, verify a second subsystem and isolate missing state before expanding. |
| Builds and reuse | Dependency tracking, generated outputs, incremental compile and link | Measure clean, no-op, implementation and shared-input edits. Prove correct invalidation and recovery after restart. |

Once the workflow is verified, reassign workers to the largest measured CPU or EE delay, [native VU1 operations](notes/performance-research.md#representative-vu1-cases) and [graphics dependencies](notes/gpu-acceleration.md#ordered-trace-experiment). Use the latest evidence to choose tasks. Avoid repeating completed investigations.

Assign each question once. Reuse a worker with only changed inputs, constraints and next check. Start independent workers with fresh context when supported. Send a [self-contained brief](notes/development-tools.md#compact-worker-briefs). Inherit history only if essential context cannot be supplied reliably. Workers use separate outputs and return one finding, evidence locator, limit and next action. Default to a few lines, at most 150 words for routine reports. Surface blockers immediately and preserve safety details.

Use completion notifications or bounded waits. Recheck on a missed milestone, suspected stall, ownership change or user request. Time CPU and VU1 separately, then jointly if both pass. Never multiply gains. Verify a second workload before expanding. Reprofile after each accepted change. Track interpreter fallback reasons and frequency, preserve an offline reference and [revise estimates](notes/performance-research.md#progressive-replacement-plan) from measured effort.

### Agent capabilities

Use the current host's available models and tools. [Codex preferences](notes/development-tools.md#model-preferences) apply only in Codex. Antigravity needs no Codex account, session ID or model selection to follow these instructions. Use scripts for mechanical checks.

## Milestone and handoff format

Keep one question per assignment. Record one decision with its control, result, scope, first mismatch, evidence path and next check. Use the [resume format](#recover-interrupted-port-work) for continuity. Label evidence **static artifact**, **source**, **build/test**, **runtime** or **third-party** and claims **observed**, **inferred** or **unknown**. Include runtime build, scene, settings, phase and correctness with timings in the linked record.

Reuse a blocker answer only while revision, failure and assumptions match. For a new hard blocker, ask what evidence would change the fix. [Search technical and community leads](notes/development-tools.md#hard-blockers) once, verify against source or trace, and share the finding, limit and falsifier.

## Tools and project workflow

- Use [source and binary tools](notes/development-tools.md#source-and-binary-lookups) where available. Verify hashes before reusing addresses. Match active patches to indexed sources. Trace callers and check focused behavior.
- Prefer Context Mode and ProjectMem when connected. Run `pjm brief` once at the port root on resume. On this PC use `ps2-windows-port` for MCP writes. If unavailable, use local search and the handoff. Do not edit generated memory logs. Keep secrets and raw logs out. Return only decisive counters, the first mismatch and a locator.
- Within current authorization, the coordinator verifies account, commit identity and remote for private [veyvern/boku2-windows-port](https://github.com/veyvern/boku2-windows-port). Use `veyvern` or the authorized `heavenlytalisman` milestone account. Stage explicit project-owned paths and commit and push reviewed changes in small verified units. Keep disc data, firmware, saves, credentials and generated evidence local.

## Shared checkout and replay coordination

- Use one timing owner across sessions for workflow, native and PCSX2 benchmarks. Check queued jobs first. Keep competing builds and heavy tests off the machine during measurement. Include the normal build in an edit-to-verdict measurement. Independent correctness tests may run concurrently on isolated inputs and outputs.
- Demonstrate the regression on control and fix. Before integration run affected checks and [all five matching Release IOP suites](notes/development-tools.md#build-and-regression-checks). Follow [patch order](notes/native-startup.md) and name the predecessor. For docs verify links, commands and claims without game replays.
- Use a fresh copy of the same `mc0.ps2` beside each verified ELF. Preserve the original and verify the open. Align input by guest poll. Verify the expected scene after ordinary cold reload.
- Count nested work once, mark unexplained time and distinguish running, ready and waiting. Missing required captures leave a comparison incomplete.

## Recover interrupted port work

The coordinator appends a short, self-contained entry to local `HANDOFF.md` before a long job, at a decision or before interruption. Refresh open jobs and queued dependencies even when unchanged. Keep full commands, hashes and details in linked artifacts. Include any missing essentials inline. Skip heartbeat entries.

```text
## Resume YYYY-MM-DD HH:mm ±HH:MM — <topic>
Goal — current objective, user constraints, pause or scope limits
Proof — last verified result, decision or rejection, manifest and evidence path
Owners — open roles, active or queued labels, owner records, timing slot or none
Next — first unfinished check per open task, command or locator, pass and stop conditions
```

After an account switch, restart or context loss, [reconcile disk and live ownership](notes/development-tools.md#resume) before acting. Preserve complete arms of [interrupted comparisons](notes/performance-research.md#interrupted-benchmarks). Use a fresh directory for retries and recheck controls for drift. Collect finished results, confirm ownership and resume unclaimed tasks from verified evidence. Restore requested parallel roles when available. If delegation is unavailable, record open roles, continue the highest-value local check and avoid retrying the same limit.
