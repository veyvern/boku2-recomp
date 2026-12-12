# AGENTS.md — PS2 Windows Port

Read [README.md](README.md) for the verified disc and executable identity, hardware findings, reproduction commands, and the checkpoint for the next agent. Keep this file focused on coordination. Record new technical evidence in the handoff or a short, linked milestone note.

## Goal and current baseline

Deliver a working native x64 Windows port of the game in `../my ps2 game.iso` (boot executable `SCPS_150.26`) that the owner can build and play on their Windows PC. The deliverable is a Windows executable with build and launch instructions. It may use the project's C++ recompilation runtime and read game assets from the local disc image or an extracted copy. It must launch directly on Windows without requiring a separate PS2 emulator.

The port is complete when it builds and launches on the owner's Windows PC, reaches the menu, runs playable gameplay, plays cutscenes and audio, accepts controller input, and saves and reloads progress. Compare rendering, audio, and timing against the PS2 reference. Treat a successful compile, synthetic test, or first frame as a milestone toward that goal.

**Implementation approach:** Keep the game's Emotion Engine code statically recompiled to native C++. Use targeted runtime implementations for the verified pre-reboot BIOS services. At the title's first IOP reboot, let the built-in IOP runtime load the original modules from the local disc image in their original order. Use PCSX2 and the BIOS as development references. Add further service replacements only where a confirmed gap requires them.

- **Current milestone** — package the verified [BIOS-free reboot and SIF handoff](notes/native-startup.md#eesync-post-boot-handoff) for a clean build and advance through the rest of the post-reboot RPC exchange. The scratch Windows build matches the reference readiness flags and reaches the first init packet. The mapped VU1 launch remains open.
- **Reference upstream** — PS2Recomp at `a25c97a4284aab547cbf6f50758238c8cf4ac827`. It is the inspected reference for feasibility. Record the exact upstream commit if a later milestone chooses a different base.
- **Evidence status** — the Windows x64 title built and reached guest entry. A rendered title menu, frame comparison, and save round trip are pending.


## Language and lower-end hardware

The owner chose **C++** for the Windows port on 2026-12-12. Use the pinned PS2Recomp translator and C++ runtime as the baseline for compatibility checks. Reuse the existing hardware paths where tests establish the behavior we need. Record the runtime and graphics backend used in every result.

Treat lower-end Windows PCs and integrated GPUs as a priority. Record a representative device, OS, graphics backend, scene, and settings with each result. Start at PS2-equivalent resolution and use a matched reference scene to check visuals, audio, and timing. Measure median and 95th-percentile frame times, peak working set, and stalls. State the supported floor only after it is tested. Pair every claimed speedup with a correctness check.

## Organized identities

Use these role labels in assignments and handoffs. They describe work ownership. A single agent can switch roles at a handoff. When delegation is requested, assign self-contained scopes and give each worker an explicit artifact or file boundary.

| Identity | Owns | Hands off |
| --- | --- | --- |
| **[IDENTITY 1 — SENIOR ENGINEER / COORDINATOR]** | Scope, exact input and upstream pins, milestone tracking, integration, verification, and GitHub. Runs routine build and tooling tasks when scoped. Keeps a single authoritative handoff. | One bounded question and its acceptance check. Integrates evidence from Identities 2 and 3 and owns any approved commit or push. |
| **[IDENTITY 2 — SENIOR REVERSE ENGINEER]** | ELF and IRX structure, function boundaries, guest addresses, vector microprogram uploads, MMIO, and IOP service evidence. Use REA and standalone PS2-capable Ghidra as appropriate. | A hash-bound function map with guest addresses, references, and unresolved indirect calls. Share a small set of decisive findings suitable for runtime work. |
| **[IDENTITY 3 — SENIOR SYSTEMS / RENDERING / PERFORMANCE ENGINEER]** | PS2Recomp integration assessment, VIF/VU/GIF/GS and DMA parity, I/O and movie behavior, and frame pacing. Compares against a local PS2 reference when runtime tests are in scope. | The smallest proposed runtime change or measured compatibility result, with a regression check, first divergence, and remaining unknowns. |

Identity 2 owns the title’s address map and open upload and launch questions. Identity 3 owns the pinned upstream coverage and synthetic runtime checks. Address-specific runtime experiments build on Identity 2's verified mapping. Identity 1 reconciles results and updates the checkpoint. Give overlapping files to one writer.

Use the current coding model by default. Reserve GPT-6.2 Astra High (`openai/gpt-6.2-astra#high`) for the hardest blockers on the critical path, after focused checks have narrowed the failure and the default model cannot confidently resolve it. Give Astra one decision, the last verified result, and the smallest failing case. Return routine implementation and verification to the default model once the blocker is understood. Use the actual model name in a handoff when it matters. Keep related checks together, report deltas, and save the checkpoint before quota runs out.

## Milestone and handoff format

Keep one main question per assignment. Use a small test that can change the decision. Record the limits of the test alongside its result.

For each hard blocker, state one question that would change the fix before researching. Search the relevant developer forums and issue trackers, then check any useful leads against pinned SDK, emulator, or comparable port source and this title's trace. Record the finding, its limit, and the smallest test that could disprove it before implementing a compatibility change. Give subagents the search result so they do not repeat it.

```text
[IDENTITY <1|2|3> — <role>] [MODEL <actual, if relevant>]
Goal — one decision or deliverable
Grounding — README locator, ELF SHA-256, upstream commit, prior result
Scope — artifact or files owned, authority for any runtime or external action
Proof — command or observation, expected signal, falsifier, stop condition
Handoff — result, exact changed paths or addresses, evidence locator, blocker, next probe
```

Label the evidence origin as **static artifact**, **source**, **build/test**, **runtime**, or **third-party**. Label claims **observed**, **inferred**, or **unknown**. A boot, menu, or first frame proves only that milestone. For runtime checks, record the exact build, scene, settings, phase reached, and first divergence. Pair performance comparisons with a correctness check.

## Tools and project workflow

- **REA 7.1.0** for local artifact inspection. The Windows REA Ghidra adapter rejected the MIPS ELF. Use REA's raw code scan for register evidence and standalone PS2-capable Ghidra for deeper function recovery. Check the file hash before carrying addresses across sessions.
- **Tokless and CodeGraph** for indexed source. Use `codegraph_explore` for callers and runtime flows when an index is available. CodeGraph applies to PS2Recomp source. Use binary tools for the ISO and ELF.
- **Context Mode** for large logs or evidence files. Print the selected addresses, counters, or failure lines. Keep raw captures local.
- **ProjectMem** when connected to this project. Follow the user's logging rules for issues, attempts, fixes, decisions, and gotchas. Use the exact project identity and avoid sensitive or bulky content.
- **Principles and Ponytail** for small, complete changes. Reuse existing runtime behavior, trace callers, and verify a focused check before changing a subsystem.
- **GitHub** — the coordinator commits and pushes each useful, reviewed project change to the private [`veyvern/boku2-windows-port`](https://github.com/veyvern/boku2-windows-port) repo. Use the owner's `veyvern` account or, for some milestone commits, the authorized `heavenlytalisman` account. Verify the selected GitHub account and remote before pushing, and use that account's commit identity for the change. Stage explicit paths and use this repo for project-owned port source, build files, tests, and progress notes. Keep commits small and include how each milestone was verified. Keep disc images, extracted files, firmware, saves, credentials, and generated evidence in local storage outside tracked files.

At a handoff, leave the next agent the baseline, what changed, what was verified, and the smallest pending check. A handoff records state and scope. Runtime and publishing actions follow the current user's authorization.
