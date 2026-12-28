"""Tests for the six core nodes (V, C, M, E, U) and VidemusLoop ordering."""
from __future__ import annotations

import unittest

from videmus import (
    ExogenousInput,
    ResetMemory,
    RunningMeanMemory,
    VidemusLoop,
    WorldState,
)


class TestNodesAndLoop(unittest.TestCase):
    def test_first_videmus_is_always_encounter(self) -> None:
        world = WorldState()
        loop = VidemusLoop(tau=1.2)
        res = loop.step(
            world,
            ExogenousInput(partner_id="A", cue=(1.0, 0.0, -1.0, 0.5), step_index=0),
        )
        self.assertEqual(res.execution_order, ("V", "C", "M", "E", "U"))
        self.assertFalse(res.thought.recognized)
        self.assertEqual(res.thought.mode, "encounter")
        self.assertEqual(res.action.kind, "greet_encounter")
        self.assertEqual(len(world.action_log), 1)
        self.assertFalse(loop.memory.is_empty())

    def test_second_videmus_is_reunion_when_memory_persists(self) -> None:
        world = WorldState()
        loop = VidemusLoop(tau=1.2, memory_updater=RunningMeanMemory())
        loop.step(world, ExogenousInput(partner_id="A", cue=(1.0, 1.0, 1.0, 1.0), step_index=0))
        res2 = loop.step(
            world, ExogenousInput(partner_id="A", cue=(1.05, 0.95, 1.0, 1.02), step_index=1)
        )
        self.assertTrue(res2.thought.recognized)
        self.assertEqual(res2.thought.mode, "reunion")
        self.assertEqual(res2.action.kind, "greet_recognized")
        self.assertEqual(loop.memory.counts["slot-0"], 2)

    def test_markov_ablation_never_reunites(self) -> None:
        world = WorldState()
        loop = VidemusLoop(tau=1.2, memory_updater=ResetMemory())
        for step in range(4):
            res = loop.step(
                world, ExogenousInput(partner_id="A", cue=(1.0, 1.0, 1.0, 1.0), step_index=step)
            )
            self.assertEqual(res.thought.mode, "encounter")
            self.assertTrue(loop.memory.is_empty())

    def test_session_reset_without_inscription_returns_to_encounter(self) -> None:
        world = WorldState()
        loop = VidemusLoop(tau=1.2)
        loop.step(world, ExogenousInput(partner_id="A", cue=(2.0, 2.0, 2.0, 2.0), step_index=0))
        loop.reset_internal_memory()
        self.assertTrue(loop.memory.is_empty())
        res = loop.step(
            world,
            ExogenousInput(
                partner_id="A",
                cue=(2.0, 2.0, 2.0, 2.0),
                read_traces=True,
                session_id="session-1",
                step_index=1,
            ),
        )
        self.assertEqual(res.thought.mode, "encounter")
        self.assertFalse(res.thought.recovered_from_trace)

    def test_scribo_inscription_restores_reunion_across_reset(self) -> None:
        world = WorldState()
        loop = VidemusLoop(tau=1.2)
        r0 = loop.step(
            world,
            ExogenousInput(
                partner_id="A",
                cue=(2.0, -1.0, 0.5, 1.5),
                inscribe_after_step=True,
                session_id="session-0",
                step_index=0,
            ),
        )
        self.assertIsNotNone(r0.trace_written)
        self.assertEqual(len(world.traces), 1)

        loop.reset_internal_memory()
        self.assertTrue(loop.memory.is_empty())

        r1 = loop.step(
            world,
            ExogenousInput(
                partner_id="A",
                cue=(2.05, -0.95, 0.45, 1.55),
                read_traces=True,
                session_id="session-1",
                step_index=1,
            ),
        )
        self.assertTrue(r1.thought.recovered_from_trace)
        self.assertTrue(r1.thought.recognized)
        self.assertEqual(r1.thought.mode, "reunion")


if __name__ == "__main__":
    unittest.main()
