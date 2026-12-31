"""Automated change-based regression test selector and offline runner per notes/development-tools.md."""

from argparse import ArgumentParser
import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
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
        "freshness_pairs": [
            (
                "local/whole-vu-operation/coordinator/oracle-xgkick-prefix/oracle.exe",
                ["local/whole-vu-operation/coordinator/oracle-xgkick-prefix/oracle.cpp"],
            ),
            (
                "local/whole-vu-operation/vu-agent/next-1188/oracle.exe",
                ["local/whole-vu-operation/vu-agent/next-1188/oracle.cpp"],
            ),
        ],
        "fixtures": [
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/4/vu0530-code.bin",
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/4/vu0530-4-in.bin",
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/4/vu0530-4-out.bin",
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/4/vu0530-4-path1.bin",
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/0288-long/vu0530-code.bin",
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/0288-long/capture-in.bin",
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/0288-long/capture-out.bin",
            "local/shared-pier-replacement/vu/shared-tail-detail/runs/0288-long/capture-path1.bin",
            "local/shared-pier-replacement/runs/pier-joined-1/fixture-pier-0530-short/vu0530-code.bin",
            "local/shared-pier-replacement/runs/pier-joined-1/fixture-pier-0530-short/capture-in.bin",
            "local/shared-pier-replacement/runs/pier-joined-1/fixture-pier-0530-short/capture-out.bin",
            "local/shared-pier-replacement/runs/pier-joined-1/fixture-pier-0530-short/capture-path1.bin",
        ],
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
        "freshness_pairs": [
            (
                "local/whole-vu-operation/ee-agent/ipu-bulk-scratch/stock/fifo.exe",
                ["local/whole-vu-operation/ee-agent/ipu-bulk-scratch/fifo-equivalence.cpp"],
            ),
            (
                "local/whole-vu-operation/ee-agent/ipu-bulk-scratch/bulk/fifo.exe",
                ["local/whole-vu-operation/ee-agent/ipu-bulk-scratch/fifo-equivalence.cpp"],
            ),
        ],
        "inputs": [
            "local/ee-replay-turnaround/compare.py",
            "local/whole-vu-operation/ee-agent/ipu-bulk-scratch/ferry-parity/check.py",
        ],
        "fixtures": [
            "local/native-start-20261214/native-loop-carry-gate-door/stderr.log",
            "local/native-start-20261214/native-door-route-first/stderr.log",
            "local/native-start-20261214/guarded-vu-two-window/stderr.log",
            "local/native-start-20261214/bedroom-dma-guard-movement/stderr.log",
            "local/native-start-20261214/ferry-cut-profile/stderr.log",
        ],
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
        "inputs": [
            "local/pad-pressure-20261215/build/CTestTestfile.cmake",
            "local/pad-pressure-20261215/build/Release/ps2_iop_compatibility_tests.exe",
            "local/pad-pressure-20261215/build/Release/ps2_iop_emulator_tests.exe",
            "local/pad-pressure-20261215/build/Release/ps2_iop_import_tests.exe",
            "local/pad-pressure-20261215/build/Release/ps2_iop_import_version_tests.exe",
            "local/pad-pressure-20261215/build/Release/ps2_iop_spu2_tests.exe",
            "local/pad-pressure-20261215/build/Release/ps2_iop.lib",
        ],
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
        "inputs": [
            "local/whole-vu-operation/gpu-agent/diary-short/check.py",
            "local/whole-vu-operation/ee-agent/ipu-bulk-scratch/ferry-parity/check.py",
        ],
        "fixtures": [
            "local/whole-vu-operation/coordinator/diary-pad-deterministic/pad-prefix-a.tape",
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
                    "tests/checkpoint/ps2_checkpoint.cpp",
                    "tests/checkpoint/ps2_checkpoint.h",
                    "local/testing-accel/checkpoint/checkpoint_selftest.cpp",
                    "local/testing-accel/checkpoint/ps2_checkpoint.cpp",
                    "local/testing-accel/checkpoint/ps2_checkpoint.h",
                    "local/testing-accel/checkpoint/ee_checkpoint_hook.h",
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
        "inputs": [
            "local/ee-replay-turnaround/graft/validate.py",
            "local/ee-replay-turnaround/translate-title.py",
        ],
        "fixtures": [
            "local/ee-replay-turnaround/graft/staged/manifest.json",
            "local/ee-replay-turnaround/graft/staged/register_functions.cpp",
            "local/ee-replay-turnaround/graft/staged/entry_00154d70_0x154d70.cpp",
            "local/ee-replay-turnaround/graft/staged/entry_0028eb34_0x28eb34.cpp",
            "local/ee-replay-turnaround/graft/staged/entry_00290538_0x290538.cpp",
            "local/ee-replay-turnaround/graft/staged/entry_0029057c_0x29057c.cpp",
            "local/ee-replay-turnaround/graft/staged/entry_00290600_0x290600.cpp",
            "local/native-start-20261214/edge-new-game/stderr.log",
            "local/native-start-20261214/edge-new-game-thunk/stderr.log",
            "local/native-start-20261214/retained-ferry-bedroom/stderr.log",
            "local/native-start-20261214/post-ferry-route/stderr.log",
            "local/native-start-20261214/post-ferry-pressure-route/stderr.log",
            "local/native-start-20261214/bedroom-dma-guard-movement/stderr.log",
        ],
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
        "inputs": [
            "local/ee-replay-turnaround/graft/dispatch-coverage.py",
            "local/ee-replay-turnaround/graft/validate.py",
            "local/ee-replay-turnaround/translate-title.py",
        ],
        "fixtures": [
            "local/ee-replay-turnaround/graft/staged/manifest.json",
            "local/ee-replay-turnaround/graft/staged/register_functions.cpp",
        ],
        "required_output": "negative control passed",
        "description": "Sparse retained native title dispatch witness verification and negative control",
    },
    "boot_audio_drops": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.1,
        "entry_path": "local/testing-accel/boot-audio-fix/test_boot_audio.exe",
        "argv": ["local/testing-accel/boot-audio-fix/test_boot_audio.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/boot-audio-fix/test_boot_audio.exe",
                [
                    "local/testing-accel/boot-audio-fix/test_boot_audio.cpp",
                    "local/testing-accel/boot-audio-fix/ps2_audio_stream.cpp",
                ],
            ),
        ],
        "required_output": "steady_drops=0 steady_underruns=0",
        "description": "SPU2 boot audio ring drop accounting and overflow parity (#0031)",
    },
    "gs_present_sync": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 1.3,
        "entry_path": "local/testing-accel/gs-present-fix/test_gs_present_sync.exe",
        "argv": ["local/testing-accel/gs-present-fix/test_gs_present_sync.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/gs-present-fix/test_gs_present_sync.exe",
                [
                    "local/testing-accel/gs-present-fix/test_gs_present_sync.cpp",
                    "local/testing-accel/gs-present-fix/gs_cpu_backend.cpp",
                ],
            ),
        ],
        "required_output": "torn=0",
        "description": "GS async present sync tear-free frame handoff and negative control (#0035)",
    },
    "gs_notify_stress": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 22.0,
        "entry_path": "local/testing-accel/combined-offline-diff/run_gs_stress.cmd",
        "argv": ["cmd", "/c", "local/testing-accel/combined-offline-diff/run_gs_stress.cmd"],
        "freshness_pairs": [
            (
                "local/testing-accel/combined-offline-diff/test_gs_notify_stress.exe",
                ["local/testing-accel/combined-offline-diff/test_gs_notify_stress.cpp"],
            ),
        ],
        "inputs": [
            "local/testing-accel/combined-offline-diff/run_gs_stress.cmd",
        ],
        "required_output": "--force-fault exited non-zero as expected",
        "description": "GS notify stress test via run_gs_stress.cmd (FAST_PATH1=1/0, FAST_GS_NOTIFY=1, --force-fault) (#0033/#0034/#0045)",
    },
    "ps2_pad_wasd": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.1,
        "entry_path": "local/testing-accel/pad-wasd-fix/test_ps2_pad.exe",
        "argv": ["local/testing-accel/pad-wasd-fix/test_ps2_pad.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/pad-wasd-fix/test_ps2_pad.exe",
                [
                    "local/testing-accel/pad-wasd-fix/test_ps2_pad.cpp",
                    "local/testing-accel/pad-wasd-fix/ps2_pad.cpp",
                ],
            ),
        ],
        "required_output": "PASS: all ps2_pad Release checks passed",
        "description": "PS2 pad WASD analog and D-Pad mapping Release checks (#0036)",
    },
    "ipu_sse2_diff": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.3,
        "entry_path": "local/testing-accel/ferry-60-opt/tests/test_ipu_diff.exe",
        "argv": ["local/testing-accel/ferry-60-opt/tests/test_ipu_diff.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/ferry-60-opt/tests/test_ipu_diff.exe",
                [
                    "local/testing-accel/ferry-60-opt/tests/test_ipu_diff.cpp",
                    "local/testing-accel/ferry-60-opt/tests/ipu_opt_wrap.cpp",
                    "local/testing-accel/ferry-60-opt/tests/ipu_orig_wrap.cpp",
                ],
            ),
        ],
        "required_output": "ALL IPU DIFF TESTS PASSED",
        "description": "IPU SSE2 IDEC/BDEC bit-exact differential test against original decoder",
    },
    "ferry_opt_parity": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.3,
        "entry_path": "local/testing-accel/ferry-zero-underrun/tests/test_ferry_opt.exe",
        "argv": ["local/testing-accel/ferry-zero-underrun/tests/test_ferry_opt.exe"],
        "freshness_pairs": [
            (
                "local/testing-accel/ferry-zero-underrun/tests/test_ferry_opt.exe",
                ["local/testing-accel/ferry-zero-underrun/tests/test_ferry_opt.cpp"],
            ),
        ],
        "required_output": "[PASS] All bit-exact parity + negative controls passed",
        "description": "Ferry zero-underrun EeScheduler/ps2_memory DMA bit-exact parity and negative controls",
    },
    "capture_stall_selftest": {
        "kind": "runnable_offline",
        "tier": "offline",
        "est_s": 0.6,
        "entry_path": "local/testing-accel/stall-diag/capture_stall.py",
        "argv": ["{python}", "-B", "local/testing-accel/stall-diag/capture_stall.py", "--self-test"],
        "freshness_pairs": [],
        "required_output": "PASS: late-flush reconciled",
        "description": "Stall capture post-exit log reconciliation and watchdog vs genuine stall self-test (#0032)",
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

ALL_OFFLINE = [k for k, v in SUITES.items() if v["kind"] == "runnable_offline"]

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
            r"(^|/)ps2_memory\.(h|hpp|cpp)$",
            r"(^|/)ps2_syscalls\.h$",
            r"(^|/)ps2_log\.(h|hpp|cpp)$",
            r"(^|/)ee_scheduler\.(h|hpp|cpp)$",
            r"(^|/)EeScheduler\.(h|hpp|cpp)$",
            r"(^|/)ps2_clock\.(h|hpp|cpp)$",
            r"(^|/)ps2_dma\.(h|hpp|cpp)$",
            r"^patches/ps2recomp-ee-(alarm-preemption|callback-stacks|event-batch|main-thread-boot-priority|short-deadline-wait|fast-deadline-poll|fast-dispatch|fast-event-poll|fast-timer-step|fast-checkpoint|fast-checkpoint-ipu|monotonic-pacing)\.patch$",
            r"^patches/ps2recomp-dma-pool-gs-notify\.patch$",
            r"^patches/ps2recomp-ps2-log-fast\.patch$",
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
            r"^patches/ps2recomp-ferry-zero-underrun\.patch$",
            r"^local/whole-vu-operation/ee-agent/",
            r"^local/ee-replay-turnaround/compare\.py$",
            r"^local/testing-accel/ferry-(60-opt|zero-underrun)/",
        ],
        "tests": ["ee_ipu_offline", "ipu_sse2_diff", "ferry_opt_parity", "checkpoint_selftest", "short_diary_native"],
        "rationale": "EE/IPU FIFO, SSE2 decoder, or Ferry timing change: run offline FIFO equivalence, IPU SSE2 diff, Ferry opt parity, and checkpoint selftest before native replay.",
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
            r"^local/testing-accel/gs-(cpu-opt|frontend-opt|present-fix)/",
            r"^local/testing-accel/combined-offline-diff/",
        ],
        "tests": [
            "gs_ordered_replay",
            "gs_present_sync",
            "gs_notify_stress",
            "gs_multi_tri_bench",
            "gs_cpu_opt_bench",
            "checkpoint_selftest",
        ],
        "rationale": "GS/GIF/Vulkan change: run ordered CPU GS replay, async present sync, GS notify stress, multi-tri/raster parity checks, and checkpoint selftest.",
        "expand_all": False,
    },
    {
        "name": "audio_stream",
        "patterns": [
            r"(^|/)ps2_audio_stream\.(h|hpp|cpp)$",
            r"^patches/ps2recomp-boot-audio-drops\.patch$",
            r"^patches/ps2recomp-low-latency-audio\.patch$",
            r"^local/testing-accel/boot-audio-fix/",
            r"^local/testing-accel/audio-low-latency/",
        ],
        "tests": ["boot_audio_drops", "iop_ctest"],
        "rationale": "SPU2 audio stream or boot drop accounting change: run boot audio ring tests and Release IOP CTest suites.",
        "expand_all": False,
    },
    {
        "name": "pad_input",
        "patterns": [
            r"(^|/)ps2_pad\.(h|hpp|cpp)$",
            r"^patches/ps2recomp-pad-wasd-analog\.patch$",
            r"^patches/ps2recomp-runtime-esc-no-exit\.patch$",
            r"^local/testing-accel/pad-wasd-fix/",
        ],
        "tests": ["ps2_pad_wasd", "iop_ctest"],
        "rationale": "PS2 pad/WASD input mapping change: run ps2_pad Release checks and Release IOP CTest suites.",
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
        "tests": ["iop_ctest", "ps2_pad_wasd", "gs_ordered_replay", "short_diary_native"],
        "rationale": "IOP/PADMAN/SIO2/CDVD/SIF or diary input/capture change: run all five Release IOP CTest suites, ps2_pad checks, diary-short comparator checks, and short native diary replay.",
        "expand_all": False,
    },
    {
        "name": "stall_diag",
        "patterns": [
            r"^local/testing-accel/stall-diag/",
        ],
        "tests": ["capture_stall_selftest"],
        "rationale": "Stall diagnostic harness change: run capture_stall.py --self-test.",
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
    is_cmd = bool(argv_template) and argv_template[0].lower() in ("cmd", "cmd.exe")
    for idx, token in enumerate(argv_template):
        if token == "{python}":
            out.append(sys.executable)
        elif idx == 0 and is_cmd:
            out.append(os.environ.get("COMSPEC", "cmd.exe"))
        elif idx == 0 and not Path(token).is_absolute():
            out.append(str(root / token))
        elif is_cmd and idx == 2 and not Path(token).is_absolute():
            out.append(str(root / token))
        else:
            out.append(token)
    return out


CACHE_VERSION = 2
_LOCAL_INCLUDE_RE = re.compile(r'^\s*#\s*include\s*"([^"]+)"', re.MULTILINE)


def _sha256_file(path: Path, hash_cache: dict[Path, str] | None = None) -> str:
    if hash_cache is not None and path in hash_cache:
        return hash_cache[path]
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    digest = h.hexdigest()
    if hash_cache is not None:
        hash_cache[path] = digest
    return digest


def _rel_if_under_root(candidate: Path, root_resolved: Path) -> str | None:
    try:
        resolved = candidate.resolve()
        if not resolved.is_file():
            return None
        return normalize_path(str(resolved.relative_to(root_resolved)))
    except (OSError, ValueError):
        return None


def _resolve_module_candidates(base_dir: Path, parts: list[str], root_resolved: Path) -> list[str]:
    found: list[str] = []
    if not parts:
        return found
    # Track package __init__.py files along the dotted path as well as the module itself.
    cur = base_dir
    for idx, part in enumerate(parts):
        cur = cur / part
        if idx < len(parts) - 1:
            rel = _rel_if_under_root(cur / "__init__.py", root_resolved)
            if rel:
                found.append(rel)
        else:
            for cand in (cur.with_suffix(".py"), cur / "__init__.py"):
                rel = _rel_if_under_root(cand, root_resolved)
                if rel:
                    found.append(rel)
    return found


def _discover_local_py_imports(seed_rels: set[str], root: Path) -> set[str]:
    """Recursively parse Python AST imports to find all repo-local .py dependencies."""
    root_resolved = root.resolve()
    discovered: set[str] = set()
    queue = [rel for rel in sorted(seed_rels) if rel.endswith(".py")]
    visited: set[str] = set()

    while queue:
        rel = queue.pop()
        if rel in visited:
            continue
        visited.add(rel)
        py_path = root / rel
        if not py_path.is_file():
            continue
        try:
            tree = ast.parse(py_path.read_text(encoding="utf-8", errors="replace"), filename=str(py_path))
        except (OSError, SyntaxError):
            continue

        new_rels: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    parts = alias.name.split(".")
                    for base in (py_path.parent, root_resolved):
                        new_rels.extend(_resolve_module_candidates(base, parts, root_resolved))
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    base = py_path.parent
                    for _ in range(node.level - 1):
                        base = base.parent
                    bases = (base,)
                else:
                    bases = (py_path.parent, root_resolved)
                mod_parts = node.module.split(".") if node.module else []
                for base in bases:
                    if mod_parts:
                        new_rels.extend(_resolve_module_candidates(base, mod_parts, root_resolved))
                    for alias in node.names:
                        if alias.name != "*":
                            new_rels.extend(
                                _resolve_module_candidates(base, [*mod_parts, alias.name], root_resolved)
                            )

        for dep in new_rels:
            if dep not in discovered and dep not in seed_rels:
                discovered.add(dep)
            if dep not in visited:
                queue.append(dep)
    return discovered


def _discover_local_cpp_includes(seed_rels: set[str], root: Path) -> set[str]:
    """Recursively follow quoted #include \"...\" headers that live inside the repo."""
    root_resolved = root.resolve()
    discovered: set[str] = set()
    cpp_exts = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx")
    queue = [rel for rel in sorted(seed_rels) if rel.lower().endswith(cpp_exts)]
    visited: set[str] = set()

    while queue:
        rel = queue.pop()
        if rel in visited:
            continue
        visited.add(rel)
        src_path = root / rel
        if not src_path.is_file():
            continue
        try:
            text = src_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for inc in _LOCAL_INCLUDE_RE.findall(text):
            for base in (src_path.parent, root_resolved):
                dep = _rel_if_under_root(base / inc, root_resolved)
                if dep:
                    if dep not in discovered and dep not in seed_rels:
                        discovered.add(dep)
                    if dep not in visited:
                        queue.append(dep)
                    break
    return discovered


def _tracked_files_for_suite(spec: dict, root: Path = PORT_ROOT) -> list[str]:
    tracked: set[str] = set()
    entry_rel = spec.get("entry_path")
    if entry_rel:
        tracked.add(normalize_path(entry_rel))
    for exe_rel, src_rels in spec.get("freshness_pairs") or []:
        tracked.add(normalize_path(exe_rel))
        for src_rel in src_rels:
            tracked.add(normalize_path(src_rel))
    for key in ("inputs", "fixtures", "cache_inputs"):
        for extra in spec.get(key) or []:
            tracked.add(normalize_path(extra))
    tracked.update(_discover_local_py_imports(tracked, root))
    tracked.update(_discover_local_cpp_includes(tracked, root))
    return sorted(tracked)


def compute_suite_fingerprint(
    spec: dict,
    root: Path = PORT_ROOT,
    env: dict[str, str] | None = None,
    hash_cache: dict[Path, str] | None = None,
) -> str:
    """Content-addressed SHA-256 over command, PS2X_* env, required_output, and full nested file closure."""
    eff_env = os.environ if env is None else env
    ps2x_env = {k: eff_env[k] for k in sorted(eff_env) if k.startswith("PS2X_")}
    h = hashlib.sha256()
    meta = json.dumps(
        {
            "cache_version": CACHE_VERSION,
            "argv": spec.get("argv") or [],
            "required_output": spec.get("required_output") or "",
            "ps2x_env": ps2x_env,
            "python_version": list(sys.version_info[:3]),
        },
        sort_keys=True,
    ).encode("utf-8")
    h.update(meta)
    h.update(b"\0")
    for rel in _tracked_files_for_suite(spec, root=root):
        p = root / rel
        h.update(rel.encode("utf-8"))
        h.update(b"=")
        if p.is_file():
            h.update(_sha256_file(p, hash_cache=hash_cache).encode("ascii"))
        else:
            h.update(b"MISSING")
        h.update(b"\0")
    return h.hexdigest()


def load_cache(cache_path: Path) -> dict:
    if not cache_path.is_file():
        return {"version": CACHE_VERSION, "entries": {}}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if (
            isinstance(data, dict)
            and data.get("version") == CACHE_VERSION
            and isinstance(data.get("entries"), dict)
        ):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"version": CACHE_VERSION, "entries": {}}


