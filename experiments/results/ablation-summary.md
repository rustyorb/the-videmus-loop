# Encounter vs. Reunion Ablation Results

> **Disclaimer:** Computational reference model of K. Mars's six dynamical equations. Not a reading of any real system and not a claim of consciousness.

## Run Receipt

- **Command:** `PYTHONPATH=src python3 experiments/run_reunion_ablation.py --write`
- **Python version:** `3.13.5`
- **Seeds:** `0..399` (400 deterministic trials per mode)
- **Geometry:** 4 features, Gaussian cue noise sigma = 1.0, 3 sessions x 4 steps, partners ['A', 'B', 'C']
- **Default threshold:** `tau = 1.2`

## Primary Ablation (`tau = 1.2`)

Metric labels (audit M1 fix): **Step-1 Reunion** counts only step 1 of each later session (strict first contact after the boundary). **Steps 1-3 Reunion** counts the first 3 steps of each later session; by steps 2 and 3 memory may already have been rebuilt inside the new session. Earlier versions labeled the steps 1-3 figure "Later-Session First-Contact Reunion".

| Mode | Session 1 Repeat Recognition | Later-Session Step-1 Reunion (Strict First Contact) | Later-Session Steps 1-3 Reunion | Later-Session Overall | Stranger False Recognition | Trace Recoveries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `markov` | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 |
| `session_reset` | 0.4625 | 0.0000 | 0.0446 | 0.1459 | 0.1925 | 0 |
| `scribo` | 0.4625 | 0.5363 | 0.6038 | 0.6241 | 0.1925 | 800 |
| `videmus` | 0.4625 | 0.5363 | 0.6038 | 0.6241 | 0.1925 | 0 |

## Threshold Sweep (False-Recognition Trade-Off)

| `tau` | `session_reset` Step 1 | `scribo` / `videmus` Step 1 | `session_reset` Steps 1-3 | `scribo` / `videmus` Steps 1-3 | Stranger False Recognition |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.6 | 0.0000 | 0.0762 | 0.0021 | 0.1017 | 0.0175 |
| 0.8 | 0.0000 | 0.1925 | 0.0075 | 0.2496 | 0.0450 |
| 1.0 | 0.0000 | 0.3513 | 0.0221 | 0.4254 | 0.1025 |
| 1.2 | 0.0000 | 0.5363 | 0.0446 | 0.6038 | 0.1925 |
| 1.5 | 0.0000 | 0.7462 | 0.0896 | 0.8037 | 0.3175 |

## Honest Reading of Limits

1. `markov` never recognizes any returning partner (0.0000 across all thresholds).
2. `session_reset` collapses at session boundaries because internal `S_t` was wiped without inscription: on strict step 1 of each later session it recognizes nothing, and its small steps 1-3 rate comes from memory rebuilt inside the new session by steps 2 and 3.
3. `scribo` matches `videmus` exactly here only because the serialized JSON trace is a lossless copy of `S_t`. Real-world traces are partial and lossy.
4. Raising `tau` increases reunion hits at the direct cost of higher stranger false recognition. Any real application must calibrate `tau` or use a higher-dimensional identity signal.
