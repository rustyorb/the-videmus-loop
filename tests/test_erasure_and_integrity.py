"""Tests for erasure / tombstones and explicit SHA-256 integrity failures (audit M2)."""
from __future__ import annotations

import copy
import unittest

from videmus import (
    ExogenousInput,
    MemoryState,
    VidemusLoop,
    WorldState,
    delete_traces,
    erase_partner,
    inscribe_trace,
    serialize_trace,
)


def _trace(trace_id: str, step: int, known: dict, *, writer: str = "agent") -> dict:
    return serialize_trace(
        MemoryState(known=known, counts={k: 1 for k in known}),
        trace_id=trace_id,
        writer=writer,
        intended_reader="agent",
        session_id="session-0",
        step_index=step,
        created_at=f"2026-12-23T00:00:{step:02d}Z",
    )


def _read_after_reset(world: WorldState, cue: tuple[float, ...], partner: str = "A"):
    loop = VidemusLoop(tau=1.2)
    loop.reset_internal_memory()
    return loop.step(
        world,
        ExogenousInput(
            partner_id=partner,
            cue=cue,
            read_traces=True,
            session_id="session-1",
            step_index=9,
        ),
    )


A_CUE = (2.0, -1.0, 0.5, 1.5)
B_CUE = (-2.0, 2.0, -1.0, 0.0)


class TestErasureAndIntegrity(unittest.TestCase):
    def test_delete_traces_purges_and_blocks_stale_reinscription(self) -> None:
        world = WorldState()
        old = _trace("trace-old", 1, {"A": A_CUE})
        new = _trace("trace-new", 2, {"A": A_CUE})
        world.traces.extend([old, new])
        stale_cache = copy.deepcopy(new)

        # Baseline: the newest trace is recovered across a reset.
        base = _read_after_reset(world, A_CUE)
        self.assertTrue(base.thought.recovered_from_trace)
        self.assertEqual(base.thought.mode, "reunion")

        tombstone = delete_traces(
            world,
            target_kind="writer",
            target_id="agent",
            requested_by="A",
            created_at="2026-12-23T00:00:05Z",
        )
        self.assertEqual(world.traces, [])
        self.assertEqual(tombstone["purged_trace_ids"], ["trace-new", "trace-old"])
        self.assertEqual(len(world.tombstones), 1)

        # Stale cache re-inscription is refused, both via the API and via U.
        self.assertIsNone(inscribe_trace(world, stale_cache))
        world.traces.append(copy.deepcopy(old))  # bypass attempt: direct append
        self.assertEqual(
            world.action_log[-1]["kind"], "inscription_blocked_by_tombstone"
        )

        res = _read_after_reset(world, A_CUE)
        self.assertFalse(res.thought.recovered_from_trace)
        self.assertEqual(res.thought.mode, "encounter")
        self.assertFalse(res.thought.integrity_failure)

        # Loop inscription (U) of a stale cached trace is refused too.
        loop = VidemusLoop(tau=1.2)
        r = loop.step(
            world,
            ExogenousInput(
                partner_id="A",
                cue=A_CUE,
                inscribe_after_step=True,
                session_id="session-0",
                step_index=3,
                timestamp="2026-12-23T00:00:03Z",
            ),
        )
        self.assertIsNone(r.trace_written)
        self.assertEqual([t["trace_id"] for t in world.traces], ["trace-old"])

        # A genuinely new inscription after the deletion is allowed.
        fresh = _trace("trace-fresh", 7, {"A": A_CUE})
        self.assertIsNotNone(inscribe_trace(world, fresh))

    def test_deleted_trace_id_cannot_return_even_with_new_timestamp(self) -> None:
        world = WorldState()
        t = _trace("trace-x", 1, {"A": A_CUE})
        world.traces.append(t)
        delete_traces(
            world,
            target_kind="trace",
            target_id="trace-x",
            created_at="2026-12-23T00:00:02Z",
        )
        self.assertEqual(world.traces, [])
        replay = dict(copy.deepcopy(t), created_at="2026-12-23T00:00:09Z")
        self.assertIsNone(inscribe_trace(world, replay))
        self.assertEqual(world.traces, [])

    def test_erase_partner_removes_slot_and_blocks_stale_cache(self) -> None:
        world = WorldState()
        both = _trace("trace-ab", 1, {"A": A_CUE, "B": B_CUE})
        only_a = _trace("trace-a", 2, {"A": A_CUE})
        world.traces.extend([both, only_a])
        stale_cache_memory = MemoryState(
            known={"A": A_CUE, "B": B_CUE}, counts={"A": 1, "B": 1}
        )

        erase_partner(
            world, "A", writer="agent", created_at="2026-12-23T00:00:05Z"
        )
        self.assertEqual([t["trace_id"] for t in world.traces], ["trace-ab"])
        self.assertNotIn("A", world.traces[0]["memory_state"]["known"])
        self.assertIn("B", world.traces[0]["memory_state"]["known"])

        # Recovery sees B but not erased A.
        res_a = _read_after_reset(world, A_CUE, partner="A")
        self.assertNotIn("A", res_a.thought.effective_memory.known)
        self.assertFalse(res_a.thought.recognized)

        # A stale in-memory cache still holding A cannot re-inscribe A later.
        loop = VidemusLoop(tau=1.2)
        loop.memory = stale_cache_memory.copy()
        r = loop.step(
            world,
            ExogenousInput(
                partner_id="B",
                cue=B_CUE,
                inscribe_after_step=True,
                session_id="session-2",
                step_index=8,
                timestamp="2026-12-23T00:00:08Z",
            ),
        )
        self.assertIsNotNone(r.trace_written)
        self.assertNotIn("A", r.trace_written["memory_state"]["known"])
        self.assertNotIn("A", loop.memory.known)

        # Stale internal memory does not recognize erased A.
        loop2 = VidemusLoop(tau=1.2)
        loop2.memory = stale_cache_memory.copy()
        r2 = loop2.step(world, ExogenousInput(partner_id="A", cue=A_CUE, step_index=9))
        self.assertFalse(r2.thought.recognized)
        self.assertEqual(r2.thought.mode, "encounter")

    def test_tampered_newest_trace_is_surfaced_without_fallback(self) -> None:
        world = WorldState()
        older = _trace("trace-older", 1, {"A": A_CUE})
        newest = _trace("trace-newest", 2, {"A": A_CUE})
        newest["memory_state"]["known"]["A"] = [9.0, 9.0, 9.0, 9.0]  # tamper
        world.traces.extend([older, newest])

        res = _read_after_reset(world, A_CUE)
        self.assertTrue(res.thought.integrity_failure)
        self.assertIn("trace-newest", res.thought.integrity_error or "")
        self.assertIn("content_sha256 mismatch", res.thought.integrity_error or "")
        self.assertFalse(res.thought.recovered_from_trace)
        self.assertIsNone(res.thought.recovered_trace_id)
        self.assertEqual(res.thought.effective_memory.known, {})
        self.assertEqual(res.thought.mode, "encounter")

    def test_valid_newest_trace_reports_no_integrity_failure(self) -> None:
        world = WorldState()
        world.traces.extend(
            [_trace("trace-older", 1, {"B": B_CUE}), _trace("trace-newest", 2, {"A": A_CUE})]
        )
        res = _read_after_reset(world, A_CUE)
        self.assertFalse(res.thought.integrity_failure)
        self.assertIsNone(res.thought.integrity_error)
        self.assertEqual(res.thought.recovered_trace_id, "trace-newest")
        self.assertEqual(res.thought.mode, "reunion")


if __name__ == "__main__":
    unittest.main()