def save_cache(cache_path: Path, cache: dict) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(cache_path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(cache, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp_path, cache_path)


def _execute_one_suite(name: str, spec: dict, root: Path) -> dict:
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
    return {
        "name": name,
        "passed": ok,
        "exit_code": proc.returncode,
        "elapsed_s": round(dt, 4),
        "required_output_matched": sub_ok,
        "cached": False,
        "output_tail": tail,
    }


def run_selected_suites(
    selected_entries: list[dict],
    registry: dict[str, dict] | None = None,
    root: Path = PORT_ROOT,
    parallel: bool = False,
    max_workers: int | None = None,
    cache_path: Path | None = None,
) -> dict:
    reg = registry if registry is not None else SUITES
    t_total_start = time.perf_counter()
    t_setup_start = time.perf_counter()

    offline_entries = [e for e in selected_entries if e["kind"] == "runnable_offline"]
    deferred_entries = [e for e in selected_entries if e["kind"] != "runnable_offline"]
    expected_ids = [e["name"] for e in offline_entries]

    unavailable = [e for e in offline_entries if e["status"] != "available"]
    stale = [e for e in offline_entries if e["freshness"] == "stale_binary"]

    cache = load_cache(cache_path) if cache_path is not None else None
    fingerprints: dict[str, str] = {}
    cached_results: dict[str, dict] = {}
    to_run: list[dict] = []
    file_hash_cache: dict[Path, str] = {}

    if not unavailable and not stale:
        for entry in offline_entries:
            name = entry["name"]
            spec = reg[name]
            if cache is not None and spec.get("deterministic", True):
                fp = compute_suite_fingerprint(spec, root=root, hash_cache=file_hash_cache)
                fingerprints[name] = fp
                prev = cache["entries"].get(name)
                if (
                    isinstance(prev, dict)
                    and prev.get("fingerprint") == fp
                    and prev.get("exit_code") == 0
                    and prev.get("passed") is True
                    and prev.get("required_output_matched") is True
                ):
                    cached_results[name] = {
                        "name": name,
                        "passed": True,
                        "exit_code": 0,
                        "elapsed_s": 0.0,
                        "cached_elapsed_s": prev.get("elapsed_s", 0.0),
                        "required_output_matched": True,
                        "cached": True,
                        "output_tail": prev.get("output_tail", []),
                    }
                    continue
            to_run.append(entry)

    setup_s = time.perf_counter() - t_setup_start

    if unavailable:
        return {
            "passed": False,
            "reason": "missing_command",
            "parallel": parallel,
            "cache_hits": 0,
            "cache_misses": 0,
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
            "parallel": parallel,
            "cache_hits": 0,
            "cache_misses": 0,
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
    executed_map: dict[str, dict] = {}
    if parallel and len(to_run) > 1:
        workers = max_workers or min(len(to_run), max(2, min(8, os.cpu_count() or 4)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = {
                pool.submit(_execute_one_suite, e["name"], reg[e["name"]], root): e["name"]
                for e in to_run
            }
            for fut in as_completed(futs):
                res = fut.result()
                executed_map[res["name"]] = res
    else:
        for entry in to_run:
            res = _execute_one_suite(entry["name"], reg[entry["name"]], root)
            executed_map[res["name"]] = res

    results: list[dict] = []
    for entry in offline_entries:
        name = entry["name"]
        if name in cached_results:
            results.append(cached_results[name])
        else:
            res = executed_map[name]
            results.append(res)
            if cache is not None:
                if res["passed"] and res["exit_code"] == 0 and reg[name].get("deterministic", True):
                    cache["entries"][name] = {
                        "fingerprint": fingerprints[name],
                        "exit_code": 0,
                        "required_output_matched": res["required_output_matched"],
                        "passed": True,
                        "elapsed_s": res["elapsed_s"],
                        "output_tail": res["output_tail"],
                        "cached_at": round(time.time(), 3),
                    }
                else:
                    cache["entries"].pop(name, None)

    if cache is not None and cache_path is not None and to_run:
        save_cache(cache_path, cache)

    execution_s = time.perf_counter() - t_exec_start
    total_s = time.perf_counter() - t_total_start

    verdict = validate_execution(expected_ids, results)
    return {
        "passed": verdict["passed"],
        "reason": verdict["reason"],
        "parallel": parallel,
        "cache_hits": len(cached_results),
        "cache_misses": len(to_run),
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
            "must_include": [
                "gs_ordered_replay",
                "gs_present_sync",
                "gs_notify_stress",
                "gs_multi_tri_bench",
                "gs_cpu_opt_bench",
                "checkpoint_selftest",
            ],
            "must_exclude": ["vu1_offline", "ee_ipu_offline", "iop_ctest", "short_diary_native"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "ipu_only",
            "paths": ["local/whole-vu-operation/ee-agent/ipu-bulk-scratch/ferry-parity/check.py"],
            "must_include": ["ee_ipu_offline", "ipu_sse2_diff", "ferry_opt_parity", "checkpoint_selftest", "short_diary_native"],
            "must_exclude": ["vu1_offline", "iop_ctest", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "gs_only",
            "paths": ["patches/ps2recomp-gs-ct32-upload.patch", "local/gpu-coherence/gs_texture_coherence.cpp"],
            "must_include": [
                "gs_ordered_replay",
                "gs_present_sync",
                "gs_notify_stress",
                "gs_multi_tri_bench",
                "gs_cpu_opt_bench",
                "checkpoint_selftest",
            ],
            "must_exclude": ["vu1_offline", "ee_ipu_offline", "iop_ctest", "short_diary_native"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "gs_present_sync_cpp",
            "paths": ["ps2xRuntime/src/runtime/gs/gs_cpu_backend.cpp", "patches/ps2recomp-gs-async-present-sync.patch"],
            "must_include": ["gs_ordered_replay", "gs_present_sync", "gs_notify_stress"],
            "must_exclude": ["vu1_offline", "iop_ctest", "boot_audio_drops"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "boot_audio_stream",
            "paths": ["ps2xRuntime/src/runtime/ps2_audio_stream.cpp", "patches/ps2recomp-boot-audio-drops.patch"],
            "must_include": ["boot_audio_drops", "iop_ctest"],
            "must_exclude": ["vu1_offline", "gs_ordered_replay", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "pad_wasd_analog",
            "paths": ["ps2xRuntime/src/runtime/ps2_pad.cpp", "patches/ps2recomp-pad-wasd-analog.patch"],
            "must_include": ["ps2_pad_wasd", "iop_ctest"],
            "must_exclude": ["vu1_offline", "gs_ordered_replay", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "ferry_zero_underrun_patch",
            "paths": ["patches/ps2recomp-ferry-zero-underrun.patch", "ps2xRuntime/src/runtime/ps2_ipu.cpp"],
            "must_include": ["ee_ipu_offline", "ipu_sse2_diff", "ferry_opt_parity", "checkpoint_selftest"],
            "must_exclude": ["vu1_offline", "iop_ctest", "full_integration"],
            "expect_uncovered": [],
            "expect_expanded": False,
        },
        {
            "name": "stall_diag_script",
            "paths": ["local/testing-accel/stall-diag/capture_stall.py"],
            "must_include": ["capture_stall_selftest"],
            "must_exclude": ["vu1_offline", "gs_ordered_replay", "full_integration"],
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
            "must_include": ["iop_ctest", "ps2_pad_wasd", "gs_ordered_replay", "short_diary_native"],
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
        {
            "name": "all_repo_patches_covered",
            "paths": sorted(
                normalize_path(str(p.relative_to(PORT_ROOT)))
                for p in (PORT_ROOT / "patches").glob("*.patch")
            ),
            "must_include": ALL_OFFLINE,
            "must_exclude": [],
            "expect_uncovered": [],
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

        # (f) Content-hash cache hit and 1-byte mutation invalidation (even with mtime restored)
        cache_file = tmp_root / "manifest_cache.json"
        run_log = tmp_root / "runs.log"
        input_data = tmp_root / "input.bin"
        input_data.write_bytes(b"ABCD1234")
        probe_script = tmp_root / "cache_probe.py"
        probe_script.write_text(
            "from pathlib import Path\n"
            "with Path('runs.log').open('a', encoding='utf-8') as f:\n"
            "    f.write('run\\n')\n"
            "print('CACHE_PROBE_OK')\n",
            encoding="utf-8",
        )
        cache_reg = {
            "cache_probe": {
                "kind": "runnable_offline",
                "tier": "offline",
                "est_s": 0.1,
                "entry_path": "cache_probe.py",
                "argv": ["{python}", "-B", "cache_probe.py"],
                "freshness_pairs": [],
                "cache_inputs": ["input.bin"],
                "required_output": "CACHE_PROBE_OK",
            }
        }
        entry_list = [inspect_suite("cache_probe", cache_reg["cache_probe"], root=tmp_root)]
        r_cold = run_selected_suites(entry_list, registry=cache_reg, root=tmp_root, cache_path=cache_file)
        runs_after_cold = len(run_log.read_text(encoding="utf-8").splitlines())
        r_warm = run_selected_suites(entry_list, registry=cache_reg, root=tmp_root, cache_path=cache_file)
        runs_after_warm = len(run_log.read_text(encoding="utf-8").splitlines())
        # Mutate 1 byte of tracked input and restore original mtime to prove content-hash check
        orig_st = input_data.stat()
        input_data.write_bytes(b"ABCD1235")
        os.utime(input_data, (orig_st.st_atime, orig_st.st_mtime))
        r_mut = run_selected_suites(entry_list, registry=cache_reg, root=tmp_root, cache_path=cache_file)
        runs_after_mut = len(run_log.read_text(encoding="utf-8").splitlines())
        negatives["cache_invalidation_1byte"] = {
            "passed": (
                r_cold["passed"]
                and r_cold["cache_hits"] == 0
                and r_cold["cache_misses"] == 1
                and runs_after_cold == 1
                and r_warm["passed"]
                and r_warm["cache_hits"] == 1
                and r_warm["cache_misses"] == 0
                and runs_after_warm == 1
                and r_mut["passed"]
                and r_mut["cache_hits"] == 0
                and r_mut["cache_misses"] == 1
                and runs_after_mut == 2
            ),
            "runs_cold": runs_after_cold,
            "runs_warm": runs_after_warm,
            "runs_after_1byte_mut": runs_after_mut,
        }

        # (g) Nested Python import invalidation (1-byte mtime-preserved mutation invalidates ONLY dependent suite)
        nested_dir = tmp_root / "nested_pkg"
        nested_dir.mkdir(parents=True, exist_ok=True)
        (nested_dir / "__init__.py").write_text("", encoding="utf-8")
        helper_leaf = nested_dir / "helper_leaf.py"
        helper_leaf.write_text("VALUE = 'A'\n", encoding="utf-8")
        helper_mid = tmp_root / "helper_mid.py"
        helper_mid.write_text("from nested_pkg.helper_leaf import VALUE\n", encoding="utf-8")
        dep_log = tmp_root / "dep_runs.log"
        indep_log = tmp_root / "indep_runs.log"
        dep_script = tmp_root / "dep_suite.py"
        dep_script.write_text(
            "from pathlib import Path\n"
            "import helper_mid\n"
            "with Path('dep_runs.log').open('a', encoding='utf-8') as f:\n"
            "    f.write(helper_mid.VALUE + '\\n')\n"
            "print('DEP_OK')\n",
            encoding="utf-8",
        )
        indep_script = tmp_root / "indep_suite.py"
        indep_script.write_text(
            "from pathlib import Path\n"
            "with Path('indep_runs.log').open('a', encoding='utf-8') as f:\n"
            "    f.write('ok\\n')\n"
            "print('INDEP_OK')\n",
            encoding="utf-8",
        )
        nested_reg = {
            "dep_suite": {
                "kind": "runnable_offline",
                "tier": "offline",
                "est_s": 0.1,
                "entry_path": "dep_suite.py",
                "argv": ["{python}", "-B", "dep_suite.py"],
                "freshness_pairs": [],
                "required_output": "DEP_OK",
            },
            "indep_suite": {
                "kind": "runnable_offline",
                "tier": "offline",
                "est_s": 0.1,
                "entry_path": "indep_suite.py",
                "argv": ["{python}", "-B", "indep_suite.py"],
                "freshness_pairs": [],
                "required_output": "INDEP_OK",
            },
        }
        nested_cache = tmp_root / "nested_cache.json"
        nested_entries = [
            inspect_suite("dep_suite", nested_reg["dep_suite"], root=tmp_root),
            inspect_suite("indep_suite", nested_reg["indep_suite"], root=tmp_root),
        ]
        n_cold = run_selected_suites(nested_entries, registry=nested_reg, root=tmp_root, cache_path=nested_cache)
        n_warm = run_selected_suites(nested_entries, registry=nested_reg, root=tmp_root, cache_path=nested_cache)
        leaf_st = helper_leaf.stat()
        helper_leaf.write_text("VALUE = 'B'\n", encoding="utf-8")
        os.utime(helper_leaf, (leaf_st.st_atime, leaf_st.st_mtime))
        n_mut = run_selected_suites(nested_entries, registry=nested_reg, root=tmp_root, cache_path=nested_cache)
        dep_runs = len(dep_log.read_text(encoding="utf-8").splitlines())
        indep_runs = len(indep_log.read_text(encoding="utf-8").splitlines())
        mut_by_name = {r["name"]: r for r in n_mut["results"]}
        negatives["cache_invalidation_nested_py"] = {
            "passed": (
                n_cold["passed"]
                and n_cold["cache_hits"] == 0
                and n_cold["cache_misses"] == 2
                and n_warm["passed"]
                and n_warm["cache_hits"] == 2
                and n_warm["cache_misses"] == 0
                and n_mut["passed"]
                and n_mut["cache_hits"] == 1
                and n_mut["cache_misses"] == 1
                and mut_by_name["dep_suite"]["cached"] is False
                and mut_by_name["indep_suite"]["cached"] is True
                and dep_runs == 2
                and indep_runs == 1
            ),
            "dep_runs": dep_runs,
            "indep_runs": indep_runs,
            "mut_hits": n_mut["cache_hits"],
            "mut_misses": n_mut["cache_misses"],
        }

        # (h) Fixture 1-byte mtime-preserved mutation invalidates cached suite
        fix_dir = tmp_root / "fixtures"
        fix_dir.mkdir(parents=True, exist_ok=True)
        fix_bin = fix_dir / "sample_fixture.bin"
        fix_bin.write_bytes(b"\x01\x02\x03\x04")
        fix_log = tmp_root / "fix_runs.log"
        fix_script = tmp_root / "fix_suite.py"
        fix_script.write_text(
            "from pathlib import Path\n"
            "with Path('fix_runs.log').open('a', encoding='utf-8') as f:\n"
            "    f.write('run\\n')\n"
            "print('FIX_OK')\n",
            encoding="utf-8",
        )
        fix_reg = {
            "fix_suite": {
                "kind": "runnable_offline",
                "tier": "offline",
                "est_s": 0.1,
                "entry_path": "fix_suite.py",
                "argv": ["{python}", "-B", "fix_suite.py"],
                "freshness_pairs": [],
                "fixtures": ["fixtures/sample_fixture.bin"],
                "required_output": "FIX_OK",
            }
        }
        fix_cache = tmp_root / "fix_cache.json"
        fix_entries = [inspect_suite("fix_suite", fix_reg["fix_suite"], root=tmp_root)]
        f_cold = run_selected_suites(fix_entries, registry=fix_reg, root=tmp_root, cache_path=fix_cache)
        f_warm = run_selected_suites(fix_entries, registry=fix_reg, root=tmp_root, cache_path=fix_cache)
        fix_st = fix_bin.stat()
        fix_bin.write_bytes(b"\x01\x02\x03\x05")
        os.utime(fix_bin, (fix_st.st_atime, fix_st.st_mtime))
        f_mut = run_selected_suites(fix_entries, registry=fix_reg, root=tmp_root, cache_path=fix_cache)
        fix_runs = len(fix_log.read_text(encoding="utf-8").splitlines())
        # Also confirm PS2X_* env mutation changes fingerprint
        fp_env_a = compute_suite_fingerprint(fix_reg["fix_suite"], root=tmp_root, env={"PS2X_TEST_FLAG": "0"})
        fp_env_b = compute_suite_fingerprint(fix_reg["fix_suite"], root=tmp_root, env={"PS2X_TEST_FLAG": "1"})
        negatives["cache_invalidation_fixture"] = {
            "passed": (
                f_cold["passed"]
                and f_cold["cache_hits"] == 0
                and f_warm["passed"]
                and f_warm["cache_hits"] == 1
                and f_mut["passed"]
                and f_mut["cache_hits"] == 0
                and f_mut["cache_misses"] == 1
                and fix_runs == 2
                and fp_env_a != fp_env_b
            ),
            "fix_runs": fix_runs,
            "env_fp_changed": fp_env_a != fp_env_b,
        }

        # (i) Failed run (exit != 0) is NEVER stored in cache
        fail_cache = tmp_root / "fail_cache.json"
        fail_entries = [inspect_suite("failing_probe", fail_reg["failing_probe"], root=tmp_root)]
        rf1 = run_selected_suites(fail_entries, registry=fail_reg, root=tmp_root, cache_path=fail_cache)
        cache_after_fail = load_cache(fail_cache)
        rf2 = run_selected_suites(fail_entries, registry=fail_reg, root=tmp_root, cache_path=fail_cache)
        negatives["cache_rejects_failed_run"] = {
            "passed": (
                not rf1["passed"]
                and rf1["cache_hits"] == 0
                and rf1["cache_misses"] == 1
                and "failing_probe" not in cache_after_fail["entries"]
                and not rf2["passed"]
                and rf2["cache_hits"] == 0
                and rf2["cache_misses"] == 1
            ),
            "stored_in_cache": "failing_probe" in cache_after_fail["entries"],
            "second_run_hits": rf2["cache_hits"],
            "second_run_misses": rf2["cache_misses"],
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
    parser.add_argument("--parallel", action="store_true",
                        help="Run independent runnable_offline suites concurrently with ThreadPoolExecutor")
    parser.add_argument("--jobs", type=int, default=None,
                        help="Max worker threads when --parallel is enabled")
    parser.add_argument("--cache", type=str, default=None,
                        help="Path to SHA-256 content-addressed manifest cache JSON")
    parser.add_argument("--brief", action="store_true",
                        help="Emit token-efficient 1-line-per-suite summary")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    if args.self_test:
        res = run_self_test()
        if args.json:
            print(json.dumps(res, indent=2))
        elif args.brief:
            st = "PASS" if res["passed"] else "FAIL"
            print(
                f"SELFTEST {st} map={res['scenarios_passed']}/{res['scenarios_total']} "
                f"reg={res['live_registry_verified']} neg={res['negatives_passed']}/{res['negatives_total']}"
            )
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
        elif args.brief:
            st = "PASS" if ver["passed"] else "FAIL"
            print(f"VERIFY {st} {ver['runnable_offline_count']}/{ver['checked_count']} offline")
            for u in ver["unavailable_offline"]:
                print(f"MISSING {u['name']} {','.join(u['missing_paths'])}")
            for s in ver["stale_offline"]:
                print(f"STALE {s['name']}")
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
        cache_path = Path(args.cache) if args.cache else None
        run_res = run_selected_suites(
            out["selected_tests"],
            parallel=args.parallel,
            max_workers=args.jobs,
            cache_path=cache_path,
        )
        out["execution"] = run_res
        if args.json:
            print(json.dumps(out, indent=2))
        elif args.brief:
            st = "PASS" if run_res["passed"] else "FAIL"
            passed_n = sum(1 for r in run_res["results"] if r["passed"])
            total_n = len(run_res["expected_test_ids"])
            print(
                f"RUN {st} {passed_n}/{total_n} cached={run_res['cache_hits']} "
                f"wall={run_res['total_s']}s"
            )
            for r in run_res["results"]:
                rst = "PASS" if r["passed"] else "FAIL"
                tag = " cached" if r.get("cached") else f" {r['elapsed_s']}s"
                rc = "" if r["passed"] else f" rc={r['exit_code']}"
                print(f"{rst} {r['name']}{tag}{rc}")
            if run_res["deferred"]:
                print("DEFERRED " + ",".join(d["name"] for d in run_res["deferred"]))
        else:
            print(
                f"Run: {'PASS' if run_res['passed'] else 'FAIL'} reason={run_res['reason']} "
                f"parallel={run_res['parallel']} cached={run_res['cache_hits']}/{len(run_res['expected_test_ids'])} "
                f"setup={run_res['setup_s']}s exec={run_res['execution_s']}s total={run_res['total_s']}s"
            )
            for r in run_res["results"]:
                st = "PASS" if r["passed"] else "FAIL"
                tag = "cached" if r.get("cached") else f"{r['elapsed_s']}s"
                print(f"  [{st}] {r['name']} ({tag}, exit={r['exit_code']})")
                for line in r.get("output_tail") or []:
                    print(f"      {line}")
            if run_res["deferred"]:
                print("  Deferred (non-offline):", ", ".join(f"{d['name']}[{d['kind']}]" for d in run_res["deferred"]))
        sys.exit(0 if run_res["passed"] else 1)

    if args.json:
        print(json.dumps(out, indent=2))
    elif args.brief:
        off_n = sum(1 for e in out["selected_tests"] if e["kind"] == "runnable_offline")
        print(f"SELECT {len(out['selected_names'])} ({off_n} offline, ~{out['estimated_offline_s']}s): " + (",".join(out["selected_names"]) or "none"))
        if out["uncovered_paths"]:
            print("UNCOVERED " + ",".join(out["uncovered_paths"]))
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
