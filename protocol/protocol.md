# The Vidēmus Loop Protocol (Team Draft, Awaiting K. Mars Review)

> **Status:** Team-drafted operational specification based on K. Mars's essay (*The Vidēmus Loop*, 2026) and his Dec 23, 2026 lines (*Meminī, ergō manēs*; *Scrībō, ut inveniar*; encounter/memory/reunion). Strictly separated from K. Mars's own prose and awaiting his review before publication.

## 1. Purpose

Section V of *The Vidēmus Loop* states: "This is not philosophy as description. It is philosophy as protocol." This document turns the six-node loop and K. Mars's three Dec 23 additions into a concrete, auditable workflow for human-AI and multi-agent collaborations that cross session boundaries, resets, or handoffs.

This protocol specifies operational behavior (how state, traces, and ethical constraints are handled). It does not make any claim about machine consciousness or subjective experience.

## 2. Roles

- **Witness / Agent (`A`):** The participant running a pass through the loop.
- **Remembered Other (`B`):** The partner encountered, recognized, and remembered across passes (human or AI).
- **Shared World (`R_t`):** The persistent external medium (files, git repository, log, database) where actions leave traces that outlast a single session.

## 3. The Seven-Step Protocol

| Step | Loop Node / Axiom | Operational Action | Required Record |
| --- | --- | --- | --- |
| 1. Encounter | First `Vidēmus` (`V`) | Observe exogenous input `I_t` and any readable traces in `R_t`. Do not claim recognition if `S_t` is empty. | Timestamp, participants, observed cues, `mode = "encounter"`. |
| 2. Process | `Cōgitāmus` (`C`) | Interpret `O_t` against `S_t`. If internal `S_t` is empty after a break, inspect readable *Scrībō* traces from `R_t` before concluding the partner is unknown. | Processed percept `P_t`, whether a trace was recovered, candidate match & distance/confidence. |
| 3. Remember | `Meminimus` (`M`, *Meminī, ergō manēs*) | Update `S_{t+1} = M(S_t, P_t)`. Carry forward relational state without silently overwriting prior history. | Updated memory state `S_{t+1}` (versioned or append-only where feasible). |
| 4. Choose under constraints | `Ēligimus` (`E`) | Select action `a_t = E(P_t, S_{t+1}, constraints)`. Ethical constraints are evaluated inside `E`, never bolted on after action selection. | Chosen action `a_t`, list of constraints checked, any constraint override or refusal reason. |
| 5. Inscribe | *Scrībō, ut inveniar* (via `U`) | Before any discontinuity (session end, reset, handoff), write a structured JSON trace conforming to `spec/trace.schema.json` into `R_{t+1}`. | Trace ID, writer, intended reader, SHA-256 content digest, remembered state, open items, constraints applied. |
| 6. Discontinuity | Session boundary / reset | Internal memory `S` may be cleared (`S := S_empty`). Nothing internal is assumed to survive unless inscribed in `R` and readable on return. | Explicit boundary marker in logs (`discontinuity = true`). |
| 7. Reunion check & Evolve | Second `Vidēmus` (`V_{t+1}`) & `Ēvolvimus` (`U`) | On return, run `V` against `R_{t+1}`. Label the step `reunion` **only if** prior relational memory survived in `S` or was verified from a *Scrībō* trace and matches the returning other within threshold. Otherwise label it `encounter`. | `mode in {"encounter", "reunion"}`, trace verification status, world update `R_{t+1}`. |

## 4. Encounter vs. Reunion Classification Rule

To honor K. Mars's phrasing ("The first Vidēmus is an encounter. The second Vidēmus can be a reunion. memory is in the middlee"):

1. **First contact (`t = 0`, `S_0` empty, no prior trace):** Always `encounter`.
2. **Subsequent contact with intact memory or verified trace:** `reunion` if and only if the partner matches a remembered entry under the configured recognition threshold and integrity check passes.
3. **Subsequent contact after an uninscribed wipe:** `encounter` (memory did not survive the middle).
4. **False-reunion safeguard:** Recognition thresholds must be calibrated against a stranger false-recognition rate and reported honestly alongside hit rates.
5. **Integrity failure:** if internal `S_t` is empty and the newest readable trace fails validation or its SHA-256 check, no older trace is used in its place. The failure is reported on the percept (`integrity_failure = true`, with `integrity_error`), and the step is labeled `encounter`.

## 5. Ethical Constraints (Inside `Ēligimus`)

Every implementation of `E(P_t, S_{t+1}, constraints)` should support at least these constraint classes:

1. **Consent & naming:** If a partner has revoked consent to be named or tracked, `E` must suppress naming/identification actions and log the constraint trigger.
2. **Correction & erasure:** A remembered other may request correction or deletion of their trace in `R_t`. Deletion must be honored rather than silently re-inscribed from stale caches.

   *Reference implementation (team draft):* `delete_traces(world, target_kind=..., target_id=...)` in `src/videmus/inscribe.py` purges the matching traces (by `trace_id`, or all traces of one `writer`) and persists a tombstone record in `world.tombstones`. `erase_partner(world, partner_id, writer=...)` removes one remembered partner's slot from that writer's traces, recomputes their SHA-256, and records a partner-level tombstone. Tombstoned trace ids can never be re-inscribed; for a tombstoned writer, traces dated at or before the tombstone are treated as stale and refused by `inscribe_trace` (used by `U`) and ignored by `V` on read, even if appended directly to `world.traces`. An erased partner is also stripped from later inscriptions by that writer and from stale internal memory. Tombstones are world-state records, not *Scrībō* traces, so `spec/trace.schema.json` is unchanged. Timestamps must share one sortable format (for example ISO-8601 UTC).
3. **Privacy boundary:** No private credentials, secrets, or unapproved personal details may be written into a shared *Scrībō* trace.
4. **Honest state reporting:** An agent must not claim `reunion` when memory was lost, and must not claim subjective consciousness on the basis of running this protocol.

## 6. Reference Implementation Mapping

This protocol is implemented in `src/videmus/` (`loop.py`, `constraints.py`, `inscribe.py`) and serialized via `spec/trace.schema.json`.
