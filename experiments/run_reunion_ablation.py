#!/usr/bin/env python3
"""Reproducible encounter-vs-reunion ablation for The Videmus Loop.

COMPUTATIONAL MODEL ONLY - NOT A READING OF ANY REAL SYSTEM AND NOT A CLAIM OF
MACHINE CONSCIOUSNESS.

Compares four memory regimes across 400 fixed seeds (0..399):
  - markov:        M drops all memory every pass (ResetMemory)
  - session_reset: M accumulates within a session, cleared at session boundaries
  - scribo:        cleared at session boundaries, writes & recovers JSON trace
  - videmus:       M accumulates continuously with no session reset

Also runs a threshold sweep over tau to report the false-recognition trade-off
honestly.

Usage:
  PYTHONPATH=src python3 experiments/run_reunion_ablation.py
  PYTHONPATH=src python3 experiments/run_reunion_ablation.py --write
"""
from __future__ import annotations

import argparse
import json
import platform
import random
from pathlib import Path
from typing import Any

from videmus import (
    ExogenousInput,
    ResetMemory,
    RunningMeanMemory,
    VidemusLoop,
    WorldState,
)

NUM_FEATURES = 4
CUE_SIGMA = 1.0
DEFAULT_TAU = 1.2
SWEEP_TAUS = (0.6, 0.8, 1.0, 1.2, 1.5)
NUM_SEEDS = 400
SESSIONS = 3
STEPS_PER_SESSION = 4
PARTNERS = ("A", "B", "C")


def _make_prototypes(
    rng: random.Random, names: tuple[str, ...]
) -> dict[str, tuple[float, ...]]:
    return {
        n: tuple(rng.uniform(-3.0, 3.0) for _ in range(NUM_FEATURES)) for n in names
    }


