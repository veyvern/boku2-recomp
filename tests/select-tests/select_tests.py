"""Automated change-based regression test selector per notes/development-tools.md."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
import subprocess
import sys


PORT_ROOT = Path(__file__).resolve().parents[3]

# Test suite registry: ordered from fastest offline check to broadest integration.
SUITES = {
    "vu1_offline": {
        "tier": "offline",
        "est_s": 5.0,
        "command": "python -B local/testing-accel/offline-diff/run_offline_diff.py --suite vu1",
        "description": "Captured VU1 cases (0x0530/0x0288/short/1188/xgkick) with budget splits, fallback, negative controls",
    },
    "ee_ipu_offline": {
        "tier": "offline",
        "est_s": 3.0,
        "command": "python -B local/testing-accel/offline-diff/run_offline_diff.py --suite ee",
        "description": "EE compare.py self-test, IPU stock/bulk FIFO equivalence, ferry RGBA/PCM parity negative controls",
    },
    "iop_ctest": {
        "tier": "offline",
        "est_s": 2.0,
        "command": "python -B local/testing-accel/offline-diff/run_offline_diff.py --suite iop",
        "description": "All five matching Release IOP CTest suites (compatibility, emulator, import, import_version, spu2)",
    },
    "gs_ordered_replay": {
        "tier": "offline",
        "est_s": 2.0,
        "command": "python -B local/testing-accel/gfx-select/run_gfx_replay.py --repeats 1",
        "description": "Ordered CPU GS replay, texture coherence, copied-page checkpoint, raster dependency/participants, diary-short comparator",
    },
    "checkpoint_selftest": {
        "tier": "offline",
        "est_s": 3.0,
        "command": "python -B local/testing-accel/checkpoint/checkpoint_trial.py --self-test",
        "description": "Restart-boundary checkpoint restore, determinism, and incompatible-state rejection",
    },
    "dispatch_coverage": {
        "tier": "offline",
        "est_s": 5.0,
        "command": "python -B local/ee-replay-turnaround/check-dispatch-coverage.py",
        "description": "Direct/indirect dispatch registration coverage and missing-alias negative check",
    },
    "short_diary_native": {
        "tier": "short_native",
        "est_s": 120.0,
        "command": "python -B local/whole-vu-operation/coordinator/run-diary-short.py <label> <off|on> <sha256>",
        "description": "Coordinator-owned bounded native diary prefix replay (requires aligned lit-frame rule)",
    },
    "full_integration": {
        "tier": "integration",
        "est_s": 600.0,
        "command": "Coordinator-owned matched pier/ferry/bedroom ABBA + cold-reload save verification",
        "description": "Multi-workload clean native timing/parity and ordinary diary save/cold reload",
    },
}

ALL_OFFLINE = [
    "vu1_offline",
    "ee_ipu_offline",
    "iop_ctest",
    "gs_ordered_replay",
    "checkpoint_selftest",
]

# Rules map normalized repo/upstream paths to categories and required test suites.
# Shared headers and timing/build-wide changes expand to all affected consumers.
RULES = [
    {
        "name": "docs_only",
        "patterns": [
            r"^README\.md$",
            r"^AGENTS\.md$",
            r"^ANTIGRAVITY\.md$",
            r"^HANDOFF\.md$",
            r"^notes/.*\.md$",
            r"^docs/.*\.md$",
            r"^\.gitignore$",
        ],
        "tests": [],
        "rationale": "Documentation/policy only; verify links, commands, and claims without binary or game replays.",
        "expand_all": False,
    },
    {
        "name": "shared_header_or_timing",
        "patterns": [
            r"(^|/)ps2_runtime\.h$",
            r"(^|/)ps2_memory\.h$",
            r"(^|/)ps2_syscalls\.h$",
            r"(^|/)ee_scheduler\.(h|hpp|cpp)$",
            r"(^|/)EeScheduler\.(h|hpp|cpp)$",
            r"(^|/)ps2_clock\.(h|hpp|cpp)$",
            r"(^|/)ps2_dma\.(h|hpp|cpp)$",
            r"^patches/ps2recomp-ee-(alarm-preemption|callback-stacks|event-batch|main-thread-boot-priority|short-deadline-wait)\.patch$",
            r"^patches/ps2recomp-msvc-vu-ltcg\.patch$",
            r"(^|/)CMakeLists\.txt$",
        ],
        "tests": [*ALL_OFFLINE, "short_diary_native", "full_integration"],
        "rationale": "Shared header, EE scheduler/timing, DMA, or global build flags affect multiple subsystems; expand to all offline suites plus short native and multi-workload integration.",
        "expand_all": True,
    },
    {
        "name": "vu1",
        "patterns": [
            r"(^|/)ps2_vu1?.*\.(h|hpp|cpp|c)$",
            r"(^|/)vu1?_.*\.(h|hpp|cpp|c)$",
            r"(^|/)vif1?.*\.(h|hpp|cpp|c)$",
            r"^patches/ps2recomp-(vu|vif1)-.*\.patch$",
            r"^tests/vif1-upload/",
            r"^local/whole-vu-operation/vu-agent/",
        ],
        "tests": ["vu1_offline", "short_diary_native"],
        "rationale": "VU1/VIF1 change: run captured VU1 differential cases (splits, fallback, negative controls) first; confirm real admissions on short native route.",
        "expand_all": False,
    },
    {
        "name": "ee_ipu",
        "patterns": [
            r"(^|/)ps2_ipu.*\.(h|hpp|cpp|c)$",
            r"(^|/)ipu_.*\.(h|hpp|cpp|c)$",
            r"^local/whole-vu-operation/ee-agent/",
            r"^local/ee-replay-turnaround/compare\.py$",
        ],
        "tests": ["ee_ipu_offline", "checkpoint_selftest", "short_diary_native"],
        "rationale": "EE/IPU FIFO or deadline change: run offline FIFO equivalence and ferry RGBA/PCM parity plus checkpoint selftest before native replay.",
        "expand_all": False,
    },
    {
        "name": "gs_graphics",
        "patterns": [
            r"(^|/)gs_.*\.(h|hpp|cpp|c|comp|vert|frag)$",
            r"(^|/)gif_.*\.(h|hpp|cpp|c)$",
            r"(^|/)runtime/gs/",
            r"^patches/ps2recomp-(gs|gif)-.*\.patch$",
            r"^tests/gs-frame-smoke/",
            r"^local/gpu-coherence/",
        ],
        "tests": ["gs_ordered_replay", "checkpoint_selftest"],
        "rationale": "GS/GIF/Vulkan change: run ordered CPU GS replay, texture coherence, copied-page checkpoint, and raster worker dependency/participant checks.",
        "expand_all": False,
    },
    {
        "name": "iop_padman_cdvd",
        "patterns": [
            r"(^|/)iop_.*\.(h|hpp|cpp|c)$",
            r"(^|/)ps2xIOP/",
            r"(^|/)ps2_sif.*\.(h|hpp|cpp|c)$",
            r"(^|/)ps2_cdvd.*\.(h|hpp|cpp|c)$",
            r"^patches/ps2recomp-(iop|cdvd|sif)-.*\.patch$",
            r"^local/whole-vu-operation/coordinator/(run-diary-short|freeze-diary-pad)\.py$",
            r"^local/whole-vu-operation/gpu-agent/diary-short/",
        ],
        "tests": ["iop_ctest", "gs_ordered_replay", "short_diary_native"],
        "rationale": "IOP/PADMAN/SIO2/CDVD/SIF or diary input/capture change: run all five Release IOP CTest suites, diary-short comparator checks, and short native diary replay.",
        "expand_all": False,
    },
    {
        "name": "translator_dispatch",
        "patterns": [
            r"^ee-entry-seeds\.csv$",
            r"(^|/)ps2xRecomp/",
            r"(^|/)recompiler/",
            r"(^|/)ps2_entry_runner\.(h|hpp|cpp)$",
        ],
        "tests": ["dispatch_coverage", *ALL_OFFLINE, "short_diary_native"],
        "rationale": "Translator, seed table, or entry runner change: verify dispatch coverage and all offline suites before confirming on native baseline.",
        "expand_all": True,
    },
    {
        "name": "checkpoint_state",
        "patterns": [
            r"^local/testing-accel/checkpoint/",
            r"(^|/)checkpoint.*\.(h|hpp|cpp|py)$",
        ],
        "tests": ["checkpoint_selftest", "gs_ordered_replay"],
        "rationale": "Checkpoint serialization/restore change: run checkpoint selftest and GS copied-page/texture-page state checks.",
        "expand_all": False,
    },
]


def normalize_path(raw: str) -> str:
    p = raw.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def select_tests(changed_paths: list[str]) -> dict:
    selected_set: set[str] = set()
    rationale: list[dict] = []
    uncovered: list[str] = []
    expanded = False

    for raw in changed_paths:
        path = normalize_path(raw)
        if not path:
            continue
        matched_any = False
        for rule in RULES:
            if any(re.search(pat, path, re.IGNORECASE) for pat in rule["patterns"]):
                matched_any = True
                selected_set.update(rule["tests"])
                if rule["expand_all"]:
                    expanded = True
                rationale.append({
                    "path": path,
                    "category": rule["name"],
                    "tests": list(rule["tests"]),
                    "reason": rule["rationale"],
                })
                break
        if not matched_any:
            uncovered.append(path)

    # If any path is uncovered, conservatively expand to all offline suites so nothing slips through.
    if uncovered:
        selected_set.update(ALL_OFFLINE)
        expanded = True
        rationale.append({
            "path": "<uncovered>",
            "category": "uncovered_fallback",
            "tests": list(ALL_OFFLINE),
            "reason": "Uncovered path(s) present; conservatively expanded to all offline suites.",
        })

    ordered_keys = list(SUITES.keys())
    selected = [k for k in ordered_keys if k in selected_set]
    skipped = [k for k in ordered_keys if k not in selected_set]
    offline_est = sum(SUITES[k]["est_s"] for k in selected if SUITES[k]["tier"] == "offline")
    total_est = sum(SUITES[k]["est_s"] for k in selected)

    return {
        "changed_paths": [normalize_path(p) for p in changed_paths if p.strip()],
        "expanded_to_consumers": expanded,
        "selected_tests": [
            {"name": k, "tier": SUITES[k]["tier"], "est_s": SUITES[k]["est_s"], "command": SUITES[k]["command"]}
            for k in selected
        ],
        "selected_names": selected,
        "skipped_tests": skipped,
        "uncovered_paths": uncovered,
        "estimated_offline_s": round(offline_est, 1),
        "estimated_total_s": round(total_est, 1),
        "rationale": rationale,
    }


def git_changed_paths(diff_ref: str | None) -> list[str]:
    cmd = ["git", "-c", "safe.directory=*", "diff", "--name-only"]
    if diff_ref:
        cmd.append(diff_ref)
    proc = subprocess.run(cmd, cwd=PORT_ROOT, capture_output=True, text=True, check=True)
    paths = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if not diff_ref:
        # Also include staged changes
        proc2 = subprocess.run(
            ["git", "-c", "safe.directory=*", "diff", "--cached", "--name-only"],
            cwd=PORT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        for line in proc2.stdout.splitlines():
            if line.strip() and line.strip() not in paths:
                paths.append(line.strip())
    return paths


def run_self_test() -> dict:
    scenarios = [
        {
            "name": "vu1_only",
            "paths": ["patches/ps2recomp-vu-cycle-boundary-retirement.patch"],
            "must_include": ["vu1_offline", "short_diary_native"],
            "must_exclude": ["gs_ordered_replay", "iop_ctest", "ee_ipu_offline", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "ipu_only",
            "paths": ["local/whole-vu-operation/ee-agent/ipu-bulk-scratch/ferry-parity/check.py"],
            "must_include": ["ee_ipu_offline", "checkpoint_selftest", "short_diary_native"],
            "must_exclude": ["vu1_offline", "iop_ctest", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "gs_only",
            "paths": ["patches/ps2recomp-gs-ct32-upload.patch", "local/gpu-coherence/gs_texture_coherence.cpp"],
            "must_include": ["gs_ordered_replay", "checkpoint_selftest"],
            "must_exclude": ["vu1_offline", "ee_ipu_offline", "iop_ctest", "short_diary_native"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "shared_header_expansion",
            "paths": ["ps2xRuntime/include/runtime/ps2_runtime.h"],
            "must_include": [*ALL_OFFLINE, "short_diary_native", "full_integration"],
            "must_exclude": [],
            "expect_uncovered": [],
            "expect_expanded": True,
        },
        {
            "name": "iop_padman",
            "paths": ["patches/ps2recomp-iop-sio2-start-reply.patch"],
            "must_include": ["iop_ctest", "gs_ordered_replay", "short_diary_native"],
            "must_exclude": ["vu1_offline", "ee_ipu_offline", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "docs_only",
            "paths": ["notes/development-tools.md", "README.md"],
            "must_include": [],
            "must_exclude": list(SUITES.keys()),
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "uncovered_conservative_fallback",
            "paths": ["mystery/new_subsystem.cpp"],
            "must_include": ALL_OFFLINE,
            "must_exclude": ["full_integration"],
            "expect_uncovered": ["mystery/new_subsystem.cpp"],
            "expect_expanded": True,
        },
    ]

    results = []
    all_ok = True
    for sc in scenarios:
        out = select_tests(sc["paths"])
        sel = set(out["selected_names"])
        missing = [t for t in sc["must_include"] if t not in sel]
        unexpected = [t for t in sc["must_exclude"] if t in sel]
        uncov_ok = out["uncovered_paths"] == sc["expect_uncovered"]
        exp_ok = out["expanded_to_consumers"] == sc["expect_expanded"]
        ok = not missing and not unexpected and uncov_ok and exp_ok
        if not ok:
            all_ok = False
        results.append({
            "scenario": sc["name"],
            "passed": ok,
            "paths": sc["paths"],
            "selected": out["selected_names"],
            "skipped": out["skipped_tests"],
            "uncovered": out["uncovered_paths"],
            "expanded": out["expanded_to_consumers"],
            "estimated_offline_s": out["estimated_offline_s"],
            "missing": missing,
            "unexpected": unexpected,
        })
    return {
        "passed": all_ok,
        "scenarios_passed": sum(1 for r in results if r["passed"]),
        "scenarios_total": len(results),
        "scenarios": results,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="Changed file paths")
    parser.add_argument("--git-diff", nargs="?", const="", default=None,
                        help="Read changed paths from git diff (optional ref, e.g. HEAD~1)")
    parser.add_argument("--self-test", action="store_true", help="Run built-in 7-scenario self-test")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    if args.self_test:
        res = run_self_test()
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            for s in res["scenarios"]:
                status = "PASS" if s["passed"] else "FAIL"
                print(f"[{status}] {s['scenario']}: selected={s['selected']} uncovered={s['uncovered']}")
            print(f"Self-test: {res['scenarios_passed']}/{res['scenarios_total']} passed")
        sys.exit(0 if res["passed"] else 1)

    paths = list(args.paths)
    if args.git_diff is not None:
        paths.extend(git_changed_paths(args.git_diff or None))
    if not paths:
        parser.error("Provide changed file paths, --git-diff, or --self-test.")

    out = select_tests(paths)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print("Selected:", ", ".join(out["selected_names"]) or "(none)")
        print("Skipped:", ", ".join(out["skipped_tests"]) or "(none)")
        print("Uncovered:", ", ".join(out["uncovered_paths"]) or "(none)")
        print(f"Expanded to consumers: {out['expanded_to_consumers']} | Est offline: {out['estimated_offline_s']}s")
        for r in out["rationale"]:
            print(f"  - {r['path']} [{r['category']}]: {r['reason']}")


if __name__ == "__main__":
    main()
