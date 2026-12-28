"""Automated change-based regression test selector and offline runner per notes/development-tools.md."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


def find_port_root(start: Path | None = None) -> Path:
    cur = (start or Path(__file__).resolve()).parent
    for candidate in (cur, *cur.parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / "patches").is_dir():
            return candidate
    return Path(__file__).resolve().parents[2]


PORT_ROOT = find_port_root()

# Test suite registry: ordered from fastest offline check to broadest integration.
# Every runnable_offline suite uses a repo-relative entry_path and argv template
# ("{python}" resolves to sys.executable at runtime).
SUITES: dict[str, dict] = {
    "vu1_offline": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 4.0,
        "entry_path": "local/testing-accel/offline-diff/run_offline_diff.py",
        "argv": ["{python}", "-B", "local/testing-accel/offline-diff/run_offline_diff.py", "--suite", "vu1"],
        "freshness_pairs": [],
        "required_output": "[vu1] PASS",
        "description": "Captured VU1 cases (0x0530/0x0288/short/1188/xgkick) with budget splits, fallback, negative controls",
    },
    "vif1_unpack_bench": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.2,
        "entry_path": "local/testing-accel/vif1-batch-opt/bench_vif1_unpack.exe",
        "argv": ["local/testing-accel/vif1-batch-opt/bench_vif1_unpack.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/vif1-batch-opt/bench_vif1_unpack.exe",
                [
                    "local/testing-accel/vif1-batch-opt/bench_vif1_unpack.cpp",
                    "local/testing-accel/vif1-batch-opt/ps2_vif1_interpreter.cpp",
                ],
            ),
        ],
        "required_output": "parity_fnv64=",
        "description": "VIF1 unpack fast-path parity and microbenchmark against stock unpack",
    },
    "ee_ipu_offline": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 1.5,
        "entry_path": "local/testing-accel/offline-diff/run_offline_diff.py",
        "argv": ["{python}", "-B", "local/testing-accel/offline-diff/run_offline_diff.py", "--suite", "ee"],
        "freshness_pairs": [],
        "required_output": "[ee] PASS",
        "description": "EE compare.py self-test, IPU stock/bulk FIFO equivalence, ferry RGBA/PCM parity negative controls",
    },
    "iop_ctest": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 1.5,
        "entry_path": "local/testing-accel/offline-diff/run_offline_diff.py",
        "argv": ["{python}", "-B", "local/testing-accel/offline-diff/run_offline_diff.py", "--suite", "iop"],
        "freshness_pairs": [],
        "required_output": "[iop] PASS",
        "description": "All five matching Release IOP CTest suites (compatibility, emulator, import, import_version, spu2)",
    },
    "gs_ordered_replay": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 2.0,
        "entry_path": "local/testing-accel/gfx-select/run_gfx_replay.py",
        "argv": ["{python}", "-B", "local/testing-accel/gfx-select/run_gfx_replay.py", "--repeats", "1"],
        "freshness_pairs": [
            ("local/gpu-coherence/gs_texture_coherence.exe", ["local/gpu-coherence/gs_texture_coherence.cpp"]),
            ("local/gpu-coherence/gs_copied_page_checkpoint.exe", ["local/gpu-coherence/gs_copied_page_checkpoint.cpp"]),
            ("local/gpu-coherence/gs_raster_dependency.exe", ["local/gpu-coherence/gs_raster_dependency.cpp"]),
            ("local/gpu-coherence/gs_raster_participants.exe", ["local/gpu-coherence/gs_raster_participants.cpp"]),
            ("local/gpu-coherence/gs_texture_page_state.exe", ["local/gpu-coherence/gs_texture_page_state.cpp"]),
        ],
        "required_output": "passed=True",
        "description": "Ordered CPU GS replay, texture coherence, copied-page checkpoint, raster dependency/participants, diary-short comparator",
    },
    "gs_multi_tri_bench": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.3,
        "entry_path": "local/testing-accel/vif1-batch-opt/bench_multi_tri.exe",
        "argv": ["local/testing-accel/vif1-batch-opt/bench_multi_tri.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/vif1-batch-opt/bench_multi_tri.exe",
                [
                    "local/testing-accel/vif1-batch-opt/bench_multi_tri.cpp",
                    "local/testing-accel/vif1-batch-opt/gs_frontend.cpp",
                    "local/testing-accel/vif1-batch-opt/gs_cpu_backend.cpp",
                ],
            ),
        ],
        "required_output": "fast_multi=",
        "description": "GS multi-triangle FastCommand batch producer/drain parity and microbenchmark",
    },
    "gs_cpu_opt_bench": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.8,
        "entry_path": "local/testing-accel/gs-cpu-opt/bench_gs_opt.exe",
        "argv": ["local/testing-accel/gs-cpu-opt/bench_gs_opt.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/gs-cpu-opt/bench_gs_opt.exe",
                [
                    "local/testing-accel/gs-cpu-opt/bench_gs_opt.cpp",
                    "local/testing-accel/gs-cpu-opt/gs_cpu_backend.cpp",
                ],
            ),
        ],
        "required_output": "BENCH OK",
        "description": "GS CPU raster optimization bit-exact VRAM/RGBA parity and microbenchmark",
    },
    "checkpoint_selftest": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 1.6,
        "entry_path": "local/testing-accel/checkpoint/checkpoint_selftest.exe",
        "argv": ["local/testing-accel/checkpoint/checkpoint_selftest.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/checkpoint/checkpoint_selftest.exe",
                [
                    "tests/checkpoint/checkpoint_selftest.cpp",
                    "local/testing-accel/checkpoint/checkpoint_selftest.cpp",
                ],
            ),
        ],
        "required_output": '"passed": true',
        "description": "Synthetic restart-boundary checkpoint restore, determinism, and incompatible-state rejection",
    },
    "dispatch_coverage": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.4,
        "entry_path": "local/ee-replay-turnaround/graft/dispatch-coverage.py",
        "argv": ["{python}", "-B", "local/ee-replay-turnaround/graft/dispatch-coverage.py"],
        "freshness_pairs": [],
        "required_output": "removed alias detected",
        "description": "Direct/indirect dispatch registration coverage and removed-alias negative check",
    },
    "title_dispatch_witness": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.3,
        "entry_path": "local/ee-replay-turnaround/check-title-dispatch.py",
        "argv": ["{python}", "-B", "local/ee-replay-turnaround/check-title-dispatch.py"],
        "freshness_pairs": [],
        "required_output": "negative control passed",
        "description": "Sparse retained native title dispatch witness verification and negative control",
    },
    "short_diary_native": {
        "kind": "live_coordinator",
        "tier": "short_native",
        "est_s": 120.0,
        "entry_path": "local/whole-vu-operation/coordinator/run-diary-short.py",
        "argv": None,
        "command_display": "python -B local/whole-vu-operation/coordinator/run-diary-short.py <label> <off|on> <sha256>",
        "freshness_pairs": [],
        "description": "Coordinator-owned bounded native diary prefix replay (requires aligned lit-frame rule)",
    },
    "full_integration": {
        "kind": "manual_only",
        "tier": "integration",
        "est_s": 600.0,
        "entry_path": None,
        "argv": None,
        "command_display": "Coordinator-owned matched pier/ferry/bedroom ABBA + cold-reload save verification",
        "freshness_pairs": [],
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
            r"^patches/ps2recomp-ee-(alarm-preemption|callback-stacks|event-batch|main-thread-boot-priority|short-deadline-wait|fast-deadline-poll|fast-dispatch|fast-event-poll|fast-timer-step|monotonic-pacing)\.patch$",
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
            r"^local/testing-accel/vu1-(full|simd)/",
        ],
        "tests": ["vu1_offline", "vif1_unpack_bench", "short_diary_native"],
        "rationale": "VU1/VIF1 change: run captured VU1 differential cases (splits, fallback, negative controls) and VIF1 unpack parity first; confirm real admissions on short native route.",
        "expand_all": False,
    },
    {
        "name": "ee_ipu",
        "patterns": [
            r"(^|/)ps2_ipu.*\.(h|hpp|cpp|c)$",
            r"(^|/)ipu_.*\.(h|hpp|cpp|c)$",
            r"^patches/ps2recomp-(ipu|ee-ipu)-.*\.patch$",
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
            r"^local/testing-accel/gs-(cpu-opt|frontend-opt)/",
        ],
        "tests": ["gs_ordered_replay", "gs_multi_tri_bench", "gs_cpu_opt_bench", "checkpoint_selftest"],
        "rationale": "GS/GIF/Vulkan change: run ordered CPU GS replay, texture coherence, copied-page checkpoint, multi-tri/raster parity checks, and checkpoint selftest.",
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
        "tests": ["dispatch_coverage", "title_dispatch_witness", *ALL_OFFLINE, "short_diary_native"],
        "rationale": "Translator, seed table, or entry runner change: verify dispatch coverage, title witnesses, and all offline suites before confirming on native baseline.",
        "expand_all": True,
    },
    {
        "name": "checkpoint_state",
        "patterns": [
            r"^local/testing-accel/checkpoint/",
            r"^tests/checkpoint/",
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


def format_command(spec: dict) -> str:
    if spec.get("command_display"):
        return spec["command_display"]
    argv = spec.get("argv") or []
    parts = ["python" if a == "{python}" else a for a in argv]
    return " ".join(parts)


def check_freshness(spec: dict, root: Path = PORT_ROOT) -> tuple[str, list[dict]]:
    pairs = spec.get("freshness_pairs") or []
    if not pairs:
        return "n/a", []
    stale: list[dict] = []
    for exe_rel, src_rels in pairs:
        exe_path = root / exe_rel
        if not exe_path.is_file():
            continue
        exe_mtime = exe_path.stat().st_mtime
        for src_rel in src_rels:
            src_path = root / src_rel
            if src_path.is_file():
                src_mtime = src_path.stat().st_mtime
                if src_mtime > exe_mtime:
                    stale.append({
                        "binary": exe_rel,
                        "source": src_rel,
                        "binary_mtime": round(exe_mtime, 3),
                        "source_mtime": round(src_mtime, 3),
                    })
    return ("stale_binary" if stale else "fresh"), stale


def inspect_suite(name: str, spec: dict, root: Path = PORT_ROOT) -> dict:
    kind = spec["kind"]
    entry_rel = spec.get("entry_path")
    missing_paths: list[str] = []

    if entry_rel is not None:
        if not (root / entry_rel).is_file():
            missing_paths.append(entry_rel)
    for exe_rel, _ in spec.get("freshness_pairs") or []:
        if exe_rel != entry_rel and not (root / exe_rel).is_file():
            missing_paths.append(exe_rel)

    if kind == "manual_only":
        status = "manual_only"
    elif missing_paths:
        status = "unavailable"
    else:
        status = "available"

    freshness, stale_details = check_freshness(spec, root=root)
    return {
        "name": name,
        "kind": kind,
        "tier": spec["tier"],
        "est_s": spec["est_s"],
        "status": status,
        "entry_path": entry_rel,
        "missing_paths": missing_paths,
        "freshness": freshness,
        "stale_details": stale_details,
        "command": format_command(spec),
    }


def verify_commands(
    suite_names: list[str] | None = None,
    registry: dict[str, dict] | None = None,
    root: Path = PORT_ROOT,
) -> dict:
    reg = registry if registry is not None else SUITES
    names = list(suite_names) if suite_names is not None else list(reg.keys())
    entries = [inspect_suite(k, reg[k], root=root) for k in names]
    unavailable_offline = [
        e for e in entries if e["kind"] == "runnable_offline" and e["status"] != "available"
    ]
    stale_offline = [
        e for e in entries if e["kind"] == "runnable_offline" and e["freshness"] == "stale_binary"
    ]
    unavailable_other = [
        e for e in entries if e["kind"] != "runnable_offline" and e["status"] == "unavailable"
    ]
    passed = not unavailable_offline and not stale_offline
    return {
        "passed": passed,
        "checked_count": len(entries),
        "runnable_offline_count": sum(1 for e in entries if e["kind"] == "runnable_offline"),
        "unavailable_offline": [
            {"name": e["name"], "missing_paths": e["missing_paths"]} for e in unavailable_offline
        ],
        "stale_offline": [
            {"name": e["name"], "stale_details": e["stale_details"]} for e in stale_offline
        ],
        "unavailable_non_offline": [
            {"name": e["name"], "kind": e["kind"], "missing_paths": e["missing_paths"]}
            for e in unavailable_other
        ],
        "suites": entries,
    }


def select_tests(
    changed_paths: list[str],
    registry: dict[str, dict] | None = None,
    root: Path = PORT_ROOT,
) -> dict:
    reg = registry if registry is not None else SUITES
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

    if uncovered:
        selected_set.update(ALL_OFFLINE)
        expanded = True
        rationale.append({
            "path": "<uncovered>",
            "category": "uncovered_fallback",
            "tests": list(ALL_OFFLINE),
            "reason": "Uncovered path(s) present; conservatively expanded to all offline suites.",
        })

    ordered_keys = list(reg.keys())
    selected = [k for k in ordered_keys if k in selected_set]
    skipped = [k for k in ordered_keys if k not in selected_set]
    selected_entries = [inspect_suite(k, reg[k], root=root) for k in selected]
    offline_est = sum(e["est_s"] for e in selected_entries if e["kind"] == "runnable_offline")
    total_est = sum(e["est_s"] for e in selected_entries)

    return {
        "changed_paths": [normalize_path(p) for p in changed_paths if p.strip()],
        "expanded_to_consumers": expanded,
        "selected_tests": selected_entries,
        "selected_names": selected,
        "skipped_tests": skipped,
        "uncovered_paths": uncovered,
        "estimated_offline_s": round(offline_est, 2),
        "estimated_total_s": round(total_est, 2),
        "rationale": rationale,
    }


def validate_execution(expected_ids: list[str], executed_results: list[dict]) -> dict:
    completed_ids = [r["name"] for r in executed_results]
    failed_ids = [r["name"] for r in executed_results if not r.get("passed", False)]
    missing_ids = [tid for tid in expected_ids if tid not in completed_ids]

    if expected_ids and not executed_results:
        return {
            "passed": False,
            "reason": "zero_execution",
            "expected_ids": expected_ids,
            "completed_ids": completed_ids,
            "missing_ids": missing_ids,
            "failed_ids": failed_ids,
        }
    if missing_ids:
        return {
            "passed": False,
            "reason": "partial_execution",
            "expected_ids": expected_ids,
            "completed_ids": completed_ids,
            "missing_ids": missing_ids,
            "failed_ids": failed_ids,
        }
    if failed_ids:
        return {
            "passed": False,
            "reason": "test_failure",
            "expected_ids": expected_ids,
            "completed_ids": completed_ids,
            "missing_ids": missing_ids,
            "failed_ids": failed_ids,
        }
    return {
        "passed": True,
        "reason": "ok",
        "expected_ids": expected_ids,
        "completed_ids": completed_ids,
        "missing_ids": [],
        "failed_ids": [],
    }


def _resolve_argv(argv_template: list[str], root: Path) -> list[str]:
    out = []
    for idx, token in enumerate(argv_template):
        if token == "{python}":
            out.append(sys.executable)
        elif idx == 0 and not Path(token).is_absolute():
            out.append(str(root / token))
        else:
            out.append(token)
    return out


def run_selected_suites(
    selected_entries: list[dict],
    registry: dict[str, dict] | None = None,
    root: Path = PORT_ROOT,
) -> dict:
    reg = registry if registry is not None else SUITES
    t_total_start = time.perf_counter()
    t_setup_start = time.perf_counter()

    offline_entries = [e for e in selected_entries if e["kind"] == "runnable_offline"]
    deferred_entries = [e for e in selected_entries if e["kind"] != "runnable_offline"]
    expected_ids = [e["name"] for e in offline_entries]

    unavailable = [e for e in offline_entries if e["status"] != "available"]
    stale = [e for e in offline_entries if e["freshness"] == "stale_binary"]
    setup_s = time.perf_counter() - t_setup_start

    if unavailable:
        return {
            "passed": False,
            "reason": "missing_command",
            "setup_s": round(setup_s, 4),
            "execution_s": 0.0,
            "total_s": round(time.perf_counter() - t_total_start, 4),
            "expected_test_ids": expected_ids,
            "completed_test_ids": [],
            "failed_test_ids": [],
            "unavailable": [{"name": e["name"], "missing_paths": e["missing_paths"]} for e in unavailable],
            "stale": [],
            "results": [],
            "deferred": [{"name": e["name"], "kind": e["kind"], "status": e["status"]} for e in deferred_entries],
        }

    if stale:
        return {
            "passed": False,
            "reason": "stale_binary",
            "setup_s": round(setup_s, 4),
            "execution_s": 0.0,
            "total_s": round(time.perf_counter() - t_total_start, 4),
            "expected_test_ids": expected_ids,
            "completed_test_ids": [],
            "failed_test_ids": [],
            "unavailable": [],
            "stale": [{"name": e["name"], "stale_details": e["stale_details"]} for e in stale],
            "results": [],
            "deferred": [{"name": e["name"], "kind": e["kind"], "status": e["status"]} for e in deferred_entries],
        }

    t_exec_start = time.perf_counter()
    results: list[dict] = []
    for entry in offline_entries:
        spec = reg[entry["name"]]
        argv = _resolve_argv(spec["argv"], root)
        tc = time.perf_counter()
        proc = subprocess.run(
            argv,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=120,
        )
        dt = time.perf_counter() - tc
        combined = (proc.stdout + "\n" + proc.stderr).strip()
        req_sub = spec.get("required_output")
        sub_ok = (not req_sub) or (req_sub in combined)
        ok = (proc.returncode == 0) and sub_ok
        tail = combined.splitlines()[-2:] if combined else []
        results.append({
            "name": entry["name"],
            "passed": ok,
            "exit_code": proc.returncode,
            "elapsed_s": round(dt, 4),
            "required_output_matched": sub_ok,
            "output_tail": tail,
        })
    execution_s = time.perf_counter() - t_exec_start
    total_s = time.perf_counter() - t_total_start

    verdict = validate_execution(expected_ids, results)
    return {
        "passed": verdict["passed"],
        "reason": verdict["reason"],
        "setup_s": round(setup_s, 4),
        "execution_s": round(execution_s, 4),
        "total_s": round(total_s, 4),
        "expected_test_ids": verdict["expected_ids"],
        "completed_test_ids": verdict["completed_ids"],
        "missing_test_ids": verdict["missing_ids"],
        "failed_test_ids": verdict["failed_ids"],
        "unavailable": [],
        "stale": [],
        "results": results,
        "deferred": [{"name": e["name"], "kind": e["kind"], "status": e["status"]} for e in deferred_entries],
    }


def git_changed_paths(diff_ref: str | None) -> list[str]:
    cmd = ["git", "-c", "safe.directory=*", "diff", "--name-only"]
    if diff_ref:
        cmd.append(diff_ref)
    proc = subprocess.run(cmd, cwd=PORT_ROOT, capture_output=True, text=True, check=True)
    paths = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if not diff_ref:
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
    # (a) Mapping scenarios
    scenarios = [
        {
            "name": "vu1_only",
            "paths": ["patches/ps2recomp-vu-cycle-boundary-retirement.patch"],
            "must_include": ["vu1_offline", "vif1_unpack_bench", "short_diary_native"],
            "must_exclude": ["gs_ordered_replay", "iop_ctest", "ee_ipu_offline", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "vif1_fast_unpack",
            "paths": ["patches/ps2recomp-vif1-fast-unpack.patch"],
            "must_include": ["vu1_offline", "vif1_unpack_bench", "short_diary_native"],
            "must_exclude": ["gs_ordered_replay", "iop_ctest", "ee_ipu_offline", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "gs_multi_tri_batch",
            "paths": ["patches/ps2recomp-gs-multi-tri-batch.patch"],
            "must_include": ["gs_ordered_replay", "gs_multi_tri_bench", "gs_cpu_opt_bench", "checkpoint_selftest"],
            "must_exclude": ["vu1_offline", "ee_ipu_offline", "iop_ctest", "short_diary_native"],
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
            "must_include": ["gs_ordered_replay", "gs_multi_tri_bench", "gs_cpu_opt_bench", "checkpoint_selftest"],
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
            "name": "translator_dispatch_seeds",
            "paths": ["ee-entry-seeds.csv"],
            "must_include": ["dispatch_coverage", "title_dispatch_witness", *ALL_OFFLINE, "short_diary_native"],
            "must_exclude": ["full_integration"],
            "expect_uncovered": [],
            "expect_expanded": True,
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

    mapping_results = []
    mapping_ok = True
    for sc in scenarios:
        out = select_tests(sc["paths"])
        sel = set(out["selected_names"])
        missing = [t for t in sc["must_include"] if t not in sel]
        unexpected = [t for t in sc["must_exclude"] if t in sel]
        uncov_ok = out["uncovered_paths"] == sc["expect_uncovered"]
        exp_ok = out["expanded_to_consumers"] == sc["expect_expanded"]
        kinds_ok = all(
            e["kind"] in ("runnable_offline", "live_coordinator", "manual_only")
            for e in out["selected_tests"]
        )
        ok = not missing and not unexpected and uncov_ok and exp_ok and kinds_ok
        if not ok:
            mapping_ok = False
        mapping_results.append({
            "scenario": sc["name"],
            "passed": ok,
            "selected": out["selected_names"],
            "missing": missing,
            "unexpected": unexpected,
        })

    # Verify live registry has zero missing commands and zero stale binaries
    live_verify = verify_commands()

    # Negative controls (b, c, d, e)
    negatives: dict[str, dict] = {}
    with tempfile.TemporaryDirectory(prefix="selector-selftest-") as tmp:
        tmp_root = Path(tmp)

        # (b) Missing-command rejection (regression for issue #0028)
        missing_reg = {
            "missing_probe": {
                "kind": "runnable_offline",
                "tier": "offline",
                "est_s": 1.0,
                "entry_path": "local/testing-accel/checkpoint/checkpoint_trial.py",
                "argv": ["{python}", "-B", "local/testing-accel/checkpoint/checkpoint_trial.py", "--self-test"],
                "freshness_pairs": [],
            }
        }
        v_miss = verify_commands(["missing_probe"], registry=missing_reg, root=tmp_root)
        r_miss = run_selected_suites(
            [inspect_suite("missing_probe", missing_reg["missing_probe"], root=tmp_root)],
            registry=missing_reg,
            root=tmp_root,
        )
        negatives["missing_command_rejection"] = {
            "passed": (
                not v_miss["passed"]
                and len(v_miss["unavailable_offline"]) == 1
                and v_miss["unavailable_offline"][0]["missing_paths"]
                == ["local/testing-accel/checkpoint/checkpoint_trial.py"]
                and not r_miss["passed"]
                and r_miss["reason"] == "missing_command"
            ),
            "verify_passed": v_miss["passed"],
            "run_reason": r_miss["reason"],
            "missing_paths": v_miss["unavailable_offline"][0]["missing_paths"] if v_miss["unavailable_offline"] else [],
        }

        # (c) Stale-binary rejection (source .cpp newer than .exe)
        fake_exe = tmp_root / "probe.exe"
        fake_cpp = tmp_root / "probe.cpp"
        fake_exe.write_bytes(b"MZ")
        fake_cpp.write_text("int main(){return 0;}\n", encoding="utf-8")
        now = time.time()
        os.utime(fake_exe, (now - 30.0, now - 30.0))
        os.utime(fake_cpp, (now, now))
        stale_reg = {
            "stale_probe": {
                "kind": "runnable_offline",
                "tier": "offline",
                "est_s": 1.0,
                "entry_path": "probe.exe",
                "argv": ["probe.exe"],
                "freshness_pairs": [("probe.exe", ["probe.cpp"])],
            }
        }
        v_stale = verify_commands(["stale_probe"], registry=stale_reg, root=tmp_root)
        r_stale = run_selected_suites(
            [inspect_suite("stale_probe", stale_reg["stale_probe"], root=tmp_root)],
            registry=stale_reg,
            root=tmp_root,
        )
        # Also confirm fresh binary passes freshness check
        os.utime(fake_exe, (now + 10.0, now + 10.0))
        v_fresh = verify_commands(["stale_probe"], registry=stale_reg, root=tmp_root)
        negatives["stale_binary_rejection"] = {
            "passed": (
                not v_stale["passed"]
                and len(v_stale["stale_offline"]) == 1
                and not r_stale["passed"]
                and r_stale["reason"] == "stale_binary"
                and v_fresh["passed"]
            ),
            "stale_verify_passed": v_stale["passed"],
            "stale_run_reason": r_stale["reason"],
            "fresh_verify_passed": v_fresh["passed"],
        }

        # (d) Zero and partial execution rejection
        z_verdict = validate_execution(["suite_a", "suite_b"], [])
        p_verdict = validate_execution(
            ["suite_a", "suite_b"],
            [{"name": "suite_a", "passed": True, "exit_code": 0}],
        )
        negatives["zero_and_partial_execution_rejection"] = {
            "passed": (
                not z_verdict["passed"]
                and z_verdict["reason"] == "zero_execution"
                and not p_verdict["passed"]
                and p_verdict["reason"] == "partial_execution"
                and p_verdict["missing_ids"] == ["suite_b"]
            ),
            "zero_reason": z_verdict["reason"],
            "partial_reason": p_verdict["reason"],
            "partial_missing": p_verdict["missing_ids"],
        }

        # (e) Deliberate failing-test rejection
        fail_script = tmp_root / "fail_probe.py"
        fail_script.write_text("print('deliberate failure'); raise SystemExit(1)\n", encoding="utf-8")
        fail_reg = {
            "failing_probe": {
                "kind": "runnable_offline",
                "tier": "offline",
                "est_s": 0.1,
                "entry_path": "fail_probe.py",
                "argv": ["{python}", "-B", "fail_probe.py"],
                "freshness_pairs": [],
            }
        }
        r_fail = run_selected_suites(
            [inspect_suite("failing_probe", fail_reg["failing_probe"], root=tmp_root)],
            registry=fail_reg,
            root=tmp_root,
        )
        negatives["failing_test_rejection"] = {
            "passed": (
                not r_fail["passed"]
                and r_fail["reason"] == "test_failure"
                and r_fail["failed_test_ids"] == ["failing_probe"]
                and len(r_fail["results"]) == 1
                and r_fail["results"][0]["exit_code"] == 1
            ),
            "run_reason": r_fail["reason"],
            "failed_test_ids": r_fail["failed_test_ids"],
            "exit_code": r_fail["results"][0]["exit_code"] if r_fail["results"] else None,
        }

    negatives_ok = all(v["passed"] for v in negatives.values())
    all_ok = mapping_ok and live_verify["passed"] and negatives_ok
    return {
        "passed": all_ok,
        "scenarios_passed": sum(1 for r in mapping_results if r["passed"]),
        "scenarios_total": len(mapping_results),
        "live_registry_verified": live_verify["passed"],
        "negatives_passed": sum(1 for v in negatives.values() if v["passed"]),
        "negatives_total": len(negatives),
        "scenarios": mapping_results,
        "negatives": negatives,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="Changed file paths")
    parser.add_argument("--git-diff", nargs="?", const="", default=None,
                        help="Read changed paths from git diff (optional ref, e.g. HEAD~1)")
    parser.add_argument("--self-test", action="store_true", help="Run built-in mapping and negative-control self-test")
    parser.add_argument("--verify-commands", action="store_true",
                        help="Verify all runnable_offline commands exist and are fresh (non-zero on missing/stale)")
    parser.add_argument("--run", action="store_true",
                        help="Execute all selected runnable_offline checks with freshness and completion verification")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    if args.self_test:
        res = run_self_test()
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            for s in res["scenarios"]:
                status = "PASS" if s["passed"] else "FAIL"
                print(f"[{status}] map:{s['scenario']} -> {s['selected']}")
            for k, v in res["negatives"].items():
                status = "PASS" if v["passed"] else "FAIL"
                print(f"[{status}] neg:{k}")
            print(
                f"Self-test: mapping={res['scenarios_passed']}/{res['scenarios_total']} "
                f"registry_ok={res['live_registry_verified']} "
                f"negatives={res['negatives_passed']}/{res['negatives_total']}"
            )
        sys.exit(0 if res["passed"] else 1)

    paths = list(args.paths)
    if args.git_diff is not None:
        paths.extend(git_changed_paths(args.git_diff or None))

    if args.verify_commands and not paths:
        ver = verify_commands()
        if args.json:
            print(json.dumps(ver, indent=2))
        else:
            print(
                f"Verify commands: {'PASS' if ver['passed'] else 'FAIL'} "
                f"({ver['runnable_offline_count']} runnable_offline / {ver['checked_count']} total)"
            )
            for u in ver["unavailable_offline"]:
                print(f"  [MISSING] {u['name']}: {u['missing_paths']}")
            for s in ver["stale_offline"]:
                print(f"  [STALE] {s['name']}: {s['stale_details']}")
        sys.exit(0 if ver["passed"] else 1)

    if not paths:
        parser.error("Provide changed file paths, --git-diff, --verify-commands, or --self-test.")

    out = select_tests(paths)

    if args.verify_commands:
        ver = verify_commands(out["selected_names"])
        out["verification"] = ver
        if not ver["passed"]:
            if args.json:
                print(json.dumps(out, indent=2))
            else:
                print(f"Verify commands: FAIL unavailable={ver['unavailable_offline']} stale={ver['stale_offline']}")
            sys.exit(1)

    if args.run:
        run_res = run_selected_suites(out["selected_tests"])
        out["execution"] = run_res
        if args.json:
            print(json.dumps(out, indent=2))
        else:
            print(
                f"Run: {'PASS' if run_res['passed'] else 'FAIL'} reason={run_res['reason']} "
                f"setup={run_res['setup_s']}s exec={run_res['execution_s']}s total={run_res['total_s']}s"
            )
            for r in run_res["results"]:
                st = "PASS" if r["passed"] else "FAIL"
                print(f"  [{st}] {r['name']} ({r['elapsed_s']}s, exit={r['exit_code']})")
            if run_res["deferred"]:
                print("  Deferred (non-offline):", ", ".join(f"{d['name']}[{d['kind']}]" for d in run_res["deferred"]))
        sys.exit(0 if run_res["passed"] else 1)

    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print("Selected:", ", ".join(out["selected_names"]) or "(none)")
        print("Skipped:", ", ".join(out["skipped_tests"]) or "(none)")
        print("Uncovered:", ", ".join(out["uncovered_paths"]) or "(none)")
        print(f"Expanded to consumers: {out['expanded_to_consumers']} | Est offline: {out['estimated_offline_s']}s")
        for e in out["selected_tests"]:
            print(f"  - {e['name']} [{e['kind']}] status={e['status']} freshness={e['freshness']}: {e['command']}")
        for r in out["rationale"]:
            print(f"  * {r['path']} [{r['category']}]: {r['reason']}")


if __name__ == "__main__":
    main()
