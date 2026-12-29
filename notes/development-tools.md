# Boku 2 development tools

Use the section that answers the current question. Commands assume PowerShell at the port root. The inventory and saved-run audit below are from **20 December 2026** on the original workstation. Paths under `local/` are ignored and machine-specific. On another PC start from the [build and reproduction notes](../README.md#reproduce-the-checks). A missing scratch file means the check is unavailable there.

## Resume

For Antigravity, start with the [local project and access check](../ANTIGRAVITY.md). On any host, use the existing checkout, latest user scope and last complete local checkpoint. Shell handles, worker IDs and chat history may be unavailable. A process can outlive the previous agent.

**Coordinator, once per resume.** Reuse current facts already in context. This prints the last appended checkpoint even when several headings share a date. The older quick start is historical.

```powershell
git --no-optional-locks status --short --branch
git log -1 --format='%h %cs %s'
if (Test-Path -LiteralPath HANDOFF.md -PathType Leaf) {
    $latest = Select-String -LiteralPath HANDOFF.md -Encoding utf8 -Pattern '^## Resume ' |
        Select-Object -Last 1
    if ($latest) {
        Get-Content -LiteralPath HANDOFF.md -Encoding utf8 |
            Select-Object -Skip ($latest.LineNumber - 1) -First 12
    }
}
```

- **Check for gaps.** If the entry is partial, lacks open tasks or exceeds the excerpt, read only the missing lines or search by literal label. For example, `Select-String -LiteralPath HANDOFF.md -SimpleMatch 'pier-combined-b' -Encoding utf8 | Select-Object -Last 1 LineNumber, Line`. Substitute the actual label. Follow its manifest and any newer run results. If the file or heading is missing, inspect the relevant run directory and live owners first. Absence of a report leaves the outcome unknown.
- **Reconcile ownership.** Check `ownership.json` or the recorded executable path, PID and creation time for the runner **and** its launcher. Include queued observers, scheduled comparisons, reference jobs and build owners. Check worker ID, status and output path separately. A session number, stale PID or quiet log cannot establish ownership. Before claiming a slot recheck that nobody owns or is preparing that work. If uncertain, analyze saved evidence while resolving ownership.
- **Live.** Read the last event or output timestamp. Wait for completion or the expected milestone and read only what changed. Sample twice if a stall is suspected. Slow fields alone cannot establish a hang. No competing benchmark, duplicate watcher or repeated agent relaunch.
- **Exited.** Match revision and dirty inputs, manifest, settings, work interval, required captures, exit status and comparator output. A newer complete result can supersede a stale “running” entry. Preserve partial directories, label unknown exits and find the first missing check. Never release a dependent step solely because a PID disappeared. Follow [build recovery](#resume-an-interrupted-build) for unfinished targets.
- **Different checkout.** Verify the project root and active rules. [Antigravity](https://antigravity.google/docs/rules/) and [Codex](https://developers.openai.com/codex/guides/agents-md/) discover instructions differently. Keep one shared root `AGENTS.md`. Local handoffs, untracked notes, private inputs and builds do not travel with an account. Re-establish missing facts from the matching checkout and tracked reproduction steps.

### Writing the next checkpoint

Use the [four-line handoff](../AGENTS.md#recover-interrupted-port-work) as a short current summary, usually under 150 words. End each complete entry with `Next —`. If interrupted mid-entry, recover missing fields from the preceding checkpoint and reconcile them with disk. Carry forward unresolved blockers, pending comparisons, queues and active user constraints. Record changed facts once, with one short line per extra open task. Omit finished worker chatter and repeated history. Preserve essential safety and correctness details even if longer.

1. Before launching, record scope, target, control, command or script, unique run path, expected endpoint and stop conditions. Link the existing manifest for revision, dirty inputs, build paths, toolchain, ELF, runner and IOP hashes, mode, route and card. Keep exact values in the entry if no durable reference exists.
2. Save process identities and queue dependencies as soon as known. Keep stage exits, first divergences and verification outputs in the run directory. If interrupted between checkpoints, compare those files with the last entry before retrying. A pending task must never depend on access to a previous chat.
3. On a decision or before a switch, leave the exact next check for each open task. Mark unavailable roles and identify the timing owner. Include a rejected option and its reason when a future worker might repeat it. A past command alone cannot authorize a new action.

## Compact worker briefs

Delegate independent work as soon as its inputs are clear. The coordinator owns shared discovery and integration. For a fresh worker, send only what it cannot reliably infer from its scoped instructions. Include user constraints that exist only in chat.

```text
Role and decision — <port root>, <identity and lane>, <one question>
Evidence — <manifest or run label>, <path plus heading, symbol or failing event>, <verified starting result>
Scope — <constraints>, <owned files or read-only>, <output path>, <timing owner>
Check — <control and expected signal>, <first mismatch or stop condition>
Return — <result and locator>, <limit or blocker>, <next action>
```

Reuse an available worker. For a follow-up send the changed inputs, unresolved question and changed constraints. If context was lost, restore the short brief from disk. Verify the old owner is gone before replacing it. A worker reads its assigned evidence and relevant rules directly. Skip repeating the coordinator's inventory unless an input changed or conflicts.

- Divide by decision. One worker extracts a shared trace. Peers read its summary and inspect raw evidence only for a discrepancy or independent validation. Keep parallel workers busy on other unblocked tasks during long runs.
- Use scripts for hashes, counts and comparisons. Filter large inputs with Context Mode or local scripts. Return a verdict, decisive values with units, first mismatch and evidence path. Expand only to resolve uncertainty. Avoid copying logs, diffs, entire notes or prior messages into briefs.
- Report once at completion, a decision change or a blocker. Keep routine replies under 150 words. A one-line result is enough when fully supported. The coordinator combines findings once and verifies required outputs before integration.

### Model preferences

The table below records **Codex only** preferences. Under Antigravity use the available model and assign roles by task. When delegating to an independent worker, pass the compact brief and exact output paths. Keep the host handling the existing timed job as its sole owner.

| Role | Model and reasoning |
| --- | --- |
| Identity 1 — coordinator | **GPT-6.2 Sol, Medium** by default. Raise to High for difficult integration or conflicting benchmark results. |
| Identity 2 — reference and source evidence | **GPT-6.2 Sol, Medium** for PCSX2 debugging and trace interpretation. Use **GPT-6.1 Terra** for a narrowly scripted interactive capture when available. |
| Identity 3 — runtime and performance | **GPT-6.2 Sol, High** for native VU1 regions and similarly subtle runtime work. Use Medium for routine implementation and verification. |

Use **GPT-6 Luna** for mechanical work such as filtering logs or comparing hashes. Assign bounded subagents explicitly when requested. If only one model can be selected, use Sol Medium.

Reserve **GPT-6.3 Astra**, if available, for a critical-path mismatch that a focused Sol probe has narrowed but cannot resolve, such as a VU cycle, pending pipeline state, or PATH1 timing mismatch. Give Astra one decision, the last verified result, and the smallest failing case. Return routine work to Sol after resolving the blocker. Record the actual model and reasoning effort in the handoff when they matter. Keep related checks together, report deltas, and save the checkpoint before quota runs out. See the [Codex model guide](https://developers.openai.com/codex/models).

### Shared pier case

Reuse `local/shared-pier-replacement/runs/pier-joined-1/` for the [pier trial](performance-research.md#pier-architecture-trial). The coordinator owns the manifest, build and single timed slot. Give each [worker](../AGENTS.md#parallel-performance-work) a separate output directory. Read the latest handoff first. A newer verified capture supersedes these 22 December locators.

1. **Match the event.** Check `result.json`, `opening-observe.jsonl` and `stderr.log` against the runner, input hashes, isolated card and controller route. Fresh arrival was `0x00BFBC20` at field 18550. Capture started at `0x00BFBCA0` at 18660 in scene `0x00260480`, phase 2. The earlier 18496 endpoint and archived field numbers cannot locate the same work reliably.
2. **Reuse both fixtures.** Each directory below contains `capture-in.bin`, `capture-out.bin`, `capture-path1.bin` and `vu0530-code.bin`. Verify the actual image, generation and resume state. Reproduce both in the reference before changing anything.

   | Directory | MSCNT sequence | VIF offset | TOP | Guest cycles | Exit PC |
   | --- | ---: | ---: | ---: | ---: | --- |
   | `fixture-pier-0288-long` | 1 | 468020 | 240 | 3883 | `0x0530` |
   | `fixture-pier-0530-short` | 479 | 1286068 | 436 | 600 | `0x0530` |

   Both row callbacks reported EE PC `0x0020E198`. Identify the submitting EE instruction and DMA tag address separately. Join the VIF range, TOP/ITOP, resume image and incoming pipeline to each output. Neither fixture is a full game checkpoint. The [selected GS receipt](gpu-acceleration.md#native-geometry-trial) is still missing from this run.
3. **Replay the operation offline.** Follow the [whole-operation test](performance-research.md#whole-operation-test). Include the archived long `0x0530` case 4 separately. Reserve another input of the same family for validation. Exercise a forced rejection, an unsupported input and an accepted call followed by ordinary execution. Compare each with its own control. Report the first differing event or exact matches, actual admissions and costs. Request another diagnostic only for a named gap. Combine compatible probes and record edit-to-result time and game launches.
4. **Separate the costs.** For each control record wall ms/field, non-overlapping VU spans, time outside them and the [gap to full speed](performance-research.md#vu1-speedup-scenarios). Within those spans, distinguish running, ready and blocked time. Attribute waits to the producer that delayed progress. Report unresolved time separately. Never add nested PATH1 or overlapping worker time to wall time.
5. **Measure each change.** Compare the VU1 replacement alone and the CPU change alone against the same configuration. Screen each first, then confirm survivors in both orders. If both pass, time them together against the control. In `HANDOFF.md` record the window, admitted share of reference host time, net ms/field saved, guest fields/s, parity, audio and remaining gap to 16.683 ms/field. Keep modeled estimates separate from observed timings.
6. **Reprofile the combined build.** For each workload, separate native draws, native packet generation, compiled regions and interpreter calls. Record remaining interpreter time and the leading fallback reason. Check for work shifted into the EE, graphics queue or readbacks. Compare the new bottleneck with the original one. Update the [planning estimates](performance-research.md#progressive-replacement-plan) only when the measured effort and remaining scope support a revision.

### Pier sampling check

In `local/shared-pier-replacement/vu/ps2_vu1_core.cpp`, the fixture selector accepts exactly 600 cycles for `0x0530` and 3800–3883 for `0x0288`. The respective means in the joined trace are 3,616.6 and 3,767.9 guest cycles. The first fixture is deliberately short. Selecting attempt 407 again only addresses its missing GS receipt.

Across the ten recorded fields, all 717 MSCNT offsets repeated in order. TOP swapped between 240 and 436 at each corresponding position in successive fields. In each field 509 of 716 adjacent pairs had an offset difference of 1,384 and changed TOP. The short fixture's surrounding offsets (+232 then +2,856) with TOP changing then staying fixed occurred at both positions 479 and 483, counting from one. An offset pattern alone cannot identify a call or its packet size.

**Cheap next sample.** On the next required diagnostic, keep the short control. Separately join entry PC, cycles, exclusive host cost and packet size to the repeated patterns. Select a costly long `0x0530` variant by measured contribution. Capture the same position on the adjacent field with opposite TOP and compare with the reference on each input. Hold back a different input for validation. Verify image, submitter, VIF layout and state before grouping. Never use the field number, offset difference or TOP alone as a runtime guard.

<details>
<summary>Reproduce the pattern check from the port root in PowerShell</summary>

```powershell
@'
from collections import defaultdict
from pathlib import Path
import re

log = Path('local/shared-pier-replacement/runs/pier-joined-1/stderr.log').read_text(errors='replace')
rows = defaultdict(list)
for field, offset, top in re.findall(r'\[pier-vif-command\] sequence=\d+ field=(\d+) ee_pc=\w+ offset=(\d+) word=17000000 top=(\d+) itop=0', log):
    rows[int(field)].append((int(offset), int(top)))
assert sorted(rows) == list(range(18660, 18670))
for field in sorted(rows):
    r = rows[field]
    assert len(r) == 717
    assert [o for o, t in r] == [o for o, t in rows[18660]]
    if field > 18660:
        assert all({t, u} == {240, 436} for (_, t), (_, u) in zip(r, rows[field - 1]))
    gaps = [(b - a, t == u) for (a, t), (b, u) in zip(r, r[1:])]
    assert gaps.count((1384, False)) == 509
    hits = [i + 1 for i in range(1, len(gaps)) if gaps[i-1:i+1] == [(232, False), (2856, True)]]
    assert hits == [479, 483]
stats = re.findall(r'\[vu-1068\].*?entry=(\w+) calls=(\d+) rejected=0 .*?class_cycles=(\d+)', log)
assert {pc for pc, _, _ in stats} == {'0530', '0288'}
for pc, calls, cycles in stats:
    print(pc, calls, round(int(cycles) / int(calls), 1))
'@ | python -B -
```

</details>

## Edit and verification workflow

Use this cycle for translator, runtime, renderer, audio, input, save, tooling and build changes. Reuse the current scripts and manifests. The steps below describe what to implement and verify. A listed capability still needs evidence on the active revision.

1. **Define the comparison.** Pin the starting tree, exact edit, toolchain, input and expected result. Record the old procedure before replacing it. Choose an invariant, a known regression and the first downstream consumer that could see a difference.
2. **Select and build.** Map changed paths and generated outputs to consumers using the [table below](#select-tests-by-changed-behavior). Include staged, unstaged, new and deleted inputs, active patches and local overlays. Use the [smallest valid build](#when-the-build-itself-becomes-slow). A clean Git diff alone cannot identify an ignored runner.
3. **Verify coverage.** Match the expected test IDs to actual completions. Record input and executable identities, effective options and proof that the edited branch or fallback executed. Compare with the known-good implementation on identical inputs. Inject an isolated fault and require the expected failure. A stale binary, zero cases, partial selection, wrong failure or absent artifact cannot pass.
4. **Reuse the shortest reproducer.** Start with isolated cases. When behavior crosses a boundary, capture initial state, ordered commands, timing and expected outputs through the next consumer. Replay offline twice. If setup dominates, trial reuse in one process only after reset matches cold results in both orders, including A→B→A. Discard a shortcut if state leaks. Use [runtime checkpoints](performance-research.md#checkpoint-decision) only for compatible state.
5. **Escalate and retain.** Reserve live traversal for a named coverage gap or acceptance. Collect compatible diagnostic cases in one pass. Minimize new failures and retain a stable regression. Keep clean Release performance runs separate from capture. Record the coverage, first mismatch, time and artifact path in the existing result and summarize the decision in the handoff.

### Benchmark development turnaround

The coordinator measures each change separately, then the combined workflow. Compare A (previous procedure) and B (candidate) using identical revision, edit, starting cache conditions, workload endpoints, checks, hardware and power mode. Use isolated equivalent build trees. Never clear the working cache to manufacture a cold baseline.

If automation is broken, time the working manual procedure for the same checks and label that baseline. A fast failure to launch earns no speedup. Save the sample times, commands, hashes, expected and completed test IDs, exit status and coverage evidence in a fresh local run directory. Share one summary table and link the raw evidence from the handoff.

| Paired experiment | Evidence required |
| --- | --- |
| Clean build, warm no-op, one implementation edit, shared header or generator edit | Record each separately. Count generated and rebuilt units, cache hits, relinks and consumer output identity. Repeat a warm edit after reopening the checkout. |
| Focused and shared changes in at least two subsystems | Compare against the trusted full set on passing and deliberately broken inputs. Record skipped work, missing checks and escaped failures. Include a stale executable test. |
| Repeated live approach versus replay or restore | Hold guest inputs, event boundaries and observed outputs fixed. Include capture, restore, validation, warm-up and invalidations. A smaller test earns a separate screening time. |
| End-to-end acceptance | Run the same required Release checks. Include failures, retries, queue time and mandatory live runs. Report one-time setup and expected reuse count. |

Use wall time from applying the edit to the first correct actionable verdict, then to complete verification. Break out queue, generation, compile, link, setup, execution and comparison. Avoid summing overlapping phases. Separate failures from successes and cold from warm. Alternate A/B then B/A for a first comparison. Repeat cheap cases, report raw samples, count, median and range. Label one-off observations provisional. Repeat noisy results before adoption. [Interleaving](https://google.github.io/benchmark/user_guide.html) reduces order bias.

| Edit and test scope | Cache state and runs | First verdict A → B | Complete A → B | Speedup and seconds saved | Coverage, parity, misses and evidence |
| --- | --- | --- | --- | --- | --- |
| Fill from measured runs | Cold or warm, sample count | Median seconds, range | Median seconds, range | Per comparable endpoint | Include the first mismatch or reason a result is incomplete |

Compute speedup as `median(A) / median(B)` separately for each equivalent endpoint. For a repeated workload also compare actual totals including one-time costs. Mark unequal coverage or a broken baseline **incomparable**. Keep a change only if the improvement survives both orders and exceeds observed variation, with no lost checks or new regressions. Never multiply stage gains. Report guest throughput separately.

## Select tests by changed behavior

Aim for one useful verdict within 60 seconds of a routine edit. Reuse matching artifacts, then run the smallest affected check. Time edit to first decision, including build and analysis. Record slow stages separately. A timeout or an unexercised change is inconclusive. Keep [integration checks](../AGENTS.md#shared-checkout-and-replay-coordination) intact.

| Change | First check | When to run the game |
| --- | --- | --- |
| Translator, mapping or runner | [Dispatch coverage](#dispatch-coverage) and matching build tests | Confirm a new baseline or exercise an affected call site |
| Native packet generation or draw before VU1 | [Shared pier case](#shared-pier-case), [guarded pass](gpu-acceleration.md#native-geometry-trial), next consumer and rejection tests | Verify real admissions, output and improved guest time on two workloads |
| VU1 | [Captured cases](performance-research.md#representative-vu1-cases) including budget splits and fallback | Confirm real admissions, output and speed on the shortest representative route |
| Arithmetic or floating-point flags | Isolate the [changed kernel](performance-research.md#floating-point-changes), verify edge cases and check the next reference call | After exact state and packet checks, confirm real coverage, rendering, audio and guest time |
| Scheduling, DMA or I/O | Compare event order, FIFO state, deadlines and the next consumer on retained inputs | Check timing, audio, input and transitions on the affected route |
| Audio or movie | Replay a bounded decode or mixer input. Compare sample count, PCM, timestamps and cursor state | Verify continuous playback, sync and transitions |
| Input or capture timing | Replay guest polls and a deliberately shifted event. Use [short replay](#replay-alignment) when the route is affected | Extend only after both controller buffers, guest phase and output agree |
| Test harness, tooling or build rules | Check good, broken, missing and stale inputs, no-op reuse and dependency invalidation | Run the affected integration checks if generated output or behavior changes |
| Documentation only | Verify links, commands, evidence and consistency with the latest handoff | No gameplay run |
| GS or Vulkan | [Ordered CPU replay](gpu-acceleration.md#ordered-trace-experiment) and the changed renderer on identical inputs | Check display, synchronization and guest time under real load |
| Progression or persistence | [Verified starting state](#gameplay-checkpoints) and a bounded input sequence | Verify the new interaction or a real save and cold reload |

Keep mandatory regressions and save integrity checks. For remaining coverage, choose the route that adds the most relevant untested behaviors per extra second. Count a shared prefix once. A bedroom diagnostic can collect compatible pier evidence on the way. Skip extra observers on clean timing runs. This adapts [LLVM's greedy test selection](https://reviews.llvm.org/D105284) to different replay costs.

Record the starting identity, inputs, behaviors exercised, first mismatch or missing evidence and elapsed time in the existing result. Track time to the first useful answer, long launches per accepted change and failures missed by short tests. When a long run catches a miss, keep that check and extract a smaller regression case. Retain periodic cold starts, day transitions, dialogue, cutscenes, audio and end-to-end progression for release testing.

### Offline test selection

Use `tests/select-tests/select_tests.py` for candidate selection. Expand uncertain dependencies to all affected consumers and keep [mandatory regressions](#build-and-regression-checks). These commands print selections only.

```powershell
$selector = 'tests/select-tests/select_tests.py'
python.exe -B $selector --self-test
if ($LASTEXITCODE) { throw 'Selection rules failed' }
python.exe -B $selector ee-entry-seeds.csv patches/ps2recomp-gs-multi-tri-batch.patch --json
if ($LASTEXITCODE) { throw 'Selection failed' }
```

**Observed 28 December, issue 0028.** Seven mapping scenarios passed, but the example selected missing `checkpoint_trial.py` and `check-dispatch-coverage.py` commands. Resolve each to a verified entry point or report it unavailable. Distinguish runnable offline commands, live work reserved for the coordinator and manual instructions. Add checks for missing, stale, zero and partial executions. The existing checkpoint self-test covers synthetic state only.

For registered tests, compare discovery in the matching configuration with requested and completed names. [CTest](https://cmake.org/cmake/help/v3.31/manual/ctest.1.html) ignores unknown names in `--tests-from-file`. Use `--no-tests=error` for required runs and check every required result, including skipped or disabled tests.

1. **Replay identical inputs.** Run the known-good implementation and candidate on separate copies. Compare returned state, writes, cycles, ordered effects and the next consumer. Check fallback at rejection boundaries. Require a deliberately corrupted result to fail for the intended reason. Record which changed branch actually ran.
2. **Start with retained evidence.** Under `local/whole-vu-operation/`, `vu-agent/runtime-whole/trace-boundary-a.log` records exact exit, next interpreter call and forced fallback. Use `ee-agent/ipu-bulk-scratch/ferry-guest-cycle-offsets.json` to isolate the first deadline difference. From the port root, `local/gpu-coherence/cpu-ordered-replay-result.log` records 18 commands, exact 4 MiB VRAM and rejection of a missing CLUT reload. Rebuild only the affected harness if its inputs changed. Rereading a log alone cannot validate a new implementation.
3. **Keep cases small.** Cluster by executed paths, guest events and cost, following [SimPoint](https://cseweb.ucsd.edu/~calder/simpoint/). Keep a fast example for each behavior, a heavy case and every unique regression. Preserve rare fallbacks even if their timing weight is small. Use [coverage-guided input reduction](https://llvm.org/docs/LibFuzzer.html#options) on isolated components when coverage stalls. For stateful input or save logic, generate [bounded action sequences](https://hypothesis.readthedocs.io/en/latest/stateful.html) on disposable copies. Keep the shortest reproducer.
4. **Escalate for a named gap.** Use a [verified restart boundary](performance-research.md#checkpoint-decision) or shortest live route for interactions that need multiple subsystems. Keep full progression for milestone and release checks. Never infer game speed from a kernel timer or waive integration checks.

**Planning targets.** Aim for 1–5 s for a focused check and a useful first verdict within 60 s of a routine edit. Try 1–3 min for a suitably short native comparison. These are targets, never reasons to skip coverage. Use the [paired benchmark](#benchmark-development-turnaround) to establish actual savings.

### When to play

**Pick a behavior, then choose the cheapest way to observe it.** A new location earns time if it exercises a different path, exposes a failure or makes a reusable checkpoint possible. A performance experiment can finish without advancing the story.

| Decision | Enough evidence to proceed | Stop or expand when |
| --- | --- | --- |
| Worth building? | Reuse a captured input or focused test. Check the control, the changed path and fallback if applicable. | The candidate never runs, changes results or cannot save meaningful time. |
| Worth a longer measurement? | One short native comparison with the same starting state and guest inputs. Confirm the work ran, progress and output match, and the gain exceeds control variation. | Stop at the first divergence. A missing sample is inconclusive. Use a longer window only for a named gap. |
| Ready to integrate? | Run the [required tests](../AGENTS.md#shared-checkout-and-replay-coordination), confirm clean timings in both orders and check affected interactions. For changes to shared timing or workers, include a second, different workload to expose ordering problems. | Roll back or keep the candidate disabled on a crash, missing work, changed timing semantics, unexplained output difference, broken input, worse audio or save risk. |
| Ready for wider playtesting? | Once the core loop responds reliably, exercise movement, an interaction and a transition. Verify a diary save and cold reload on a disposable card as soon as the route is usable. | Expand to longer sessions, days, optional content and completion for compatibility and release. A PCSX2 speed comparison can run independently. |

Keep an unrelated existing defect in the handoff with its earliest reproduction, control result and risk. Defer cosmetic polish and optional content checks. If a bug prevents comparing equivalent work, isolate the affected comparison immediately. After a broad test finds a regression, capture the shortest failing input for the next edit.

This adapts [Factorio's small integration scenarios](https://factorio.com/blog/post/fff-60) and [Epic's distinction between smoke and content stress tests](https://dev.epicgames.com/documentation/en-us/unreal-engine/automation-test-framework-in-unreal-engine). [Google's test selection study](https://research.google/pubs/assessing-transition-based-test-selection-algorithms-at-google/) found limits to selection based on recent results. Keep known failures and periodically check paths outside the fastest subset.

### Offline checks before a replay

From the port root on the original PC, these commands reread historical data. Use them to check an analysis change or recover the baseline. Skip them when the same evidence already answers the question.

```powershell
python -B local/ee-replay-turnaround/compare.py --self-test
$check = 'local/ferry-deadline-20261215/deadline-retention/check-retained-replay.py'
$runs = 'local/native-start-20261214'
python -B $check "$runs/fold-deadline-on-first-ferry-A1" "$runs/fold-deadline-on-first-ferry-B1" --fold-deadline 1
```

The first command checks malformed inputs and 697 intervals in each of four CPU logs. The second accepts the historical pair with 343 aligned pictures, zero unmatched and equal aligned PCM. To check that a faster but divergent result is still rejected, reuse the two variables above.

```powershell
python -B $check "$runs/fold-standalone-first-ferry-A1" "$runs/fold-standalone-first-ferry-B1" --fold-deadline 0
```

**Expected rejection.** Require exit 1 **and** the specific report of 17 unmatched pictures out of 342 starting at control field 3183, plus equal aligned PCM. An unrelated exception or missing input proves nothing. These tests check old captures only. Use scene-relative events and the current [ferry requirements](performance-research.md#fresh-runner-ferry) for new builds.

### Dispatch coverage

Finish the pinned runner using the latest verified patch checkpoint. Reuse `local/ee-replay-turnaround/title-overlays.md` and the staged registration checks where available. Compare proven direct dispatch destinations and observed indirect calls with registrations for the active image. Record caller, target, image, dispatch kind and first reproducing input. Separate local branches, aliases, runtime handlers and loaded code from confirmed missing targets. Review ambiguous entries before changing registrations. Never skip an unresolved call to advance a route.

Test the checker against intact data and a scratch copy with one known alias missing. Require it to flag that specific omission. Group related verified fixes into one relink. The [function map](function-map.md) includes executable labels. Report mapped, observed and behaviorally tested targets separately. The 73,861 staged registrations from 21 December give no percentage of game completion. See [PS2Recomp dispatch](https://github.com/ran-j/PS2Recomp) and [N64Recomp overlays](https://github.com/N64Recomp/N64Recomp#overlays).

### Gameplay checkpoints

1. Work on a disposable card copy. Save through the ordinary diary, check the chosen slot, close the process and reload in a fresh native launch. Verify day, scene, progress, input and the next interaction. Measure time saved before using this route. Preserve the original card and use separate copies per branch.
2. For discovery, branch from verified states using bounded actions such as approach, face, interact, cancel and exit. Stop on the expected state change or timeout. Check the actual prompt or dialogue. The PCSX2 red-clock prompt and seated NPC are distinct. Preserve reference slots separately.
3. For comparisons, freeze successful actions into the same guest-poll inputs and assert the intermediate states. Stop at the first divergence. Adaptive steering can hide a regression. Check actual host input separately.
4. Reuse an operation fixture for local iteration. A controller tape reproduces inputs. A reference savestate or verified prefix cannot restore this native runner. When a real save cannot skip the costly prefix, evaluate a [native checkpoint](performance-research.md#checkpoint-decision) against saved development time.

The action model draws on [Eidos-Montréal](https://www.eidosmontreal.com/news/automated-game-testing/) and [Go-Explore](https://arxiv.org/abs/2004.12919).

### Replay alignment

**Alignment example, 26 December.** The failed diary control `pad-short-off-a` captured a fade. After fixing the observation rule, `pad-short-off-b` and `pad-short-off-c` matched over 3,755 VBlanks and both diary images. `pad-short-on-b` passed the comparator against both. Reuse those controls only when inputs, build and settings match. Recheck if the route changes or drift returns. This evidence covers the short prefix. Ordinary save and cold reload require their own test.

1. **Separate observation from input.** In the short diagnostic, define a stable, fully lit prompt using the reference before comparing arms. Look after release poll 1116 and before press 1462 on this tape. Require the same scene, transition and field parity at capture. Use one preselected frame rule for both arms. Keep the RMS limit of 3. If the marker is missing or late, fail with the field and poll. Never delay an input edge, choose the closest picture or loosen the threshold.
2. **Establish repeatability cheaply.** When inputs or capture logic change or controls disagree, compare two short control traces first. Reuse a valid matching control. Inspect the first differing VBlank for both PADMAN reports, sequences, scene and GS CSR parity. For OFF versus ON run `python -B local/whole-vu-operation/gpu-agent/diary-short/check.py compare <off-dir> <on-dir> <tape>` with real paths. Verify through diary exit. A successful wrapper or synthetic check alone cannot clear this step.
3. **Extend only the proven route.** For the pier, set A at the first matching `0x00BFBCA0` MSCNT. Verify fields A+1 to A+11 and the A+6 latched display independently of the later export. For the ferry use the matched 7831–7871 interval. Check nominal and serviced VBlank, EE work, guest and source PCM counts, field parity and actual admissions. Compare ordered graphics, registers, RGBA, VRAM and source PCM where applicable. Preserve the first divergence. Never trim away missing audio or shift endpoints to manufacture a match.
4. **Separate timing.** Only comparable arms support speed claims. Remove diagnostic tracing, retain lightweight identity and work checks, then time serially in both orders. For an unchanged passing prefix, reuse its proof. Repeat a long launch only for a named gap. See [the failed controls](performance-research.md#replay-evidence).

## Gate

**Completed successor, 21 December 2026.** Inspect `local/native-start-20261214/loop-carry-pier-room-audit-resume/` first. See `verified-combined-audit.txt`, `pier-profile-differential.txt`, `verified-door-route.json` and `corridor-exact.png`. Both [VU1 windows](performance-research.md#representative-vu1-cases) completed in audit mode. The door verifier reached field 24760 and the corridor scanout is at 25200. Reuse matching evidence. The zero-issue gate commands below apply only to the disabled candidate. Applying them to an issuing audit would reject a valid run.

### Historical gate procedure

**Observed checkpoint.** The December diagnostic built in 13.769 s. Its last logged field appeared about 18 minutes after the run directory was created. That span includes setup and is not a throughput measurement. Check existing evidence before paying the replay cost again. The original process was absent at inspection. The prefix verified 3000→3460 with 32 guest input transitions. Both logs last indicated 17445. The first requested gate field was 17521. The cause of interruption is unknown.

These commands check retained files without starting a game. Inspect the paths in the manifest locally. Use the actual label if a newer run exists.

```powershell
$diag = 'local/shared-vu-profile-20261215/loop-carry/native-diagnostic'
$run = 'local/native-start-20261214/native-loop-carry-gate-door'
$check = "$diag/check-gate.py"
$log = "$run/stderr.log"
Get-Content $log -Tail 3
Get-Content "$run/stdout.log" -Tail 3
Get-ChildItem "$run/verified*" | Select-Object Name, LastWriteTime
$prefix = Get-Content "$run/verified-prefix.json" -Raw | ConvertFrom-Json
$id = $prefix.identity
if ((Get-FileHash -LiteralPath $id.runner).Hash -ne $id.runner_sha256) { throw 'Runner changed' }
if ((Get-FileHash -LiteralPath $id.iop_library).Hash -ne $id.iop_sha256) { throw 'IOP library changed' }
python -B $check --self-test
if ($LASTEXITCODE) { throw 'Checker failed' }
```

Both hashes matched on inspection. The checker self-test passed. Check the exact window set **separately** from that self-test.

| Evidence present | Command using variables above | Decision |
| --- | --- | --- |
| Only the pier summary has been flushed | `python -B $check $log --pier-only` | Accept only the 17521–17530 checkpoint. This mode expects exactly one window and rejects an extra room summary. |
| Both summaries flushed | `python -B $check $log` | Require 17521–17530 and 24281–24300, reconciled VIF counts, valid rejection accounting and zero issued iterations. |
| Neither, as in the inspected recording | Both commands returned exit 1 with an empty window set | **Incomplete.** Eligibility is unknown. Do not count this as a failed optimization or as zero eligible work. |

**Next authorized run, if still needed**

1. Check for a newer completed result, queued work and the cause of any earlier exit. Reuse the verified diagnostic if its inputs still match. An old prefix cannot restore machine state. Use a fresh label and private copy of the starting card.
2. Reconcile the original launch settings with `local/native-start-20261214/play-bedroom-route.ps1`. The retained plan used guest-sampled input, a movement watch at 24000, the door route and stop field 28000. Record exact command, environment, log paths and process identity at launch. Scope overrides to the child process. Require `PS2X_LOOP_CARRY=gate` and `PS2X_SHARED_VU_PROFILE=17521:17530,24281:24300`, with packed and deadline experiments disabled. Confirm the actual mode marker. The generic replay verifier alone does not arm the door route.
3. Persist prefix proof as soon as it passes, then the pier result before the second summary, then the full result. Run the existing `check-door-route.py` and movement checks on their own evidence. A door result cannot substitute for a timing result.
4. Split resume and execute, and separate `0x0530` from `0x0288`. If eligible work is negligible, rank rejection causes and move to the largest other measured cost. If material, check `audit` parity first. Then use `python -B local/ferry-deadline-20261215/report-shared-deadline.py <prefix> wooded --loop-carry` for the short wooded comparison. Confirm the target is exercised there first. Keep matched inputs, field 2251 RGBA/VRAM, common PCM and audio counters. Reserve full matched off/on and on/off replays for a promising result. A guest-cycle share cannot predict host time saved.

## Shorter replays

**Observed in the completed audit above.** In `stderr.log`, align all 1,227 consecutive 20-field reports ending at 700 through 25220. Sum `[eeprofile] wall` from the first report through the left endpoint for the run-up, then through the right endpoint excluding the left for the test. The rows overlap. These are diagnostic costs, not achievable savings.

| Fields | Run-up | Test | Run-up share |
| --- | ---: | ---: | ---: |
| Wooded 2240–2280 | 65.28 s | 1.448 s | 97.8% |
| Ferry 3160–3200 | 118.07 s | 2.936 s | 97.6% |
| Pier 17520–17560 | 1168.46 s | 10.689 s | 99.1% |
| Bedroom 24240–24440 | 2202.17 s | 13.682 s | 99.4% |

In this audit, fields 3460→17400 took 999.42 s with 281.98 s inside event dispatch. Use the 20-field intervals ending at **7540** and **11900** for median and nearest-rank p95 dispatch cost among 697 reports. Align by behavior again on a new build. Dispatch accounted for 0.11% of pier and 0.22% of bedroom wall time in the windows above. Measure run-up improvements separately from gameplay.

**Separate the run-up from gameplay.** In `local/native-start-20261214/native-loop-carry-gate-door/stderr.log`, fields 3460→17400 took 930.65 s (15.51 min). Across 697 consecutive 20-field reports, GameThread ran for 99.5% of elapsed time. Event dispatch accounted for 265.81 s (28.6%) inside that interval. The 693 sparse `[late-vif]` rows recorded zero VU calls. They cannot rule out VU work between samples. This is a diagnostic result, not a saving estimate.

1. **Reuse recordings.** Inventory the four existing VU fixtures and `local/shared-vu-profile-20261215/loop-carry/candidate/screen.log` before collecting more. Keep representative cases by image hash, entry, resume state, budget and exit. Add a case when an important path or first divergence is missing. Store raw state locally. For each candidate run the reference, candidate and forced fallback on identical inputs. Confirm the comparator detects a deliberately changed output.
2. **Profile the run-up separately.** Align `[eeprofile] wall` with `[ee-host-time] event_dispatch_wall_ms` and `thread_running_ms` for fields 3480 through 17400 in steps of 20. Reject missing or duplicate endpoints. Compare a median dispatch interval with a slow one on the same route. Count callbacks, wakeups, deadline checks and actual work. Separate exclusive scheduler, interrupt, audio and IOP time. Verify event order, cut boundaries, pixels and PCM before accepting any scheduling change. An earlier standalone fold improved speed but failed the picture check.
3. **Spend one long run on multiple questions.** Reuse the [coverage procedure](#gate) and record any missing representative entry states in a separate diagnostic output if compatible. Save evidence incrementally. Confirm short-screen survivors in clean runs with instrumentation off. Use a diary shortcut only after an ordinary cold reload reproduces the scene, input and timing conditions. Report time to a decision and full replay count alongside guest performance.

**Why include an ordinary interval?** Across the four retained logs below, the 70 most expensive of 697 dispatch intervals account for only 11.1–12.2% of dispatch time. Look for recurring work. These wall spans may include other operations. Count nested costs once.

| Run under `local/native-start-20261214/` | Dispatch share of wall | Top 70 share of dispatch |
| --- | ---: | ---: |
| `native-door-route-first` | 28.43% | 11.66% |
| `guarded-vu-two-window` | 28.86% | 11.63% |
| `bedroom-dma-guard-movement` | 26.95% | 12.24% |
| `native-loop-carry-gate-door` | 28.56% | 11.12% |

For the [weighted VU1 comparison](performance-research.md#native-vu1-regions), share a read-only manifest with the VU worker. Record how often each class occurred, the reference cost and the exact input and output paths. Compare the short test with a matched native run before relying on its direction for future screening.

## CPU

### Ferry CPU profile

**Current question.** The [fresh ferry profile](performance-research.md#fresh-runner-ferry) identified `GameThread` as the busy thread. For each new interval confirm thread roles, then separate exclusive running time, ready time and waits. Thread IDs change between runs.

**Short observation.** The [first three ferry samples](#early-ferry-observations) already show slow guest progress in both retained runs. Skip another launch just to reproduce that symptom. For a dedicated profile, arm the thread and cost probes before the ferry. Inspect the first two complete observer intervals. End the dedicated profile once thread identity, an expensive operation and its first dependent consumer are clear. If counts are sparse or costs shift, extend through the missing event. Leave an owned progression run alone.

1. **Reconcile the run.** Under `local/ee-replay-turnaround/fresh-runner-diary-guarded/` check the launcher, process identity, `result.json`, `opening-observe.jsonl`, `stderr.log` and `stdout.log`. At the 14:39 inspection on 21 December, the recorded PID was absent and no terminal JSON was present. Last observed scene sample 14867, performance marker 14949 and upload tick 15019 are distinct signals. Preserve the prefix. Check later handoffs, input fixes and queued jobs before scheduling another run. Leave the exit cause unknown without evidence.
2. **Recompute the sample.** In `ferry-thread-budget.json` pair the first and last entries of `samples`. Subtract `wallMs` and cumulative `cpuMs` for each common thread ID, then divide CPU delta by wall delta. Check all four adjacent pairs for consistency. Use `processCpuMs` separately. Timing of the latest logged guest marker can lag the CPU sample. Do not use those markers to claim field-exact costs.
3. **Capture only missing evidence.** On the next comparable diagnostic, verify runner and IOP hashes, card, scene phase, neutral PADMAN reports and input history. Identify thread roles by matching symbols, entry points or a one-time thread ID marker at each worker's start. Align a short interval around the same ferry phase with field markers and QPC. Check for drift at both ends. Use [WPR/WPA](#windows-performance-recorder-and-analyzer) when available. This recording has `[perf]` but lacks `[eeprofile]`. The observer below needs the latter. If stacks are unavailable, measure bounded per-thread counters at existing subsystem boundaries and leave finer attribution open.
4. **Separate causes.** Check whether the busy thread advances guest work, spins, or serves another thread. Separate running, ready and blocked time. Rank exclusive EE instructions, event dispatch, VIF/DMA, VU1, IOP, CPU raster and presentation costs. Count a producer's work and the consumer waiting on it once. Mark unresolved time. Report sampled estimates separately from measured durations.
5. **Hand off one decision.** Record build, interval, thread role and evidence, wall ms/field, exclusive costs, audio counters, next change and rejection condition. If attribution fails, request the smallest missing observation. Otherwise screen one candidate offline and use clean matched runs in both orders for confirmation.

### Early ferry observations

**Observed in saved logs.** Split each `opening-observe.jsonl` at its third record. Within each recording compare the first two intervals with the remaining intervals. The elapsed seconds start at the first observation, excluding launch, input and travel. The builds differ.

| Run under `local/ee-replay-turnaround/` | First three observations | Remaining sample | Early host FPS | Early underruns |
| --- | --- | --- | ---: | ---: |
| `fresh-runner-diary-guarded` | 4542→5171 in 40.02 s, 15.72 fields/s | 5171→14867 in 605.20 s, 16.02 fields/s | 60 | 211 |
| `fresh-runner-diary-pressure` | 5233→5718 in 29.94 s, 16.20 fields/s | 5718→8998 in 205.14 s, 15.99 fields/s | 60 | 164 |

Reproduce with increasing `field` and `qpc_ns`, active and pending scene `0x00259B10`, phase 2 and both 20-byte PADMAN reports neutral at each sample. Divide the field difference by elapsed QPC seconds. Require unique ordered `[perf] vsync` markers in `stderr.log` at the endpoints. Sum the `audio_underruns` deltas after the first marker through the third observation's marker inclusive. The early windows contain eight and six reports respectively. Each report showed 60 host FPS and underruns.

The observer reads the newest logged field after sampling the process. This can lag guest execution. These estimates show the symptom early. They cannot rank small changes, identify the hot thread, prove matching gameplay or establish a time saving. Use the [matched performance procedure](performance-research.md#real-time-play-and-pcsx2-comparisons) for claims.

### Ferry comparison

**21 December 2026, Ryzen 7 7435HS, eight physical cores and 16 logical processors.** CPU seconds divided by elapsed seconds measures logical processor equivalents. The hottest thread can migrate. The two builds below used different runner and IOP binaries. Their CPU samples are diagnostics only.

| Folder under `local/ee-replay-turnaround/` | Observations | Process CPU | Hottest thread |
| --- | --- | ---: | ---: |
| `fresh-runner-diary-guarded` | Retained five snapshots, 19.968 s, markers 7689–8011 | 1.52 | 99.61% of one logical processor |
| `fresh-runner-diary-pressure` | Live observation, 20.142 s, markers 8508–8829 | 1.45 | 99.68% of one logical processor |

The pressure run had 23 threads at the first observation. Its five markers showed 60 host frames/s alongside roughly 16 guest fields/s and audio underruns. Raw thread snapshots for that second sample were not retained. The 14:52 handoff records an owner-requested stop. Treat its early exit as an interrupted observation. The earlier guarded run has separate evidence.

**Reproduce the address counts.** Read each `stdout.log` in order. Pair each `[run:tick]` with the preceding `[frame:upload]` tick and keep upload ticks from 5500 through 8899. Never equate the two tick counters. The guest PC was in `0x1C0D00–0x1C0DFF` for 65/107 guarded and 66/106 pressure samples. The change in the DMA start counter divided by the difference between the first and last associated upload ticks was about 910 and 911 respectively. Periodic PC samples may overrepresent a loop. They give neither exclusive time nor proof of redundant DMA.

**Next diagnostic.** Match the runner to the process start time. The fresh runtime names its scheduler thread `GameThread`. Reuse the observer's [thread description lookup](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getthreaddescription) and matching symbols. Record thread roles and CPU deltas with QPC bounds. Count visits, changed values, useful callbacks and exclusive work per DMA channel around the candidate addresses. Record the first input or event that changes the outcome before attempting to batch or skip work. Share the same timeline with the [VU1](performance-research.md#vu1-overlap-test) and [graphics](gpu-acceleration.md#raster-worker-counts) workers.

For the [deadline experiment](performance-research.md#fresh-runner-ferry), reuse `local/ee-replay-turnaround/offline-deadline/deadline-count-only/{ferry-count-b,wooded-count-a}/stderr.log`. Compare the `[deadline-count]` and `[deadline-count-bucket]` deltas over the completed intervals. Exclude unfinished `ferry-count-a`. Count-only logs establish frequency. Use a separate profile to measure exclusive time. When scheduling events are unavailable, report wall minus thread CPU as unresolved.

### Older pier and bedroom controls

Use these controls for scene-specific wait attribution. Reproduce the retained pier analysis in seconds from the existing CSV and verifier JSON.

```powershell
$observer = 'local/ee-thread-state-20261216'
$pier = 'local/native-start-20261214/bedroom-thread-budget-recovery'
python -B "$observer/report.py" "$pier/pier-thread-state.csv" "$pier/pier-verified-fields.json"
if ($LASTEXITCODE) { throw 'Observation does not match the replay' }
```

- **Pier 17520→17560** — 11.056 s wall and 11.016 s GameThread CPU. At most about 40 ms of this interval was off CPU. All 56 snapshots saw it running. For this scene prioritize exclusive running stacks.
- **Bedroom 24280→24480** — prior handoff recorded 28.2781 s wall and 21.6875 s GameThread CPU. The 6.5906 s difference needs attribution. Inspect the 20-field bucket ending 24440 first. Do not add those seconds to inclusive VIF or VU spans. The thread could have been descheduled inside either one.
- **Different windows** — `check-replay.ps1` in the observer folder hardcodes the DMA guard executable and a later bedroom interval of **27620→27760**. It also writes files. Do not run it unchanged on the diagnostic. The narrow gate window and the broader CPU window serve different questions.

For a diagnostic route with matching `[eeprofile]` markers, the existing `observe.exe` accepts `PID EXPECTED_EXE STDERR_PROF_LOG FIRST_FIELD LAST_FIELD MAX_SECONDS [INTERVAL_MS]`. Its timeout must be 1–300 seconds. Arm it shortly **before** the measured interval, not at boot. It rejects a missed start. Save stdout to a fresh CSV and keep stderr separate. Match the verifier's exact fields, process start time, thread, executable hash and input history before using `report.py`. It checks the image path and endpoints, not all those identities. Record observer CPU and marker skew. Snapshot counts estimate state frequency, not exact wait duration.

### Windows Performance Recorder and Analyzer

`wpr`, `wpa` and `wpaexporter` were found on PATH. These inspection commands do not start recording.

```powershell
wpr -status
wpr -profiles
wpr -profiledetails CPU
```

The local CPU profile lists `CSwitch`, `ReadyThread` and `SampledProfile`. An earlier capture failed with `0xc5585011`. Profile discovery alone does not prove recording privileges. Use the observer above if recording is unavailable. Avoid repeated attempts on a long replay.

When a short diagnostic trace is authorized and no recorder is active, use [WPR memory mode](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/wpr-command-line-options) with `wpr -start CPU` near the target. Stop only your own recording promptly with `wpr -stop <fresh-local-path.etl>`. Keep traces local. Align to the observed QPC field markers and check for lost events. If clocks cannot be aligned, mark attribution approximate.

| WPA view | Look for on the identified thread | Next decision |
| --- | --- | --- |
| CPU Usage (Precise) | Ready intervals, preemption, wait intervals and the thread that readied it | If ready dominates, repeat under quiet host load. If waiting dominates, follow the waking dependency before changing synchronization. |
| CPU Usage (Sampled) | Exclusive leaf stacks in the matched interval, with matching symbols or the same build's link map | Rank actual CPU hotspots. Keep unresolved addresses separate. Never add parent and child inclusive times. |

See [Microsoft CPU analysis](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/cpu-analysis). Once a table answers the same question repeatedly, save its WPA profile and use [WPAExporter](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/exporter) with `-i`, `-profile` and a separate `-outputfolder`. Compare the first export with the selected WPA interval before automating it.

## Build and regression checks

The current diagnostic recipe `link-native-diagnostic.cmd` compiles one replacement object with MSVC `/O2 /GL` and links with `/LTCG`. It embeds workstation-specific paths. Read it before use. Preserve the map, effective flags and hashes beside each runner. If a generator owns the source, fix the generator and compare regenerated outputs. Reuse objects only with matching includes, flags, toolset, generated inputs and ABI. A class layout or shared-header change can invalidate more than one object.

Discover the installed tools without changing PATH. The inspected build contains the emulator, import, compatibility, import-version and SPU2 tests. Use the directory that built the IOP library under test.

```powershell
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$ctest = & $vswhere -latest -products '*' -find '**\ctest.exe' | Select-Object -First 1
if (-not $ctest) { throw 'Locate CTest in the matching Visual Studio installation' }
$iopBuild = 'local/pad-pressure-20261215/build'
& $ctest --version
& $ctest --test-dir $iopBuild -C Release -N
```

The listing is discovery only. To test a matching Release build, run the focused regression, then all five suites. On 20 December the existing Release binaries passed 5/5 in 1.25 seconds using CTest 4.2.3-msvc3. That check covers those binaries only. Rebuild affected test targets when the linked implementation changes.

```powershell
& $ctest --test-dir $iopBuild -C Release --no-tests=error --output-on-failure
if ($LASTEXITCODE) { throw 'IOP regression or missing tests' }
```

Require five executed passes. Missing, disabled or skipped tests leave the result incomplete. [CTest](https://cmake.org/cmake/help/latest/manual/ctest.1.html) supports `-R` for focused selection. Its [resource locks](https://cmake.org/cmake/help/latest/prop_test/RESOURCE_LOCK.html) do not coordinate independent shell sessions.

### Resume an interrupted build

**Preserve the work on disk.** A change of editor or account on the same PC does not by itself invalidate a build. Keep the exact checkout, source and binary paths, generated files, CMake cache, project files, objects, PCH, libraries, linker state and dependency logs together. Use one writer per build tree. A new clone, Windows profile or toolchain may have different access, paths or inputs. Keep the old tree intact and use an isolated build if compatibility cannot be established.

**Before a long build**, link the existing manifest and ownership record from the [handoff](../AGENTS.md#recover-interrupted-port-work). Keep source and build directories, revision, dirty inputs, toolchain, SDK, generated input hashes, target, configuration, exact command, processes, log and any queued watcher in those records. Save an exit result after each completed stage. A [Windows job](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) can terminate children when the last handle closes. Recover from disk even with a supervisor.

**Inspect first.** This read-only example is for the isolated VU1 candidate. Match the latest handoff before using its paths. Run at the port root. Resolve CMake from the validated cache when the new shell lacks it on PATH.

```powershell
$native = (Resolve-Path -LiteralPath 'local\shared-pier-replacement\vu\candidate\native' -ErrorAction Stop).Path
$tree = Join-Path $native 'build'
$cache = Join-Path $tree 'CMakeCache.txt'
$cmake = (Select-String -LiteralPath $cache -Pattern '^CMAKE_COMMAND:INTERNAL=' -ErrorAction Stop).Line.Split('=', 2)[1]
Select-String -LiteralPath $cache -Pattern '^CMAKE_(GENERATOR|GENERATOR_PLATFORM|HOME_DIRECTORY|CACHEFILE_DIR|CONFIGURATION_TYPES):|^PS2X_(ENABLE_RUNNER_PCH|RUNNER_UNITY_BUILD_BATCH_SIZE|SCCACHE_PROGRAM):'
Get-ChildItem -LiteralPath $native -File | Where-Object { $_.Extension -in '.log', '.json' } |
    Sort-Object LastWriteTime -Descending | Select-Object -First 10 Name, Length, LastWriteTime
Get-Process -Name 'cmake','MSBuild','cl','link','ninja','ps2EntryRunner*','pcsx2*' -ErrorAction SilentlyContinue |
    Select-Object Id, ProcessName, StartTime, CPU, Path
```

1. **Live owner.** Verify PID, start time, binary path and target. Check child processes and the recorded watcher separately. For this run compare `resume-build-1.json`, `wooded-supervisor-resume-1.json` and their logs against the actual CMake and PowerShell processes. A watcher can wait without appearing in the compiler list. Check CPU deltas and file activity across intervals. A quiet compiler or an empty object in progress is insufficient evidence of a hang. Follow the existing owner through post-build checks.
2. **Completed stage.** Validate its exit status, inputs, output identity and checks. Continue with the first missing stage. If status is unknown, ask the build system to bring the target up to date before trusting an old executable. A preserved `pre-wooded.json` marks the start of an overlay. Compare its before/after hashes with the four current source files and inspect the relink log before deciding which binary exists.
3. **Interrupted stage, no live owner.** Confirm `CMAKE_HOME_DIRECTORY` and `CMAKE_CACHEFILE_DIR` match the original source and build paths. Verify the CMake executable, generator, x64 toolset, SDK, settings, generated inputs and intended overlay against the manifest. Keep [affected dependencies](#when-the-build-itself-becomes-slow) visible to the build system. Resume only the unfinished target below when the Release runner is the missing stage. Use a new log per attempt.

```powershell
& $cmake --build $tree --config Release --target ps2EntryRunner
if ($LASTEXITCODE -ne 0) { throw "Runner build failed with exit code $LASTEXITCODE" }
```

The candidate's `prepare.py --stage` requires empty destinations. Its `build.cmd` also runs configuration. Neither is the normal resume command. Avoid cleaning, switching generators in place, restaging the source or forcing timestamps to make a build appear current. Reconfigure deliberately for changed build inputs. Recheck the executable hash, [five matching IOP tests](#build-and-regression-checks) and affected parity tests before timing. Preserve the clean runner before applying diagnostic overlays. If the watcher already owns those steps, let it finish them.

### When the build itself becomes slow

**Development and Release.** Keep the verified Release tree intact. In a separate development output directory, compile a small harness against the actual edited runtime objects. Keep ABI, guest arithmetic, configuration macros and fixture identity consistent. Trial per-file compilation or a separate non-LTCG harness only where measured costs justify it. Compare against Release for correctness and use the production build for game-speed decisions. MSVC [link-time code generation](https://learn.microsoft.com/en-us/cpp/build/reference/ltcg-link-time-code-generation) is incompatible with ordinary incremental linking.

**Reuse across sessions.** Inspect the compiler dependency records, including generated headers. [Ninja supports MSVC include tracking](https://ninja-build.org/manual.html) where already in use. Key reusable outputs by all effective inputs, generation and patch order, compiler and SDK versions, configuration, flags, architecture and relevant environment. Record the linked objects and executable digest. Follow the [declared-input model](https://bazel.build/remote/caching) with local storage. Keep private artifacts on this PC. Invalidate affected consumers on a mismatch and avoid stale fallback. Test a one-file change, transitive header change, unchanged regeneration, stale object and restart before relying on reuse.

**Keep the build incremental.** The retained `fresh-runner-build/CMakeCache.txt` enables [CMake unity builds](https://cmake.org/cmake/help/latest/prop_tgt/UNITY_BUILD.html) with a batch size of 32 for the runner. This combines C++ files for compilation and has no dependency on the Unity game engine. An edit can rebuild the containing batch.

| Changed input | Smallest safe build |
| --- | --- |
| Runtime implementation only, same interface and flags | Rebuild the affected object or batch, its library and the consuming binaries. Reuse generated EE code. |
| Header, layout, compile option or SDK | Rebuild every affected consumer, including precompiled headers and batches. Use a clean build if dependency coverage is uncertain. |
| Disc executable, translator, seed or generation settings | Regenerate affected outputs, including dispatch tables. Use full regeneration when the affected set is unknown. Keep identical outputs unchanged where the generator supports it. |

Use [MSBuild tracking logs](https://learn.microsoft.com/en-us/visualstudio/extensibility/visual-cpp-project-extensibility#tlog-files) and [CMake file dependencies](https://cmake.org/cmake/help/latest/command/add_custom_command.html) to explain unexpected rebuilds or stale objects. Keep the original build tree, including `CL.read`, `CL.write`, `CL.command` and link `.tlog` files. Let MSBuild decide which outputs are current. Never manufacture tracking entries, delete failure markers to force reuse or graft objects from another configuration.

1. Measure generation, compile, link, replay and analysis separately. Compare a no-change build with a one-file edit. If the wrong sources rebuild, collect one private [MSBuild binary log](https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-command-line-reference#switches-for-loggers) by appending `-- '-bl:LogFile=build-probe.binlog;ProjectImports=None'` to an isolated diagnostic build. Use a fresh, private absolute log path in place of the sample filename. Logs may contain paths, environment values and commands. Keep them local.
2. For repeated slow builds, inspect [C++ Build Insights with vcperf](https://learn.microsoft.com/en-us/cpp/build-insights/reference/vcperf-commands?view=msvc-170). The VS 18 installation includes `vcperf.exe`. Where user tracing is already permitted, use the matching developer prompt, a unique session name, and one isolated build between `vcperf /start /noadmin <session>` and `vcperf /stop <session> <new-file.etl>`. Otherwise use phase timings. Keep build traces out of gameplay timings.
3. Keep full `/LTCG` on the tested runner. The [measured warm links](performance-research.md#build-recovery-experiment) showed no wall-time benefit from incremental LTCG. For unchanged layout, reuse verified objects and relink the affected code. If repeated unity recompilation dominates, trial [excluding one frequently edited source](https://cmake.org/cmake/help/latest/prop_sf/SKIP_UNITY_BUILD_INCLUSION.html) in a separate tree. Check batch membership and count the initial rebuild before adopting.
4. Preserve the working generator. Ninja recovered the tested objects. A full migration or compiler cache needs a measured net win with matching Release output. The current Visual Studio build has no working sccache launcher.

## Boot resource check

For an authorized diagnostic boot only, run `& .\local\ee-replay-turnaround\fresh-runner-disc-smoke.ps1 -MeasureResources` from a fresh PowerShell shell. This checks the serial slot and input hashes, creates new empty card directories and records `result.json`, `resources.json` and logs in a new `boot-resources-*` directory. Keep this instrumented boot separate from timing comparisons.

**Observed on 25 December 2026.** In `local/ee-replay-turnaround/boot-resources-20261225-232825/`, the plain runner `5E98F5FE…DC40` passed disc BOOTEND through field 828. The Ryzen 7 7435HS has [no integrated graphics](https://www.amd.com/en/products/processors/laptop/ryzen/7000-series/amd-ryzen-7-7435hs.html). The renderer identified the NVIDIA RTX 4050 Laptop GPU. The USB virtual display is a separate display device.

| Diagnostic | Observed over 12 samples |
| --- | --- |
| CPU | 2.33 logical CPUs on average out of 16. Thread 2200 used 99.36% of one logical CPU over the last 11.72 s. Its role was unconfirmed. |
| System memory | Peak process working set 227.6 MiB, sampled private bytes up to 197.6 MiB, at least 11.79 GiB of RAM available at sample times. |
| GPU | Windows reported up to 10.7 MiB dedicated and 22.3 MiB shared for this PID. The busiest sampled engine was 3D at 6.68% peak. |
| Guest work | Three log intervals reported 54.8, 57.7 and 53.0 guest fields/s. Audio had 1, 0 and 11 underruns. The first interval dropped 14,400 audio frames. |

For a CPU interval divide the change in CPU milliseconds by `1000 * (tick2 - tick1) / tickHz`. Match thread IDs within the same process. GPU counters are [per engine and adapter](https://devblogs.microsoft.com/directx/gpus-in-the-task-manager/). Treat missing readings as unknown. Shared GPU memory can overlap system RAM. Keep these readings separate from guest GS memory and total device capacity.

The boot showed no memory pressure. It cannot establish sustained gameplay speed or rule out growth over time. Correlate the busiest thread with CPU stacks, guest work and audio before changing worker counts or graphics placement. The CPU still rasterizes frames.

## Local GPU tools

On the original workstation the x64 tools and headless check occupy **1.37 GiB** in ignored `local/tools/`. Open a fresh, non-elevated PowerShell at the port root for diagnostics. The following affects only that shell and its children. Use a clean shell for benchmarks.

```powershell
. .\local\tools\Use-Tools.ps1
renderdoccmd.exe version
$helpText = PresentMon-2.6.1-x64.exe --help 2>&1 | Out-String
# This version prints help to stderr and exits 1. Check the banner and flags for this command only.
if ($helpText -notmatch 'PresentMon 2\.6\.1' -or $helpText -notmatch '--process_id') { throw 'Check PresentMon' }
Push-Location .\local\tools\checks
try {
    spirv-val.exe --target-env vulkan1.2 smoke.spv
    if ($LASTEXITCODE) { throw 'Invalid shader' }
    .\smoke.exe
    if ($LASTEXITCODE) { throw 'Compute check failed' }
} finally { Pop-Location }
```

- [LunarG Vulkan SDK](https://vulkan.lunarg.com/doc/view/latest/windows/getting_started.html) 1.4.370.0 used `copy_only=1`. The script adds its Bin directory to [layer discovery](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderLayerInterface.md). MSVC linked the check against the SDK. `glslc --target-env=vulkan1.2 smoke.comp -o smoke.spv` compiled it. With Khronos validation enabled, the RTX 4050 Laptop returned 64/64 correct values. This tests the toolchain only.
- [RenderDoc](https://github.com/baldurk/renderdoc/releases/tag/v1.47) 1.47 was extracted with lessmsi. Run `qrenderdoc.exe` for a single diagnostic frame of the native runner. Keep captures private.
- [PresentMon console](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md) 2.6.1 needs ETW access for a live trace. Use `--process_id` with the verified runner PID, a unique `--session_name`, `--timed 10 --terminate_after_timed` and a fresh local `--output_file`. OpenGL timing fields can be incomplete. Only the CLI was checked. Live capture remains unverified for both tools.

### Vulkan pipeline probe

The ignored workstation directory `local/tools/checks/pipeline-probe/` contains `probe.comp`, `probe.cpp` and `results.md` with the build commands, raw results and fresh seeds for reproduction. Reuse these results before spending another timing slot. Keep validation separate from timing and use fresh seeds to preserve prior cache files.

**Observed on the RTX 4050 Laptop, NVIDIA 596.21.** Six sets of 32 compute specialization variants each used separate record, empty and reload processes. Empty and reload order alternated. The driver cache was left alone. Medians include application cache setup, file reading where applicable and 32 creation calls. They exclude process startup, device setup, shader compilation to SPIR-V and cache writes.

| Measurement | Empty application cache | Restored application cache |
| --- | ---: | ---: |
| Median setup and creation | 345.319 ms | 18.441 ms |
| Application hits with valid feedback | 0/192 | 192/192 |
| Longest creation call | 24.164 ms | 7.776 ms |

The **18.7×** ratio is for this synthetic preparation step. The shader never ran. Across the six empty-cache launches, each had at least one call longer than the 16.683 ms field budget. No restored launch had one. Only a call blocking guest progress or presentation would directly delay that field. Use the [real renderer comparison](gpu-acceleration.md#shader-precompilation-and-pipeline-caching) for gameplay claims.

## Pick a tool by symptom

For GPU work, use the [CPU and GPU timeline procedure](gpu-acceleration.md#first-experiment) before selecting a backend. The [patched CPU control](windows-gs-smoke.md#patched-cpu-control) runs headless. It gives a quick correctness check without occupying the game window.

| Question | Start here | Escalate only if needed |
| --- | --- | --- |
| Which source produced this behavior? | CodeGraph for the pinned checkout, then compare the actual local patch, generated source, object and link map. | For a suspected guest mapping mismatch, use the existing [function map](function-map.md) and [Emotion Engine extension](https://github.com/chaoticgd/ghidra-emotionengine-reloaded) with a matching input hash. |
| Did the intended save actually open? | Compare isolated card path, run identity, guest result and cold reload. | [Process Monitor](https://learn.microsoft.com/en-us/sysinternals/downloads/procmon) filtered to the runner and card path can identify missing opens and failed writes. A successful write cannot prove a diary reload. |
| Did a long run crash or simply disappear? | Preserve exit code, last field, launcher stderr, available Windows application events and worker lifetime. | For a reproducible unhandled exception, consider [ProcDump](https://learn.microsoft.com/en-us/sysinternals/downloads/procdump) on the exact diagnostic process. Dumps can contain game data and secrets. Keep them local. |
| Does output stutter despite healthy guest speed? | Compare guest progress, audio underruns and host pacing separately. | [PresentMon](https://github.com/GameTechDev/PresentMon) can measure host presentation. Confirm it sees the target process and API. Never substitute presents for guest fields. |
| Which image first differs? | Compare retained RGBA, VRAM and scanout at the same guest field. | [RenderDoc](https://github.com/baldurk/renderdoc) can inspect the host OpenGL frame. On the CPU GS path the incorrect image may already be in the uploaded pixels. Trace that earlier divergence first. |

### Source and binary lookups

- **REA 7.1.0** for local artifact inspection. The Windows REA Ghidra adapter rejected the MIPS ELF. Use REA's raw code scan for register evidence and standalone PS2-capable Ghidra for deeper function recovery. Check the file hash before carrying addresses across sessions.
- **Tokless and CodeGraph** for indexed source. Use `codegraph_explore` for callers and runtime flows when an index is available. CodeGraph applies to PS2Recomp source. Use binary tools for the ISO and ELF.
  On the original workstation, set `projectPath` explicitly to the absolute path of `local/opencode/ps2-native-id3-a25c97a/PS2Recomp-main` under this repository. That workspace junction points to the existing index under `%LOCALAPPDATA%\Temp\opencode\ps2-native-id3-a25c97a\PS2Recomp-main`. If the MCP tool cannot select that root, run `codegraph explore --path "<absolute indexed checkout path>" --max-files 1 "IopEmulator step"` from PowerShell. This index is for source lookups in that checkout. Read the active `stack-check` files to confirm local patches. The port repo itself does not need a separate index.

If the index, junction or tools are missing, inspect the active manifest and search the exact source tree with `rg` or PowerShell `Select-String`. For ignored local files, name the relevant directory explicitly. Avoid scanning all generated sources. Keep binary or runtime claims open until verified with the appropriate tools.

### Hard blockers

For new hard blockers, include relevant public homebrew and ROM-hacking archives, PCSX2 developer discussions and GitHub issues, and community reports in the search. Use Reddit and old forum claims to find symptoms and leads. Verify behavior against source, hardware tests, or the pinned retail trace before changing code. See [verified source checks and community leads](performance-research.md#5-community-research-concrete-leads-and-how-to-verify-them). In particular, PCSX2 v2.8.2 applies a hardware menu-text rounding fix for `SCPS-15026`. Record that setting when comparing title pixels and keep community deinterlace/timing patches out of the retail reference.

### Decide whether to keep an experiment

Use the same executable where possible. Fix the inputs, starting card, guest interval, graphics settings and output checks. Record one control repeat to estimate drift, then alternate orders. If the apparent gain is near the spread, repeat the **short** comparison or stop. Never generalize the offline fixture's 19.3 µs floor to native scenes. [LLVM's benchmarking guidance](https://llvm.org/docs/Benchmarking.html) and [Google Benchmark's interleaving guidance](https://github.com/google/benchmark/blob/main/docs/user_guide.md#random-interleaving) explain why repeatability and order matter.

Record one line per decision in the handoff with the artifact path, behavior covered and next missing check. Keep raw outputs in the run directory. A later agent should be able to reproduce the decision without repeating the run.
