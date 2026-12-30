# AGENTS.md — PS2 Windows Port

Keep the **PS2 Windows Port** checkout across accounts. Check [Antigravity setup](ANTIGRAVITY.md#open-the-existing-project) once if applicable. Load linked sections on demand. Use local `HANDOFF.md` for live state and [README](README.md) for pinned inputs.

## First decision on every resume

**Finish the playable Windows port first.** Unless the user sets another scope, pick the most consequential unresolved [release requirement](#goal-and-current-baseline). Fix a player-visible defect or verify a missing milestone on the actual candidate. Prioritize save integrity, boot and progression blockers, then input, audiovisual fidelity and sustained performance. If one check needs the player, keep it open and advance another release requirement.

Use existing tools. Defer new test infrastructure, checkpoint experiments and workflow benchmarks unless a specific release decision is blocked or the user requests them. Make the smallest change needed for that decision, verify it and return to the port. Preserve mandatory correctness and release checks.

1. Scope and pauses survive handover. Status and docs need no jobs. Once per restart [check edits, ignored inputs, owners and queues](notes/development-tools.md#resume). Recover the last complete entry, every action and newer constraints without clipping. Refresh changes before acting. Missing evidence is unknown. For a clean clone use [native startup](notes/native-startup.md).
2. Match manifests, inputs and outputs. Follow live owners, preserve partial runs and repeat only missing work. [Reuse build trees](notes/development-tools.md#resume-an-interrupted-build), generated C++, PCH and logs. Never force reuse by copying objects or touching timestamps.
3. State decision, control and gap. Aim for a useful verdict in 60 seconds including queue, build and analysis. A timeout or skipped check is inconclusive.

## Continue through benchmarks

During authorized work [checkpoint](#recover-interrupted-port-work) before long jobs. Continue independent work or use bounded waits. Read deltas and first failures. Use [independent progress signals](notes/development-tools.md#progress-and-timeouts). Separate deadlines from stalls. Verify exits and outputs. Skip duplicates and unchanged updates. After each fix retain its regression. Reassess open risks and measured costs. Take the next unblocked task in scope until the goal is met, paused, blocked or session-limited.

## Goal and current baseline

**100% visual and audio parity with the original PS2 game at native Windows x64 performance.** One build and configuration must sustain **59.94 guest fields/s** with correct pacing and responsive input. Match aligned PS2 references, zero differing pixels and bit-exact source PCM where directly comparable. Verify music, dialogue, effects, video sync and timing with zero underruns or dropped audio frames. Never sacrifice guest work or fidelity. Similarity and older builds cannot certify parity.

Deliver buildable C++ for `SCPS_150.26` with build and launch instructions. Statically recompile EE, link `ps2xRuntime` and `ps2xIOP`. Pin PS2Recomp `a25c97a4284aab547cbf6f50758238c8cf4ac827` and record changes. Use the owner's `../my ps2 game.iso` or local extraction. Verify standalone launch, missing-disc diagnostic, CPU fallback, menus, gameplay, cutscenes, controller, ordinary diary save and cold reload on the owner's PC. Exclude emulator, BIOS, captures and profiling tools from release.

Prioritize [verified gaps](notes/performance-research.md#playtest-priorities) at full speed. Fix shared behavior for all eligible callers. Guard on real preconditions and retain fallback. Never key production fixes by room, character, texture ID, replay or field. Scenes are fixtures. Separate enhancements.

## Edit and verification

- [Select by dependency](notes/development-tools.md#offline-test-selection). [Validate each result](notes/development-tools.md#evidence-required-for-a-pass) against independent expectations before comparing. Empty, stale, reused-as-fresh or incomplete evidence cannot pass. [Cache only verified deterministic results](notes/development-tools.md#reusing-offline-results).
- Use [existing offline checks](notes/development-tools.md#offline-checks-before-a-replay) when they cover the change. Exercise changed code through its first consumer. Go straight to the [shortest real playtest](notes/development-tools.md#when-to-play) when the question requires it.
- [Test interactions](notes/development-tools.md#combinatorial-testing) by behavior. Require observed modes, branch hits and effects for every planned case. Keep known failures, guard boundaries, fault checks and [Release lifetimes](notes/development-tools.md#release-and-concurrency-checks).
- Collect compatible observations together. If using diagnostic checkpoints, require [four independent runs](notes/development-tools.md#runtime-replay-verification) and [exact build identity](notes/development-tools.md#checkpoint-reuse-across-builds). Keep ordinary save and cold reload independent.
- [Isolate development builds](notes/performance-research.md#development-link-experiment). Verify equivalent work and distinguish estimates, diagnostics and clean gameplay speed.
- Count offered, accepted, completed, lost and queued work together. Report startup, steady state, transitions and totals. Check [source and playback](notes/gpu-acceleration.md#audio-accounting) independently.

### When to replace guest work

Preserve working paths. Avoid rewrites or engine migrations. Check [dispatch coverage](notes/development-tools.md#dispatch-coverage) and [replacement safeguards](notes/development-tools.md#runtime-change-checklist). Guard before effects, preserve time, order, live state and guest arithmetic. Keep the original callable. Never fabricate success.

## Language and lower-end hardware

Prioritize lower-end PCs and integrated GPUs at PS2 resolution. Measure [completed guest fields per wall second](notes/performance-research.md#real-time-play-and-pcsx2-comparisons) separately from window FPS. Limit claims to tested workloads. Require equivalent work and [matched output](notes/gpu-acceleration.md#visual-regression-isolation). Keep profiling separate. Confirm gains above noise in both orders and a second workload. Reprofile regressions.

### CPU and GPU work

Rank [recoverable wall time](notes/performance-research.md#choosing-the-next-bottleneck). Keep one authority for guest time and event order. Follow the [runtime checklist](notes/development-tools.md#runtime-change-checklist) before changing scheduling, GPU or translated code. Preserve CPU support.

### VU1 performance and session continuity

Profile against 16.683 ms/field. Prefer [whole operations](notes/performance-research.md#whole-operation-test) when dominant. Retain interpreter fallback. Keep loop carry and the [clock shortcut](notes/performance-research.md#fresh-runner-ferry) off by default. Avoid global fast math.

## Organized identities

Identity 1 coordinates scope, pins, builds, integration, verification, GitHub, handoff and timing. Identity 2 owns hash-bound reverse engineering, IOP and source evidence. Identity 3 owns runtime, rendering, I/O and performance. Roles may change at handoff.

### Parallel performance work

On explicit resume use three parallel workers for [port completion](ANTIGRAVITY.md#gameplay-and-parity) when available. Reuse owners, one writer per file, isolated outputs. Share captures. Without delegation record roles and proceed locally.

Use [compact briefs](notes/development-tools.md#compact-worker-briefs), fresh context when possible and follow-up deltas. Report decisive values, first mismatch, evidence, limit and next step. Surface blockers immediately. Reassign by evidence. Verify isolated and combined changes before [promotion](notes/development-tools.md#coverage-by-behavior). Never multiply gains.

### Agent capabilities

[Model preferences](notes/development-tools.md#model-preferences) apply only in Codex. Script mechanical checks.

## Milestone and handoff format

Record one decision, control, scope, result, mismatch and next check. Distinguish observed, inferred and unknown. Label evidence by artifact, source, build/test, runtime or third party. Link build, settings, inputs, phase and correctness with timings. For [hard blockers](notes/development-tools.md#hard-blockers) share the finding, limit and falsifier. Reuse while assumptions match.

## Tools and project workflow

Use [indexed tools](notes/development-tools.md#source-and-binary-lookups) and verify hashes, active patches and callers. Prefer Context Mode and ProjectMem when connected. Run `pjm brief` once at the root. Use `ps2-windows-port` for MCP writes here. Fall back to local search and handoff. Exclude secrets and raw logs. Never edit generated memory logs.

Within authorization verify identity and private [remote](https://github.com/veyvern/boku2-windows-port). Use `veyvern` or authorized `heavenlytalisman` for milestones. Stage explicit reviewed paths, commit and push verified units only within scope. Keep disc data, firmware, saves, credentials and generated evidence local.

## Shared checkout and replay coordination

- One timing owner across sessions for workflow, native and PCSX2. Check queues and exclude competing load. Count nested work once and mark unexplained time. Parallel correctness checks need separate inputs and outputs.
- Before integration verify control, fix, affected checks and [all five matching Release IOP suites](notes/development-tools.md#build-and-regression-checks). Follow [patch order](notes/native-startup.md) and name the predecessor. Docs need links, commands and claim checks only.
- Use fresh isolated copies of the same card beside each verified ELF. Preserve the original and verify the open. Test ordinary diary save and cold reload separately.

## Recover interrupted port work

Coordinator appends [one complete entry](notes/development-tools.md#writing-the-next-checkpoint) before long jobs, at decisions or interruption. Include every outstanding constraint, owner, queue and next check. Link commands and hashes. Skip heartbeat entries.

```text
## Resume YYYY-MM-DD HH:mm ±HH:MM — [v2] <topic>
Goal — objective, authorization and pauses
Proof — verified result or rejection, first gap and evidence locator
Owners — active and queued jobs, roles and timing owner or none
Next — first unfinished check per task, locator and pass or stop conditions
<!-- end-resume -->
```

After a switch reconcile owners and warnings, collect results, preserve [valid comparison arms](notes/performance-research.md#interrupted-benchmarks), retry in a fresh directory, check drift and restore only unclaimed work.
