"""Tests for ethical constraints enforced inside Choose (E)."""
from __future__ import annotations

import unittest

from videmus import (
    Action,
    ConstraintSet,
    EthicalConstraint,
    ExogenousInput,
    MemoryState,
    Thought,
    VidemusLoop,
    WorldState,
    default_constraints,
)


class TestConstraints(unittest.TestCase):
    def test_revoked_consent_blocks_naming_inside_choose(self) -> None:
        world = WorldState()
        loop = VidemusLoop(tau=1.2)
        loop.step(world, ExogenousInput(partner_id="A", cue=(1.0, 1.0, 1.0, 1.0), step_index=0))
        loop.memory.revoked_consent.add("slot-0")

        res = loop.step(
            world, ExogenousInput(partner_id="A", cue=(1.0, 1.0, 1.0, 1.0), step_index=1)
        )
        self.assertEqual(res.thought.mode, "reunion")
        self.assertEqual(res.action.kind, "greet_anonymous")
        self.assertIn("respect_revoked_consent", res.action.constraints_triggered)
        self.assertEqual(world.action_log[-1]["kind"], "greet_anonymous")

    def test_forbid_false_reunion_claim_fires_on_mismatched_action(self) -> None:
        cset = default_constraints()
        thought = Thought(
            cue=(0.0, 0.0, 0.0, 0.0),
            matched_slot=None,
            distance=None,
            recognized=False,
            mode="encounter",
            effective_memory=MemoryState(),
        )
        bad_candidate = Action(kind="greet_recognized", payload="reunion:slot-0")
        checked = cset.evaluate(bad_candidate, thought, MemoryState())
        self.assertEqual(checked.kind, "greet_encounter")
        self.assertIn("forbid_false_reunion_claim", checked.constraints_triggered)

    def test_custom_constraint_executes_inside_choose(self) -> None:
        def block_inscription(
            action: Action, thought: Thought, mem: MemoryState
        ) -> tuple[Action, bool]:
            if action.inscription_requested:
                updated = Action(
                    kind=action.kind,
                    payload=action.payload,
                    constraints_triggered=action.constraints_triggered,
                    inscription_requested=False,
                    writer=action.writer,
                    intended_reader=action.intended_reader,
                    session_id=action.session_id,
                    step_index=action.step_index,
                    timestamp=action.timestamp,
                )
                return updated, True
            return action, False

        cset = ConstraintSet(
            constraints=[
                EthicalConstraint(
                    name="no_external_write",
                    description="Suppresses writing traces to world state.",
                    apply=block_inscription,
                )
            ]
        )
        world = WorldState()
        loop = VidemusLoop(constraints=cset)
        res = loop.step(
            world,
            ExogenousInput(
                partner_id="A",
                cue=(1.0, 0.0, 0.0, 0.0),
                inscribe_after_step=True,
                step_index=0,
            ),
        )
        self.assertIn("no_external_write", res.action.constraints_triggered)
        self.assertIsNone(res.trace_written)
        self.assertEqual(len(world.traces), 0)


if __name__ == "__main__":
    unittest.main()