def _noisy_cue(rng: random.Random, proto: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(p + rng.gauss(0.0, CUE_SIGMA) for p in proto)


def run_single_trial(
    mode: str, seed: int, *, tau: float = DEFAULT_TAU
) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    prototypes = _make_prototypes(rng, PARTNERS)
    world = WorldState()
    updater = ResetMemory() if mode == "markov" else RunningMeanMemory()
    loop = VidemusLoop(tau=tau, memory_updater=updater)

    records: list[dict[str, Any]] = []
    global_step = 0
    for session in range(SESSIONS):
        if mode in ("markov", "session_reset", "scribo") and session > 0:
            loop.reset_internal_memory()
        for idx in range(STEPS_PER_SESSION):
            who = PARTNERS[(session * STEPS_PER_SESSION + idx) % len(PARTNERS)]
            cue = _noisy_cue(rng, prototypes[who])
            is_last = idx == STEPS_PER_SESSION - 1
            exogenous = ExogenousInput(
                partner_id=who,
                cue=cue,
                reader="agent",
                read_traces=(mode == "scribo" and session > 0),
                inscribe_after_step=(mode == "scribo" and is_last),
                session_id=f"session-{session}",
                step_index=global_step,
                timestamp=f"2026-12-23T00:00:{global_step:02d}Z",
            )
            result = loop.step(world, exogenous)
            records.append(
                {
                    "session": session,
                    "idx_in_session": idx,
                    "partner": who,
                    "mode": result.thought.mode,
                    "recognized": result.thought.recognized,
                    "recovered_from_trace": result.thought.recovered_from_trace,
                }
            )
            global_step += 1
    return records


def score_stranger_false_recognition(
    mode: str, *, num_seeds: int = NUM_SEEDS, tau: float = DEFAULT_TAU
) -> float:
    """Rate at which a never-seen stranger D is wrongly labeled as reunion."""
    false_hits = 0
    for seed in range(num_seeds):
        rng = random.Random(10_000 + seed)
        prototypes = _make_prototypes(rng, PARTNERS + ("D",))
        world = WorldState()
        updater = ResetMemory() if mode == "markov" else RunningMeanMemory()
        loop = VidemusLoop(tau=tau, memory_updater=updater)
        for step in range(6):
            who = PARTNERS[step % len(PARTNERS)]
            loop.step(
                world,
                ExogenousInput(
                    partner_id=who,
                    cue=_noisy_cue(rng, prototypes[who]),
                    session_id="session-0",
                    step_index=step,
                ),
            )
        stranger_res = loop.step(
            world,
            ExogenousInput(
                partner_id="D",
                cue=_noisy_cue(rng, prototypes["D"]),
                session_id="session-0",
                step_index=6,
            ),
        )
        false_hits += int(stranger_res.thought.recognized)
    return false_hits / num_seeds


def evaluate_tau(tau: float, *, num_seeds: int = NUM_SEEDS) -> dict[str, dict[str, Any]]:
    modes: dict[str, dict[str, Any]] = {}
    for mode in ("markov", "session_reset", "scribo", "videmus"):
        trials = [run_single_trial(mode, seed, tau=tau) for seed in range(num_seeds)]

        first_hits = first_total = 0
        later_hits = later_total = 0
        early_hits = early_total = 0
        step1_hits = step1_total = 0
        recoveries = 0

        for trial in trials:
            seen_s0: set[str] = set()
            for entry in trial:
                recoveries += int(entry["recovered_from_trace"])
                if entry["session"] == 0:
                    if entry["partner"] in seen_s0:
                        first_total += 1
                        first_hits += int(entry["recognized"])
                    seen_s0.add(entry["partner"])
                else:
                    later_total += 1
                    later_hits += int(entry["recognized"])
                    if entry["idx_in_session"] == 0:
                        # Strict first contact: step 1 only of each later session.
                        step1_total += 1
                        step1_hits += int(entry["recognized"])
                    if entry["idx_in_session"] < len(PARTNERS):
                        # Early window: steps 1 to 3 of each later session.
                        early_total += 1
                        early_hits += int(entry["recognized"])

        stranger_fa = score_stranger_false_recognition(
            mode, num_seeds=num_seeds, tau=tau
        )
        modes[mode] = {
            "first_session_repeat_recognition": round(first_hits / first_total, 4),
            "later_session_recognition": round(later_hits / later_total, 4),
            "later_session_step1_reunion_rate": round(
                step1_hits / step1_total, 4
            ),
            "later_session_early_reunion_rate_steps_1_to_3": round(
                early_hits / early_total, 4
            ),
            "stranger_false_recognition": round(stranger_fa, 4),
            "trace_recoveries": recoveries,
        }
    return modes


def run_ablation(*, num_seeds: int = NUM_SEEDS) -> dict[str, Any]:
    primary = evaluate_tau(DEFAULT_TAU, num_seeds=num_seeds)
    sweep = {str(t): evaluate_tau(t, num_seeds=num_seeds) for t in SWEEP_TAUS}
    return {
        "disclaimer": (
            "Computational reference model of K. Mars's six dynamical equations. "
            "Not a reading of any real system and not a claim of consciousness."
        ),
        "config": {
            "num_features": NUM_FEATURES,
            "cue_sigma": CUE_SIGMA,
            "default_tau": DEFAULT_TAU,
            "sweep_taus": list(SWEEP_TAUS),
            "num_seeds": num_seeds,
            "seed_range": f"0..{num_seeds - 1}",
            "sessions": SESSIONS,
            "steps_per_session": STEPS_PER_SESSION,
            "partners": list(PARTNERS),
            "metric_definitions": {
                "later_session_step1_reunion_rate": (
                    "Share of recognized steps on step 1 only (idx_in_session == 0) "
                    "of each later session: strict first contact after a session boundary."
                ),
                "later_session_early_reunion_rate_steps_1_to_3": (
                    "Share of recognized steps over steps 1 to 3 "
                    "(idx_in_session < 3) of each later session. By steps 2 and 3 "
                    "memory may already have been rebuilt inside the new session."
                ),
            },
            "python_version": platform.python_version(),
            "command": "PYTHONPATH=src python3 experiments/run_reunion_ablation.py --write",
        },
        "primary_tau_1_2": primary,
        "threshold_sweep": sweep,
    }


def render_summary_markdown(data: dict[str, Any]) -> str:
    cfg = data["config"]
    prim = data["primary_tau_1_2"]
    sweep = data["threshold_sweep"]
    lines = [
        "# Encounter vs. Reunion Ablation Results",
        "",
        f"> **Disclaimer:** {data['disclaimer']}",
        "",
        "## Run Receipt",
        "",
        f"- **Command:** `{cfg['command']}`",
        f"- **Python version:** `{cfg['python_version']}`",
        f"- **Seeds:** `{cfg['seed_range']}` ({cfg['num_seeds']} deterministic trials per mode)",
        f"- **Geometry:** {cfg['num_features']} features, Gaussian cue noise sigma = {cfg['cue_sigma']}, {cfg['sessions']} sessions x {cfg['steps_per_session']} steps, partners {cfg['partners']}",
        f"- **Default threshold:** `tau = {cfg['default_tau']}`",
        "",
        "## Primary Ablation (`tau = 1.2`)",
        "",
        "Metric labels (audit M1 fix): **Step-1 Reunion** counts only step 1 of each later session (strict first contact after the boundary). **Steps 1-3 Reunion** counts the first 3 steps of each later session; by steps 2 and 3 memory may already have been rebuilt inside the new session. Earlier versions labeled the steps 1-3 figure \"Later-Session First-Contact Reunion\".",
        "",
        "| Mode | Session 1 Repeat Recognition | Later-Session Step-1 Reunion (Strict First Contact) | Later-Session Steps 1-3 Reunion | Later-Session Overall | Stranger False Recognition | Trace Recoveries |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for mode in ("markov", "session_reset", "scribo", "videmus"):
        m = prim[mode]
        lines.append(
            f"| `{mode}` | {m['first_session_repeat_recognition']:.4f} | "
            f"{m['later_session_step1_reunion_rate']:.4f} | "
            f"{m['later_session_early_reunion_rate_steps_1_to_3']:.4f} | "
            f"{m['later_session_recognition']:.4f} | "
            f"{m['stranger_false_recognition']:.4f} | {m['trace_recoveries']} |"
        )

    lines.extend(
        [
            "",
            "## Threshold Sweep (False-Recognition Trade-Off)",
            "",
            "| `tau` | `session_reset` Step 1 | `scribo` / `videmus` Step 1 | `session_reset` Steps 1-3 | `scribo` / `videmus` Steps 1-3 | Stranger False Recognition |",
            "| ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for t_str, res in sweep.items():
        lines.append(
            f"| {t_str} | {res['session_reset']['later_session_step1_reunion_rate']:.4f} | "
            f"{res['scribo']['later_session_step1_reunion_rate']:.4f} | "
            f"{res['session_reset']['later_session_early_reunion_rate_steps_1_to_3']:.4f} | "
            f"{res['scribo']['later_session_early_reunion_rate_steps_1_to_3']:.4f} | "
            f"{res['scribo']['stranger_false_recognition']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Honest Reading of Limits",
            "",
            "1. `markov` never recognizes any returning partner (0.0000 across all thresholds).",
            "2. `session_reset` collapses at session boundaries because internal `S_t` was wiped without inscription: on strict step 1 of each later session it recognizes nothing, and its small steps 1-3 rate comes from memory rebuilt inside the new session by steps 2 and 3.",
            "3. `scribo` matches `videmus` exactly here only because the serialized JSON trace is a lossless copy of `S_t`. Real-world traces are partial and lossy.",
            "4. Raising `tau` increases reunion hits at the direct cost of higher stranger false recognition. Any real application must calibrate `tau` or use a higher-dimensional identity signal.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Videmus Loop reunion ablation.")
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write JSON and Markdown outputs into experiments/results/.",
    )
    args = parser.parse_args()
    data = run_ablation()
    if args.write:
        results_dir = Path(__file__).resolve().parent / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        (results_dir / "ablation-results.json").write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8"
        )
        (results_dir / "ablation-summary.md").write_text(
            render_summary_markdown(data), encoding="utf-8"
        )
    print(json.dumps(data["primary_tau_1_2"], indent=2))


if __name__ == "__main__":
    main()
