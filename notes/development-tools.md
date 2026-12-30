# Boku 2 development tools

**Start with the [open release requirement](../AGENTS.md#first-decision-on-every-resume).** This guide is a reference. Select the smallest existing check that can answer the question. A working cold launch or ordinary save can support delivery while diagnostic restore, automation and scheduling experiments remain unfinished. If a required result is unreliable, correct that specific check before relying on it.

Use the section that answers the current question. Commands assume PowerShell at the port root. The inventory and saved-run audit below are from **20 December 2026** on the original workstation. Paths under `local/` are ignored and machine-specific. On another PC start from the [build and reproduction notes](../README.md#reproduce-the-checks). A missing scratch file means the check is unavailable there.

## Resume

For Antigravity, start with the [local project and access check](../ANTIGRAVITY.md). On any host, use the existing checkout, latest user scope and last complete local checkpoint. Shell handles, worker IDs and chat history may be unavailable. A process can outlive the previous agent.

**Coordinator, once per restart.** Read the current checkpoint, inventory and issue summary once. Within a session refresh changed inputs, authority, pause state and ownership before acting. Recheck the live queue before claiming work. Reread the relevant record on drift or context loss. Prefer a reader that passes the [recovery checks](#checkpoint-reader-acceptance). Until then use this read-only preview and reconcile any warning with the source. A newer pause takes precedence.

```powershell
git.exe --no-optional-locks status --short --branch
git.exe log -1 --format='%h %cs %s'
$history = Get-Content -LiteralPath HANDOFF.md -Encoding utf8 -Raw -ErrorAction Stop
$heads = [regex]::Matches($history, '(?m)^## Resume\b[^\r\n]*')
if (!$heads.Count) { throw 'Missing checkpoint. Reconcile scope and live jobs.' }
$end = $history.Length
$found = $false
for ($i = $heads.Count - 1; $i -ge [Math]::Max(0, $heads.Count - 2); $i--) {
    $head = $heads[$i]
    $entry = $history.Substring($head.Index, $end - $head.Index).TrimEnd()
    $entry
    $dated = $head.Value -match '^## Resume \d{4}-\d\d-\d\d\b'
    $sealed = $entry -cmatch '(?m)^<!-- end-resume -->\z'
    $body = $entry -creplace '(?m)^<!-- end-resume -->\z', ''
    $parts = [regex]::Split($body, '(?m)^(Goal|Proof|Owners|Next) [—-]')
    $fields = $parts.Count -eq 9 -and ($parts[1,3,5,7] -join ' ') -ceq 'Goal Proof Owners Next' -and
        @($parts[2,4,6,8] | Where-Object { [string]::IsNullOrWhiteSpace($_) }).Count -eq 0
    $v2 = $head.Value.Contains('[v2]')
    $legacy = !$v2 -and !$sealed -and $history.Substring(0,$head.Index) -cnotmatch '(?m)^## Resume [^\r\n]*\[v2\]'
    if ($dated -and $fields -and ($legacy -or ($v2 -and $sealed))) {
        $found = $true
        break
    }
    Write-Warning 'Partial checkpoint. Honor newer constraints and reconcile before acting.'
    $end = $head.Index
}
if (!$found) { throw 'No complete entry in last two. Inspect earlier entries and live state.' }
```

- **Check for gaps.** Use append order even when dates match. Legacy labels can miss a truncated final paragraph. Verify the actual job. If recovery fails, inspect the relevant run directory and older entries by literal label, e.g. `Select-String -LiteralPath HANDOFF.md -SimpleMatch 'pier-combined-b' -Encoding utf8 | Select-Object -Last 1 LineNumber, Line`. Missing evidence leaves the result unknown.
- **Reconcile ownership.** Check `ownership.json` or the recorded executable path, PID and creation time for the runner **and** its launcher. Include queued observers, scheduled comparisons, reference jobs and build owners. Check worker ID, status and output path separately. A session number, stale PID or quiet log cannot establish ownership. Before claiming a slot recheck that nobody owns or is preparing that work. If uncertain, analyze saved evidence while resolving ownership.
- **Live.** Read the last event or output timestamp. Wait for completion or the expected milestone and read only what changed. Sample twice if a stall is suspected. Slow fields alone cannot establish a hang. No competing benchmark, duplicate watcher or repeated agent relaunch.
- **Exited.** Match revision and dirty inputs, manifest, settings, work interval, required captures, exit status and comparator output. A newer complete result can supersede a stale “running” entry. Preserve partial directories, label unknown exits and find the first missing check. Never release a dependent step solely because a PID disappeared. Follow [build recovery](#resume-an-interrupted-build) for unfinished targets.
- **Different checkout.** Verify the project root and active rules. [Antigravity](https://antigravity.google/docs/rules/) and [Codex](https://developers.openai.com/codex/guides/agents-md/) discover instructions differently. Keep one shared root `AGENTS.md`. Local handoffs, untracked notes, private inputs and builds do not travel with an account. Re-establish missing facts from the matching checkout and tracked reproduction steps.

### Writing the next checkpoint

Use the [four-field handoff](../AGENTS.md#recover-interrupted-port-work). Mark new headings `[v2]` and put `<!-- end-resume -->` alone after **all** Next lines. One writer appends a complete block. Leave older records intact. Carry forward open blockers, comparisons, queues, current constraints and one next action per task. Aim for 150 words. Keep essential safety details even when longer.

1. Before launching, record scope, target, control, command or script, unique run path, expected endpoint and stop conditions. Link the existing manifest for revision, dirty inputs, build paths, toolchain, ELF, runner and IOP hashes, mode, route and card. Keep exact values in the entry if no durable reference exists.
2. Save process identities and queue dependencies as soon as known. Keep stage exits, first divergences and verification outputs in the run directory. If interrupted between checkpoints, compare those files with the last entry before retrying. A pending task must never depend on access to a previous chat.
3. On a decision or before a switch, leave the exact next check for each open task. Mark unavailable roles and identify the timing owner. Include a rejected option and its reason when a future worker might repeat it. A past command alone cannot authorize a new action.

### Checkpoint reader acceptance

Treat restart summaries as views of the handoff. The source record remains authoritative. Keep this separate from runtime snapshots and in-game saves. Test on disposable histories and compare a read-only sample of recent real entries. Keep private history out of tracked fixtures.

- Select by append order. Test same-date entries, LF and CRLF, multiline lists, empty and duplicate labels, quoted examples, legacy records, missing files and interrupted writes. Require ordered nonempty fields. A versioned record needs the final marker after every action. A version label alone cannot establish completion.
- Recover the newest complete record alongside any newer partial constraints and live owners. Flag ambiguous state with exact source lines and block dependent actions. Include two consecutive interrupted writes, a newer pause and a pending queue. Never let an older command override a newer restriction.
- Test the actual startup path in text and structured modes. Put a required argument after character 180, a seventh next step, a late blocker and a long owner list in the input. Compare every action, command, argument, authorization limit and owner against the source. Compact narrative only. If a command is linked, resolve and verify it before acting. Missing details must prevent an actionable verdict. Replace the preview only when the tested startup path preserves these guarantees.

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

### Compact evidence

Read the relevant section once. Keep one full local record per run and project a short view with existing scripts. Prefer one batch query with per-input attribution. [Antigravity rules](https://antigravity.google/docs/rules/) can inline entire files. Use ordinary links to avoid expanding manuals on every turn. Reuse [idle workers](https://antigravity.google/docs/subagents/) within a session. After a switch, reconstruct a brief from disk if needed.

- **Plan** — identify inputs, selected names, why each was chosen, uncovered or deferred paths and unchecked freshness. Distinguish planning from execution.
- **Run** — record build, fixture and control identity, selected, executed, reused, failed, skipped and missing checks, first expected vs actual mismatch and raw evidence path. Show exact and approximate results separately. Keep units, counts and every blocker. Missing or unparseable evidence cannot become a pass. Inspect the first failure even if the log ends cleanly.
- **Validation** — compare decisions from compact and full output for good, failed, truncated, stale and incomplete runs. Include similarity passing while exact pixels differ, audio gaps hidden in totals and a late success after timeout. Expand on uncertainty. Keep raw private data local.

Test the filter before adding a model summarization step. [Observation masking research](https://arxiv.org/abs/2508.21433) supports this experiment. [A pull-request study](https://arxiv.org/abs/2601.20404) and [a repository-context evaluation](https://arxiv.org/abs/2602.11988) report different effects of instructions. Retain safeguards and measure actual outcomes here.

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

Use this cycle for the active port change. Reuse current scripts and manifests. Keep focused regressions with fixes. Defer generalizing a harness, expanding a matrix or benchmarking workflow changes unless requested or essential to the current release decision. A listed capability still needs evidence on the active revision.

1. **Define the comparison.** Pin the starting tree, exact edit, toolchain, input and expected result. Record the old procedure before replacing it. Choose an invariant, a known regression and the first downstream consumer that could see a difference.
2. **Select and build.** Map changed paths and generated outputs to consumers using the [table below](#select-tests-by-changed-behavior). Include staged, unstaged, new and deleted inputs, active patches and local overlays. Use the [smallest valid build](#when-the-build-itself-becomes-slow). A clean Git diff alone cannot identify an ignored runner.
3. **Verify coverage.** Apply the [evidence checks](#evidence-required-for-a-pass) to every result, including the control. Prove the edited branch or fallback ran on the intended inputs. Compare with a known-good implementation. Inject an isolated fault and require the expected failure.
4. **Reuse the shortest reproducer.** Start with isolated cases. When behavior crosses a boundary, capture initial state, ordered commands, timing and expected outputs through the next consumer. Replay offline twice. If setup dominates, trial reuse in one process only after reset matches cold results in both orders, including A→B→A. Discard a shortcut if state leaks. Use [runtime checkpoints](performance-research.md#checkpoint-decision) only for compatible state.
5. **Escalate and retain.** Reserve live traversal for a named coverage gap or acceptance. Collect compatible diagnostic cases in one pass. Minimize new failures and retain a stable regression. Keep clean Release performance runs separate from capture. Record the coverage, first mismatch, time and artifact path in the existing result and summarize the decision in the handoff.

### Evidence required for a pass

Apply this to tests, replays, cached reports and benchmarks. Equal results can share the same omission.

1. **Define the expected work first.** Derive required cases, roles, build, configuration, start and stop events, sampling rule and outputs from the request, fixture and execution plan. Declare permissible empty channels and tolerances before running. Never derive required coverage from whatever the first result contains.
2. **Validate each result independently.** Require the expected role, fresh run identity when requested, correct executable and inputs, successful exit and an explicit completion record. Verify actual work, interval direction, sequence, expected IDs and counts. Validate raw IDs before mapping by key so duplicates cannot disappear. Reject missing, malformed, stale or truncated artifacts. Check digest format and recompute from the intended data where available. A digest of empty data cannot satisfy a required capture.
3. **Compare only after validation.** Require every planned result exactly once. Distinct runs may have identical data. One record relabeled as several runs is invalid. Keep missing proof **incomplete**, observed mismatches **failed** and reused evidence labeled. Both incomplete and failed checks must block promotion, return a non-success status to automation and never publish a passing cache entry. Preserve the first bad role, event, expected and observed value, and artifact path in brief and full output.
4. **Test the checker.** Start with a valid control and an intentional mismatch. Remove all evidence, remove the same required item from every result, duplicate a record, shorten the interval, corrupt a digest and substitute an older run. Test each independently through the comparator and its caller. Confirm a valid zero-change case passes only when its expected work and endpoint are proven.

### Reusing offline results

Reuse existing build manifests, dependency data and harnesses first. Test the changed production object with the smallest matching driver before paying for a whole-runner link. Confirm the object and branch were used. Preserve independent fault attribution, then link the passing combination for integration. Account for screening costs, links prevented and links still required. Use [measured build stages](#when-the-build-itself-becomes-slow) to choose the next change.

**Verify the build first.** A cache miss can still run a stale binary. Match each executable and linked object to its source, generated files, [transitive headers](https://learn.microsoft.com/en-us/cpp/build/reference/sourcedependencies?view=msvc-170), overlays, toolchain and effective flags. Rebuild affected targets on drift. Mark unavailable inputs incomplete.

**Verify the test separately.** Reuse only successful deterministic offline checks. Derive [declared dependencies](https://bazel.build/reference/test-encyclopedia) from the actual execution plan, including wrapper scripts, nested executables, discovered test IDs, libraries, fixtures, comparator, expected output, arguments and relevant environment. Track content and membership. A launcher hash or timestamp alone is insufficient. Invalidate incompatible cache formats. If the dependency list cannot be verified, omit `--cache` and run fresh against a verified build. Distinguish reused results from fresh completions and link the original evidence.

**Prove invalidation end to end.** Seed a pass, restart, require a hit. Change one nested program or fixture while preserving its timestamp and wrapper. Require a miss and the intended failure. Restore the input and test an unrelated edit. Repeat with a changed flag, transitive header, missing file, corrupt result and interrupted write. Partial or failed runs cannot publish reusable passes. Keep timing, stress, flaky checks and final acceptance fresh.

**Schedule independent checks.** Start a known reproducer first, then prioritize the longest remaining independent jobs using recent fresh durations. Isolate output directories and serialize shared resources, for example with [CTest resource locks](https://cmake.org/cmake/help/latest/prop_test/RESOURCE_LOCK.html) within one invocation. Coordinate cross-process conflicts separately. Benchmark the complete batch and time to the first useful failure. Preserve the required test set and fault matrix.

### Release and concurrency checks

Test the checker under the same compiler options as the experiment. [MSVC disables ordinary assertions under NDEBUG](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/assert-macro-assert-wassert?view=msvc-170). Use explicit failure exits for required checks. Count expected submissions and completions, then suppress or corrupt one in the isolated fixture. Require a failure for that reason. A watchdog surviving a run covers only the stalls it can detect.

Keep queued inputs and completion records alive through the last consumer. Give simultaneous operations distinct stable slots. Verify each result after draining while preserving overlap during submission. Exercise submissions before waiting, during the transition, while idle and with a backlog. Use bounded test hooks outside locks needed by the worker. Observe the actual wait and wake sequence. Sleeping for a fixed time cannot prove it occurred. Save the failing order or seed. Keep unconstrained stress alongside [controlled schedules](https://www.microsoft.com/en-us/research/publication/chess-a-systematic-testing-tool-for-concurrent-software/).

### Progress and timeouts

For each stage record its expected endpoint, run identity, [monotonic timestamps](https://learn.microsoft.com/en-us/windows/win32/sysinfo/acquiring-high-resolution-time-stamps), last progress and exit. Give the whole job a deadline and the observed stage a separate inactivity limit based on known pauses. Advance the latter only on relevant work. For gameplay, observe guest ticks independently of uploads, window FPS and callback activity. Conditional logs can go silent on unchanged output.

1. During a suspected stall compare guest work, queue submissions and completions, presentation and playback. Capture thread stacks before teardown if permitted. For intermittent faults, keep a bounded [WPR memory trace](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/logging-mode) in diagnostic runs. Use [sampled work and precise waits](#windows-performance-recorder-and-analyzer) to distinguish compute from blocking.
2. Record the deadline observation and shutdown request separately. Drain outputs, parse the tail once and preserve the final counters. Distinguish verified completion, late progress, timeout, confirmed loss of progress and crash. A later counter cannot establish timely completion without a timestamp. A separate successful retry does not change the earlier exit.
3. Test the monitor offline with a static image and advancing guest tick, delayed final output, a frozen guest with live presentation, and a missing endpoint. Retain the original failure and first divergent interval. Use the same policy for builds, captures and offline tests with stage-specific signals.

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

### Workflow and token benchmark

Use the paired protocol above for every workflow change. Preserve the actual pre-edit files and hashes, including uncommitted edits, in an isolated ignored directory. Keep baselines inert. Never overwrite the live checkout. On this PC `local/workflow-benchmark/baseline/` contains historical `*.before.md` snapshots only. Verify their relevance before comparing. Capture any other affected tool before editing it.

1. Measure restart, dependency checks, build and execution separately and combined. Use one monotonic timer around the actual end-to-end command. A sum of separate trials is an estimate. Report true restart, in-session no-op, cache hit, cold build and real behavior edit separately. Match model, worker count, starting state, task inputs and required results. Include passing and failing changes in two subsystems. Alternate order, repeat cheap cases and include setup, fallback, retries and final verification. Time a correct manual equivalent when the old path loses evidence.
2. Record seconds to a correct decision and complete verification, repeated reads, links, full launches and missed failures. Count UTF-8 bytes with the same newline policy. When available, record cumulative input, cached input and output usage across coordinator and workers without double counting. Mark unavailable usage unknown. [Antigravity CLI `/context`](https://antigravity.google/docs/cli/commands/context/) shows current occupancy by category. Snapshot rules and tools before and after. Record compactions. Neither occupancy nor bytes measure billed tokens.
3. Report count, median, range and evidence per verified change and total workload. Compare like-for-like edits with identical required checks. A cold rebuild versus a cached no-op cannot establish edit speedup. Reject lost tasks, warnings, evidence or coverage. Document any cost accepted for correctness. Never infer usage savings from bytes or game speed from build times.

**Local starting evidence.** On 29 December a five-path plan shrank from 4,682 to 820 bytes excluding line endings while showing four uncovered paths and three unchecked freshness states. A diagnostic visual report shrank from 3,039 to 282 bytes and retained all three failed exact comparisons alongside passing similarity. Reproduce on current inputs. These are output samples only.

## Select tests by changed behavior

Aim for one useful verdict within 60 seconds of a routine edit. Reuse matching artifacts, then run the smallest affected check. Time edit to first decision, including build and analysis. Record slow stages separately. A timeout or an unexercised change is inconclusive. Keep [integration checks](../AGENTS.md#shared-checkout-and-replay-coordination) intact.

| Change | First check | When to run the game |
| --- | --- | --- |
| Translator, mapping or runner | [Dispatch coverage](#dispatch-coverage) and matching build tests | Confirm a new baseline or exercise an affected call site |
| Native packet generation or draw before VU1 | [Shared pier case](#shared-pier-case), [guarded pass](gpu-acceleration.md#native-geometry-trial), next consumer and rejection tests | Verify real admissions, output and improved guest time on two workloads |
| VU1 | [Captured cases](performance-research.md#representative-vu1-cases) including budget splits and fallback | Confirm real admissions, output and speed on the shortest representative route |
| Arithmetic or floating-point flags | Isolate the [changed kernel](performance-research.md#floating-point-changes), verify edge cases and check the next reference call | After exact state and packet checks, confirm real coverage, rendering, audio and guest time |
| Scheduling, DMA or I/O | Compare event order, FIFO state, deadlines and the next consumer on retained inputs | Check timing, audio, input and transitions on the affected route |
| Audio or movie | Replay a bounded decode or mixer input. Compare PCM, timestamps, cursor and [queue counts](gpu-acceleration.md#audio-accounting) | Verify startup, continuous playback, sync and transitions |
| Input or capture timing | Replay guest polls and a deliberately shifted event. Use [short replay](#replay-alignment) when the route is affected | Extend only after both controller buffers, guest phase and output agree |
| Test harness, tooling or build rules | Check good, broken, missing and stale inputs, no-op reuse and dependency invalidation | Run the affected integration checks if generated output or behavior changes |
| Documentation only | Verify links, commands, evidence and consistency with the latest handoff | No gameplay run |
| GS or Vulkan | [Ordered CPU replay](gpu-acceleration.md#ordered-trace-experiment) and the changed renderer on identical inputs | Check display, synchronization and guest time under real load |
| Progression or persistence | [Verified starting state](#gameplay-checkpoints) and a bounded input sequence | Verify the new interaction or a real save and cold reload |

Keep mandatory regressions and save integrity checks. For remaining coverage, choose the route that adds the most relevant untested behaviors per extra second. Count a shared prefix once. A bedroom diagnostic can collect compatible pier evidence on the way. Skip extra observers on clean timing runs. This adapts [LLVM's greedy test selection](https://reviews.llvm.org/D105284) to different replay costs.

Record the starting identity, inputs, behaviors exercised, first mismatch or missing evidence and elapsed time in the existing result. Track time to the first useful answer, long launches per accepted change and failures missed by short tests. When a long run catches a miss, keep that check and extract a smaller regression case. Retain periodic cold starts, day transitions, dialogue, cutscenes, audio and end-to-end progression for release testing.

### Offline test selection

Use `tests/select-tests/select_tests.py` for candidate selection. Expand uncertain dependencies to all affected consumers and keep [mandatory regressions](#build-and-regression-checks). These checks validate the selector and its registry and print the selection without running the selected suites.

```powershell
$selector = 'tests/select-tests/select_tests.py'
python.exe -B $selector --self-test
if ($LASTEXITCODE) { throw 'Selection rules failed' }
python.exe -B $selector --verify-commands
if ($LASTEXITCODE) { throw 'Inspect missing or stale offline commands' }
python.exe -B $selector ee-entry-seeds.csv patches/ps2recomp-gs-multi-tri-batch.patch --json
if ($LASTEXITCODE) { throw 'Selection failed' }
```

Discovery confirms available commands only. Review the plan, input identities and authorization before using `--run`. Check branch hits and completed cases separately. A synthetic checkpoint test covers only its modeled state.

**Audit the selection.** Compare the registry, planned tests and actual completions. Probe a mapped input, an unknown input and a mixed batch including an ignored overlay and a patch. Keep per-path reasons. Verify that every fallback label describes the set it actually selects. Never hard-code expected counts from a previous registry.

- Derive mandatory checks from all affected consumers, including overlapping rules. Resolve patches, generated inputs and ignored overlays to the code that ran. Pass ignored paths explicitly. Distinguish required correctness, optional timing and live evidence. Register actual input, rendering and audio checks only when verified.
- Label a limited fallback as a core screen. Return **incomplete** for unknown or uncovered changes, unchecked required inputs or absent results, even if the screen passes. Show deferred names and reasons. Resolve gaps manually with evidence before promotion. Keep scheduling benchmarks under the timing owner.
- Compare against the trusted full required set before omitting work. Test known and unknown paths alone and together, overlapping rules, additions, deletions, stale binaries, missing headers, disabled cases and deliberate failures. Prove no missed known failures or falsely complete results. [Regression selection research](https://research.google/pubs/assessing-transition-based-test-selection-algorithms-at-google/) motivates checking detection alongside cost. Prioritize the known failure first. If it fails, defer the expensive link or replay and report what remains.

For registered tests, compare discovery in the matching configuration with requested and completed names. [CTest](https://cmake.org/cmake/help/v3.31/manual/ctest.1.html) ignores unknown names in `--tests-from-file`. Use `--no-tests=error` for required runs and check every required result, including skipped or disabled tests.

1. **Replay identical inputs.** Run the known-good implementation and candidate on separate copies. Compare returned state, writes, cycles, ordered effects and the next consumer. Check fallback at rejection boundaries. Require a deliberately corrupted result to fail for the intended reason. Record which changed branch actually ran.
2. **Start with retained evidence.** Under `local/whole-vu-operation/`, `vu-agent/runtime-whole/trace-boundary-a.log` records exact exit, next interpreter call and forced fallback. Use `ee-agent/ipu-bulk-scratch/ferry-guest-cycle-offsets.json` to isolate the first deadline difference. From the port root, `local/gpu-coherence/cpu-ordered-replay-result.log` records 18 commands, exact 4 MiB VRAM and rejection of a missing CLUT reload. Rebuild only the affected harness if its inputs changed. Rereading a log alone cannot validate a new implementation.
3. **Keep cases small.** Cluster by executed paths, guest events and cost, following [SimPoint](https://cseweb.ucsd.edu/~calder/simpoint/). Keep a fast example for each behavior, a heavy case and every unique regression. Preserve rare fallbacks even if their timing weight is small. Use [coverage-guided input reduction](https://llvm.org/docs/LibFuzzer.html#options) on isolated components when coverage stalls. For stateful input or save logic, generate [bounded action sequences](https://hypothesis.readthedocs.io/en/latest/stateful.html) on disposable copies. Keep the shortest reproducer.
4. **Escalate for a named gap.** Use a [verified restart boundary](performance-research.md#checkpoint-decision) or shortest live route for interactions that need multiple subsystems. Keep full progression for milestone and release checks. Never infer game speed from a kernel timer or waive integration checks.

**Planning targets.** Aim for 1–5 s for a focused check and a useful first verdict within 60 s of a routine edit. Try 1–3 min for a suitably short native comparison. These are targets, never reasons to skip coverage. Use the [paired benchmark](#benchmark-development-turnaround) to establish actual savings.

### Coverage by behavior

**Choose cases by what the code does.** Start with the reported symptom. Trace the first incorrect input, state transition or output to the layer that owns it. Check callers and affected consumers, including opt-in paths and fallbacks. Prefer a single correction in that layer. Keep location, frame, draw number and asset identifiers in the reproducer only.

1. **Reduce the failure.** Keep the smallest ordered segment that still fails for the same reason. Retain its initial state, dependencies, timing, input, first bad result and next consumer. Removing required setup makes a case invalid. [Delta debugging](https://st.cispa.saarland/papers/tse2002/?lang=en) provides a useful reduction method.
2. **Group equivalent work.** Add the relevant state to the existing test record. For graphics use draw type, format, blend/depth state, texture or palette hazard and field parity. For input use device state, poll edge and consumed packet. For audio use source format, queue boundary and timing. For scheduling and saves use event order and persisted state. Group by behavior even across different locations. [Representative execution intervals](https://cse.ucsd.edu/~calder/papers/SIGMETRICS-PER-04-SimPoint.pdf) help select workloads. Always retain distinct failures, rare transitions and fallback cases.
3. **Prove reuse.** Run the original failure, a different input exercising the same implementation and an unaffected neighboring case. The second case may be an offline trace or a generated fixture. Demonstrate the changed branch actually ran. Check both sides of a guard and force an error the comparator must reject. Keep unknown cases on the trusted path.
4. **Check interactions.** Use [combinatorial testing](#combinatorial-testing) to discover interactions. Isolate a failure by changing one factor at a time against a repeatable control. Keep the smallest failing combination and the original case.
5. **Promote by capability.** Integrate passing changes together. Verify the actual default launcher and executable, with any required toggles documented, against the [same-build acceptance criteria](gpu-acceleration.md#acceptance). Preserve a tested fallback and make rollback possible. Enable the fix for every eligible caller. Do not enable unrelated experiments as a group. Record affected and untested behaviors, first mismatch, speed and rollback condition.

Reuse the [selector](#offline-test-selection) and local fixtures. Select all affected checks when dependencies are unclear. Add a live location only for missing behavior, validation of integration or a real interaction the fixture cannot reproduce. Keep broad exploratory play and completion checks for compatibility milestones. Do not infer whole-game coverage from the size of the test set.

### Extract tests from gameplay

Use [test carving](https://digitalcommons.unl.edu/csearticles/4/) during an already required diagnostic run. Reuse the nearest existing harness. Start with one recurring expensive operation, such as packet submission through completion.

1. Capture the operation's input, initial state, aliases, relevant memory ranges, pending events, configuration and first consumer. Pin event order and expected writes, results and timing separately. Include the source launch and interval. Keep private payloads local.
2. Reproduce the original observation offline with the control before testing an edit. Replay through the newly linked implementation on an independent copy. Compare the first differing state or effect. Expand the boundary if hidden state, feedback or timing prevents reproduction.
3. Vary a legal input near a guard. For equivalent-input tests, change only a detail the contract permits, such as chunking between complete commands. Preserve timestamps and visible boundaries. Require matching ordered effects. [Confirm generated failures](https://arxiv.org/abs/1906.01463) through the nearest real caller with reachable inputs before treating them as gameplay defects.
4. Keep a small fixture for each distinct behavior and rare failure. Prioritize the last reproducer and cheap affected consumers. Broaden selection on unknown dependencies. Once a case is reproducible, repeat offline until the question changes or integration is due.

### Combinatorial testing

**Define the legal cases.** Identify effective modes, state transitions and downstream hazards per harness. Freeze required outcomes first. Keep the default, trusted fallback, known failures and guard boundaries. Enumerate small interacting groups exhaustively. For larger groups cover valid pairs, higher-order hazards and [event orders](https://csrc.nist.gov/Projects/automated-combinatorial-testing-for-software/combinatorial-methods-in-testing/event-sequence-testing) that can change results. Pair coverage alone cannot prove higher-order behavior.

**Reduce duplicate work.** Hold irrelevant settings fixed. Project candidate rows onto the factors this harness exercises. Merge identical projections only when inputs, initial state, order, expected effects and independence requirements also match. Recalculate missing legal combinations after exclusions. Preserve separate roles and repeatability trials. [Count planned combinations](https://csrc.nist.gov/pubs/ir/7878/final) separately from effective settings, executed branches and verified effects.

**Prove execution.** Give each case a stable ID. Set explicit per-child environments before startup and use fresh processes for cached flags. Never mutate a shared worker environment. Use the same effective inputs for launch and [cache identity](#reusing-offline-results). Require reported modes, branch counters, submissions and consumer completions. A generic pass banner, unset switch or cached result cannot establish a fresh optimized execution. Reject missing, duplicated, mislabeled or substituted rows through the outer driver.

**Test the detector.** [Inject a targeted fault](https://research.google/pubs/state-of-mutation-testing-at-google/) in a disposable fixture for the changed behavior. Suppress a completion, change a write or shift a sample. Require the predicted mismatch to reach automation. Keep an unchanged positive control. A surviving fault leaves a coverage gap. Preserve the first divergence.

**Measure before omitting work.** Pilot one recurring case against the trusted set on representative edits, then audit periodically and after relevant changes. [Compare](#workflow-and-token-benchmark) time to the first correct failure and verified fix, missed failures, fallback rate and native launches avoided. Widen immediately on a miss. Keep mandatory integration and release checks.

**Check payback before expanding.** Count developer wait saved on the critical path, less implementation, maintenance, extra checks, audits and retries. Track unattended machine time separately. Compare with the cheapest equally correct workflow. If likely reuse before invalidation cannot cover the extra work, keep the simpler path and return to port work. Retain required correctness fixes regardless of timing.

### Keyboard and controller verification

Inspect existing mappings, adapter tests and the active device configuration before adding a new input path. Verify which object the candidate links and whether live input reaches it. [raylib 5.5](https://github.com/raysan5/raylib/blob/5.5/src/rcore.c#L2979-L3066) distinguishes device availability from axis movement. The [PS2 pad layout](https://github.com/ps2dev/ps2sdk/blob/master/ee/rpc/pad/include/libpad.h#L88-L101) separates buttons and sticks.

- Replay neutral, cardinal, diagonal, opposing, held and released keys. Include a connected idle pad, drift around the dead zone, deliberate analog motion, disconnect, reconnect and focus loss. Define precedence for simultaneous devices. Verify handedness, Y direction, neutral and release. Preserve the right stick and unrelated buttons.
- Check both the digital bits and left-stick bytes at the guest poll. For the current adapter inspect `data[2..3]` and `data[6..7]`. Verify no double menu steps or unintended movement when both paths are populated. Force a wrong axis or stale held key in a negative control.
- Confirm actual movement and stop, one menu action and a device switch with replay injection disabled. Recheck recorded input separately. Keep all mapping logic in the shared input layer and preserve isolated saves during live checks.

### When to play

**Pick a behavior, then choose the cheapest way to observe it.** A new location earns time if it exercises a different path, exposes a failure or makes a reusable checkpoint possible. A performance experiment can finish without advancing the story.

**Share integration when safe.** After individual offline checks pass, [batch compatible edits](https://spectrum.library.concordia.ca/id/eprint/987450/) into one candidate for the union of their required observations. Preserve each isolated result. If the combined candidate fails, reproduce on the smallest fixture and split the batch. Keep the joint case when each half passes. Never infer individual gains from a combined run. Keep independent timing, startup, saves and release trials separate.

| Decision | Enough evidence to proceed | Stop or expand when |
| --- | --- | --- |
| Worth building? | Reuse a captured input or focused test. Check the control, the changed path and fallback if applicable. | The candidate never runs, changes results or cannot save meaningful time. |
| Worth a longer measurement? | One short native comparison with the same starting state and guest inputs. Confirm the work ran, progress and output match, and the gain exceeds control variation. | Stop at the first divergence. A missing sample is inconclusive. Use a longer window only for a named gap. |
| Ready to integrate? | Run the [required tests](../AGENTS.md#shared-checkout-and-replay-coordination), confirm clean timings in both orders and check affected interactions. For changes to shared timing or workers, include a second, different workload to expose ordering problems. | Roll back or keep the candidate disabled on a crash, missing work, changed timing semantics, unexplained output difference, broken input, worse audio or save risk. |
| Ready for wider playtesting? | Once the core loop responds reliably, exercise movement, an interaction and a transition. Verify a diary save and cold reload on a disposable card as soon as the route is usable. | Expand to longer sessions, days, optional content and completion for compatibility and release. A PCSX2 speed comparison can run independently. |

Keep an unrelated existing defect in the handoff with its earliest reproduction, control result and risk. Defer cosmetic polish and optional content checks. If a bug prevents comparing equivalent work, isolate the affected comparison immediately. After a broad test finds a regression, capture the shortest failing input for the next edit.

This adapts [Factorio's small integration scenarios](https://factorio.com/blog/post/fff-60) and [Epic's distinction between smoke and content stress tests](https://dev.epicgames.com/documentation/en-us/unreal-engine/automation-test-framework-in-unreal-engine). [Google's test selection study](https://research.google/pubs/assessing-transition-based-test-selection-algorithms-at-google/) found limits to selection based on recent results. Keep known failures and periodically check paths outside the fastest subset.

### Offline checks before a replay

Decide what must execute again. Pin the [required cases and outputs](#evidence-required-for-a-pass) before checking what is available. Reuse the current selector, capture readers and comparators.

| Question | First check | Escalate when |
| --- | --- | --- |
| Did an analysis, baseline or reporting change affect a verdict? | Recompute from verified, lossless observations. Record the original launch and new comparator identity. | Required bytes, ordering, provenance or coverage are missing. |
| Did runtime behavior change? | Replay recorded initial state and ordered inputs through the newly built operation and downstream consumer. Compare exact outputs to an independent reference. | The fixture omits affected work, timing, state or feedback between subsystems. |
| Does the integrated path still work? | Combine compatible read-only observations into [one planned traversal](#multi-checkpoint-regression). Use a qualified earlier start when safe. | The question requires a distinct branch, cold start, real input, independent repetition or clean release timing. |

Retain [ordered visual and audio evidence](gpu-acceleration.md#ordered-visual-and-audio-evidence) during necessary diagnostic runs. Map every case to its launch, input range, guest events and output ranges. Check playback independently. Report the first divergence and all uncovered requirements. An old output can test the comparator but cannot certify a changed executable.

**Benchmark equal questions.** Compare offline and fresh verdicts over the same observations, including intentional faults. Time from invocation through I/O, validation and final comparison. Separate first and warm reads, collection cost, bytes retained and new candidate executions. Count a traversal avoided only if it would otherwise have been required. Include recapture and fallback in end-to-end results.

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
4. Reuse a focused fixture for local edits. When a real save cannot skip the costly prefix, use the [checkpoint decision](performance-research.md#checkpoint-decision). Prove a short replay before qualifying a longer one.

The action model draws on [Eidos-Montréal](https://www.eidosmontreal.com/news/automated-game-testing/) and [Go-Explore](https://arxiv.org/abs/2004.12919).

### Runtime replay verification

Use the same opt-in native executable, settings, tape and starting card identity. Pin a positive guest interval with explicit endpoint inclusion, expected field IDs or cadence, output sizes and required device events. Test [evidence completeness](#evidence-required-for-a-pass) before equality. Session recovery and synthetic state round trips qualify only their own components.

**Validate before reuse.** Publish a completed manifest only after writing and verifying its payloads. Require a supported schema, a nonempty, recomputed manifest digest covering every identity and declared payload, and a match to the [independently pinned run](performance-research.md#checkpoint-decision). Verify actual byte lengths and digests on the data the loader will consume before changing live state. A self-consistent file alone cannot prove compatibility. Allow a new capture into qualification only. Admit it to regression runs after the four runs below prove its exact boundary, trajectory and covered interval.

**Check backups independently.** A backup is optional. Bind any declared backup to its own verified identity and digest. Never infer them from the primary. Only an exact qualified copy may substitute in place. An older valid state needs a separate plan. Reject missing seals, empty digests, changed backup metadata, swapped or truncated bytes and interrupted writes through both the eligibility check and the launcher. Retain a valid control, a working backup recovery and a rejected wrong-event backup as tests.

1. **Establish repeatability.** Choose a short interval with a real input change, first consumer, device completion, displayed fields and source audio. Confirm repeatability of the prefix. Record the first divergence. Separate trigger, capture point and endpoint. Keep the capture outside the behavior under test.
2. **Compare ordered inputs.** At every guest poll track reset epoch, absolute poll, packet contents, next tape index and held state. Compare the expected remaining sequence, including the initial state, against the actual one. Keep a rolling digest of unchanged polls and verify start and end cursors. A late window with zero edges still requires poll progression and consumer evidence. Reject a one-poll shift, wrong byte, skipped reset, duplicated edge and missing held packet even when totals match.
3. **Prove four independent runs.** Allocate fresh output directories. Log each role, launch ID, PID with creation time, executable hash, command, start source, completion event and exit status. Keep one immutable checkpoint identity for both restores. Verify each load occurred before the first resumed dispatch. Reject a cold fallback, partial snapshot, cached run or in-process reset presented as a fresh load.

   | Run | Required evidence |
   | --- | --- |
   | Uninterrupted | Normal boot and observed work through both boundaries, without capture or load. |
   | Capture and continue | Same prefix, actual snapshot write at the chosen boundary, then uninterrupted continuation. Prove capture preserved the control. |
   | Restore A and restore B | Two separately launched native processes load the same verified snapshot into independent state and reach the same endpoint. Match each to the control and each other. |

   Verify ordered dispatch, interrupts, transfers, input consumption, [display and playback](gpu-acceleration.md#restoring-graphics-and-audio). Require exact aligned pixels, VRAM, registers and equal-length source PCM. Ensure the changed branch and downstream consumer ran. Reject a gap even when every run lacks the same field. Preserve the first failing event.
4. **Test rejection.** Exercise a wrong build, stale backup event, changed tape, truncated section, unsupported callback and unfinished write on disposable inputs. Require rejection without exposing mutated state. Check a wrong but readable result fails comparison. On drift, invalidate affected captures and use the smallest reliable control. Keep normal boot, interactive input, diary save and cold reload independent.

### Checkpoint reuse across builds

Keep the normal loader and planner strict. A readable snapshot can hide a changed initialization path. Verify the [actual linked build](#reusing-offline-results), [state and input identities](performance-research.md#checkpoint-decision) and required coverage before skipping any earlier work.

| What changed | Safe next check |
| --- | --- |
| Session, no-op or byte-identical rebuild | Recompute the pinned executable and dependency identities. Reuse an existing qualification only if the entire contract and evidence still match. Revalidate the payload and backup. |
| Analysis or comparator only | Recheck complete raw observations against the new expectations. Recompute verdicts and identify reused evidence. |
| A component under test | Replay verified commands and inputs against the new component offline. Prove branch and consumer hits. Keep integration and release checks independent. |
| Several candidate implementations | Compile them into one diagnostic runner. Keep the prefix common by construction. Select the variant after restore, before the first affected operation. Apply the same switch at the same event in its cold control. Verify each variant separately. |
| Runtime identity, earlier behavior or dependencies changed or uncertain | Reject normal reuse. Start before the affected work, recapture on the new build or use a shared cold run. A changed-file list cannot rule out [cross-module optimization](https://learn.microsoft.com/en-us/cpp/build/reference/gl-whole-program-optimization). |

**Test an old checkpoint on a new executable only in an opt-in diagnostic.** First prove [same-build replay](#runtime-replay-verification). Use trusted local records and isolated processes. Reuse the normal validation path for the original payload. Never relabel it with the target hash or disable the mismatch check.

1. Pin source and target builds, original payload, trajectory, settings, input position and interval. Verify supported section versions and [reconstructible state](performance-research.md#native-state-transfer). Reject unknown layouts and unresolved resources. Convert only a copy when an explicit, tested migration exists.
2. Qualify a target-native checkpoint with its own four runs. Compare the source prefix against the target cold history, including unchanged polls and required observations. Compare canonical state at the boundary. Reject divergence, missing evidence or any skipped change under test.
3. Import the source into two additional fresh target processes. Confirm the intended load and state before dispatch. Compare both to uninterrupted target execution through the final consumer. Require exact event order, changed-path hits, graphics and audio. A pair of matching imports alone is insufficient.
4. Record a directional result for that exact source payload, target, trajectory and interval. No reverse or chained approval. Keep diagnostic results separate from normal qualification and original PS2 parity. On failure preserve the first difference, discard the isolated process and replan with a verified start.

**Try to fool it.** Change initialization before capture without changing layout. Require rejection even if importing old state would conceal the change in the final image. Separately perturb a queued write, input position, PCM sample and backup identity. Include a compatible control and a post-boundary change that must execute. Keep the new native capture if proving compatibility already paid for it.

### Multi-checkpoint regression

Automate with the existing selector, native driver and comparators. Keep the [offline edit loop](#edit-and-verification-workflow) fast. Use live regression only for behavior that needs it.

1. **Freeze coverage first.** Use [all affected consumers](#offline-test-selection), mandatory checks and known failures. Pin unique case IDs, roles, required events, warm-up, input branch, observations and references before discovering checkpoints. Keep unknown dependencies visible and widen coverage. Missing starts must never delete tests.
2. **Plan by trajectory.** Index [qualified starts](#runtime-replay-verification) by build, configuration, state, event and ordered input history. Include a cold start. Group read-only observations only when one run covers every required event and consumer. Split divergent inputs, stateful probes, writes and independent trials. Give each branch its own proof and isolated card. Reject starts after required work or outside proven coverage.
3. **Minimize verified wall time.** For ordered windows on one trajectory, compare continuing through gaps with starting again. For each possible last group, add its measured launch, load, warm-up, execution and verification cost to the cheapest plan for earlier windows. Keep the cheapest complete plan. Start with a shared cold pass when costs are unknown. Replan on invalidation. Log rejected starts, reasons and actual fallback. A cold run may cover the behavior but cannot pass a required restore check.
4. **Run and reconcile.** Use a fresh process per group. Isolate outputs and parallelize independent offline checks. Where CTest is already used, inspect selected cases and [fixtures](https://cmake.org/cmake/help/latest/prop_test/FIXTURES_REQUIRED.html) with `--show-only=json-v1`. Reconcile `--output-junit` and native results against the plan, including skipped prerequisites. [Resource locks](https://cmake.org/cmake/help/latest/prop_test/RESOURCE_LOCK.html) coordinate one invocation. Keep the cross-session timing owner.
5. **Prove coverage.** Validate each planned observation exactly once per role and trial. Check grouped versus isolated results, then compare selected runs against the full required set on representative edits and periodically thereafter. Inject a missing middle observation, wrong branch, altered pixel and shifted audio sample. A missed fault or unexplained difference blocks the shortcut. Widen coverage, retain the first divergence and keep the regression. Distinguish restore fidelity, regression against reviewed output and [original PS2 parity](gpu-acceleration.md#acceptance).

### Shared checkpoint qualification

First prove [independent qualification](#runtime-replay-verification) for representative starts on a common trajectory. Treat sharing as an experiment. Freeze the expected intervals and roles first. Match the executable, settings, input history, initial card and event order. Exclude divergent branches, state-changing probes, guest writes under test and trials requiring independent repetitions.

1. **Share the control first.** One new uninterrupted process, with no captures or loads, covers all required windows through the last consumer. Keep separate capture-and-continue processes and two fresh restore processes per checkpoint. Compare with the independent baseline.
2. **Then trial multiple writes.** A second process writes each snapshot at its approved boundary and continues. Check each write against its isolated capture, including pending work, canonical guest state, subsequent events and [exact image and audio observations](gpu-acceleration.md#ordered-visual-and-audio-evidence). Verify every later boundary and continuation. Inject an earlier write that perturbs a later queue and require detection.
3. **Preserve independence.** Each checkpoint still needs four distinct launches across the four roles. Never share its two restores with another checkpoint. Store one record per actual launch, referenced by separate checkpoint, role and interval IDs. Reject duplicate evidence, role substitution and missing observations. Sharing a process across checkpoints is valid only for the same planned control or capture role.
4. **Limit the claim.** On drift or incomplete evidence invalidate affected starts and their dependents. Retry isolated captures or revert to independent qualification. Keep the working control-only option if multiple writes disturb execution. Recheck on relevant changes. Never use a shared pass as an independent repeat.

### Runtime replay benchmark

After the short interval passes, repeat on a representative expensive prefix. Use [paired trials](#benchmark-development-turnaround) on one quiet machine. Alternate cold and restored runs to the same verified endpoint. Time each launch through its final comparison with a monotonic clock. Include loading, resource reconstruction, warm-up, remaining gameplay, comparisons, retries and invalidations. Account for capture and qualification once. Keep the underlying samples and link each timing to its validated run.

**Charge through the proven endpoint.** Include delayed effects, audio drain and verification. In isolated qualification, extending the endpoint at fixed capture adds guest work to all four runs. For [shared qualification](#shared-checkpoint-qualification), charge each real launch through its latest required endpoint once. Extending an inner interval adds no traversal if the shared run already covers it. Count every snapshot write, restore and comparison once.

Compare independent qualification, shared control and shared control plus multiple writes on identical checks. For `K` compatible starts, expect `4K`, `1 + 3K` and `2 + 2K` launches respectively before retries. Reconcile actual launch IDs and verified intervals. Report gameplay fields avoided, setup time, subsequent suite time, missed faults and capture overhead. Include independent pilot runs in total adoption cost. Use the existing grouped cold route as the fallback baseline.

**Measure across edits.** Compare fresh recapture, same-build variants and [isolated imports](#checkpoint-reuse-across-builds) on equivalent work. Include relinks, target-native proof, both extra imports, conversion, fault checks and fallback. Count shared evidence once and distinguish a reused input from a fresh execution. Report compatible hits, rejected starts by reason, first failure, verified wall time per accepted change and missed regressions. Retain the cheaper correct path if imports save nothing.

For a suite, fix the same cases and outputs. Compare a shared cold traversal per compatible branch, the best single checkpoint plus uncovered work, and a grouped plan with multiple qualified starts. Use the cheapest correct baseline. Verify that distinct restores actually ran before claiming a multi-checkpoint result. Report time to first failure and verified completion, planned versus completed cases, missed failures and net savings at observed reuse. Charge each additional start against its **incremental** savings before the next invalidation. Retain the simpler schedule when gains disappear.

- Compute interval throughput as `(completed guest fields at end − completed guest fields at start) / interval seconds`. Use matching event timestamps and counter deltas for work and losses. Preserve opening queue contents, closing state and whole-run totals. Periodic log samples can overshoot a requested endpoint. Require an explicit completion record.
- Let `C` be seconds per verified cold attempt, `R` seconds per verified restored attempt including setup, and `F` additional one-time implementation, capture and qualification seconds. For `N` compatible repetitions compare `N × C` against `F + N × R`. Break-even requires `C > R` and `N > F / (C − R)` for a net saving. Recalculate per build and include recaptures. Report actual reuse count, fallback rate, median, range and total time saved.
- Separate component timings, projected savings, observed live replay and clean gameplay speed. File I/O alone cannot supply `R`. Fixed field-to-time conversions and assumed reuse counts are estimates. With missing runs or unequal endpoints report the gap and withhold the live speedup. Confirm sustained performance on clean, uninstrumented Release runs.

### Replay alignment

**Example of a preflight check.** Use this only with the matching archived short diary build. For any other runner take the command and expected hash from its own manifest. Check the disk inputs and ownership first.

```powershell
$c = 'local/whole-vu-operation/coordinator'
$hash = 'd1f592b0cd0c99a68741d6ddf2bee98f5bebe58fcdcd508d989ac42986539f62'
$exe = "$c/diary-short-runner/ps2EntryRunner-b18.exe"
if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256 -ErrorAction Stop).Hash -ne $hash) {
    throw 'Check the runner against its current manifest'
}
python.exe -B "$c/run-diary-short.py" pad-short-transfer-check off $hash --check
if ($LASTEXITCODE -ne 0) { throw 'Inspect the short replay dependencies' }
```

The short check should print `Short tape route validated without launching.` The separate executable hash matters because `--check` skips it. This validates driver substitutions, the tape and IOP library. Playback requires separate evidence.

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

## Runtime change checklist

Apply only the relevant checks. Retain the original callable and reproducible generation. Limit manual work to missing targets, measured costs and reproduced defects. Silence in a trace cannot establish unused hardware.

- **EE and IOP.** Preserve pre-reboot BIOS services, first reboot module order, original IRX priority and supported RPC fallbacks. Report unknowns. Verify image, entry, code, calling convention and real hits on a build-specific [override](https://github.com/ran-j/PS2Recomp/wiki/Game-Override-Hooks). Guard before effects. Apply writes, status, errors, timing, callbacks and I/O once. [Compare isolated copies](performance-research.md#native-compatibility-layer), including unsupported cases.
- **CPU and GPU.** Separate simulation, geometry, packets, [raster and presentation](gpu-acceleration.md#first-experiment). Start independent batches early with stable inputs, bounded queues and ordered completion. Wait at the first consumer. Confirm [overlap](performance-research.md#native-pc-multicore-design) exceeds queue and synchronization costs. Keep VU1 scheduling and visible state on CPU until exact independence and overlap are demonstrated.
- **Graphics.** The verified baseline uses asynchronous CPU GS and OpenGL presentation. Start with [CPU controls](windows-gs-smoke.md#patched-cpu-control), ordered offline `GSRasterBackend` replay and readback. Avoid per-call GPU waits. Use [diagnostic tools](#local-gpu-tools) and `PS2X_GS_STATS=1` in diagnostic children only. For Vulkan [prepare SPIR-V offline](gpu-acceleration.md#shader-precompilation-and-pipeline-caching), reuse live pipelines, warm observed variants and test empty, restored and invalid local `VkPipelineCache` data. Synthetic tests cover preparation only.
- **VU1.** Recompute [time outside VU](performance-research.md#vu1-speedup-scenarios) and projected savings on the active build. Rank `0x0530` and `0x0288` by caller, host cost, inputs and first consumer. Retain [short packets](#pier-sampling-check) and long variants at both TOP positions. Validate image, generation, entry, pipeline and budget. Preserve cycles, pending writes and stamped PATH1. Reject before effects or at an exact exit. Test the next interpreter call.
- **Replacement.** Prefer [whole operations](performance-research.md#whole-operation-test) with offline C++ packet comparison and independent vector work. Bypass packets only for proven draw-only passes. Compile safe spans for live state. Reopen instruction tuning only for a new measured cost or whole-pass dependency. Preserve [guest arithmetic](performance-research.md#floating-point-changes), flags and pending tails. Avoid global `/fp:fast`, fast-math and blanket FMA contraction. Measure [overlap](performance-research.md#vu1-overlap-test), interpreter fallback counts and reasons. Separate CPU and VU1 trials before combining. [Revise estimates](performance-research.md#progressive-replacement-plan) from measured effort.
- **Promotion.** Check the [fresh pier baseline](native-startup.md#fresh-runner-reaches-the-pier) separately from [older windows](#gate). Record device, OS, backend, settings, route and phase. Compare [representative workloads](#when-to-play) with repeated controls in a clean shell with diagnostics, capture and validation off. Include dispatch, conversion, sync, fallback and readback. Report running, ready and waiting time, frame p50/p95, stalls, peak working set, input latency and continuous audio. Verify [acceptance](gpu-acceleration.md#acceptance). Reprofile accepted changes. Start wider playtests when responsive. Compare PCSX2 separately under matched conditions. A win over PCSX2 is optional for playtesting.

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

Optimize the largest measured component. Separate compile, archive and link time. Start with a focused target. When a full link dominates, follow the [development link experiment](performance-research.md#development-link-experiment). Verify selected objects and first consumer. Keep assumptions about file counts, compiler flags and prior trials in the run manifest.

**Development and Release.** Keep separate outputs. Exercise the actual edited implementation with matching ABI, guest arithmetic, configuration macros and fixtures. Recheck passing changes on the production build. Tie runtime claims to its hash and settings. A fast harness result proves only the work it executed.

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
