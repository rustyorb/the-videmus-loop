"""Tests for deterministic reproducibility of experiments/run_reunion_ablation.py."""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP_PATH = ROOT / "experiments" / "run_reunion_ablation.py"
SAVED_JSON = ROOT / "experiments" / "results" / "ablation-results.json"


def _load_experiment_module():
    spec = importlib.util.spec_from_file_location("run_reunion_ablation", EXP_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestExperiments(unittest.TestCase):
    def test_ablation_is_deterministic_on_small_seed_subset(self) -> None:
        mod = _load_experiment_module()
        run_a = mod.evaluate_tau(1.2, num_seeds=40)
        run_b = mod.evaluate_tau(1.2, num_seeds=40)
        self.assertEqual(run_a, run_b)
        self.assertEqual(run_a["markov"]["later_session_step1_reunion_rate"], 0.0)
        self.assertEqual(
            run_a["scribo"]["later_session_step1_reunion_rate"],
            run_a["videmus"]["later_session_step1_reunion_rate"],
        )
        self.assertGreater(
            run_a["scribo"]["later_session_step1_reunion_rate"],
            run_a["session_reset"]["later_session_step1_reunion_rate"],
        )

    def test_saved_results_json_matches_live_400_seed_run(self) -> None:
        self.assertTrue(SAVED_JSON.exists(), "Saved ablation-results.json must exist.")
        saved = json.loads(SAVED_JSON.read_text(encoding="utf-8"))
        mod = _load_experiment_module()
        live_primary = mod.evaluate_tau(1.2, num_seeds=400)
        self.assertEqual(saved["primary_tau_1_2"], live_primary)


if __name__ == "__main__":
    unittest.main()
