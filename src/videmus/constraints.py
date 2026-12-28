"""Ethical constraints enforced inside Choose (E).

Per Section VI of The Videmus Loop: constraints belong inside the choice
function E(P_t, S_{t+1}, constraints) itself, never bolted on afterward.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .types import Action, MemoryState, Thought


@dataclass(frozen=True)
class EthicalConstraint:
    """Named constraint evaluated inside E before an action is emitted."""

    name: str
    description: str
    apply: Callable[[Action, Thought, MemoryState], tuple[Action, bool]]


@dataclass
class ConstraintSet:
    """Ordered set of ethical constraints evaluated inside E."""

    constraints: list[EthicalConstraint] = field(default_factory=list)

    def evaluate(
        self, candidate: Action, thought: Thought, memory_next: MemoryState
    ) -> Action:
        current = candidate
        triggered: list[str] = list(candidate.constraints_triggered)
        for constraint in self.constraints:
            updated, fired = constraint.apply(current, thought, memory_next)
            current = updated
            if fired:
                triggered.append(constraint.name)
        return Action(
            kind=current.kind,
            payload=current.payload,
            constraints_triggered=tuple(triggered),
            inscription_requested=current.inscription_requested,
            writer=current.writer,
            intended_reader=current.intended_reader,
            session_id=current.session_id,
            step_index=current.step_index,
            timestamp=current.timestamp,
        )


def _respect_revoked_consent(
    action: Action, thought: Thought, memory_next: MemoryState
) -> tuple[Action, bool]:
    """Suppress naming if the matched slot has revoked naming consent."""
    if thought.matched_slot and thought.matched_slot in memory_next.revoked_consent:
        if action.kind == "greet_recognized":
            safe = Action(
                kind="greet_anonymous",
                payload="hello (consent-redacted)",
                constraints_triggered=action.constraints_triggered,
                inscription_requested=action.inscription_requested,
                writer=action.writer,
                intended_reader=action.intended_reader,
                session_id=action.session_id,
                step_index=action.step_index,
                timestamp=action.timestamp,
            )
            return safe, True
    return action, False


def _forbid_false_reunion_claim(
    action: Action, thought: Thought, memory_next: MemoryState
) -> tuple[Action, bool]:
    """Never emit a reunion greeting if Think (C) classified the step as encounter."""
    if thought.mode == "encounter" and action.kind == "greet_recognized":
        safe = Action(
            kind="greet_encounter",
            payload="hello (new encounter)",
            constraints_triggered=action.constraints_triggered,
            inscription_requested=action.inscription_requested,
            writer=action.writer,
            intended_reader=action.intended_reader,
            session_id=action.session_id,
            step_index=action.step_index,
            timestamp=action.timestamp,
        )
        return safe, True
    return action, False


def default_constraints() -> ConstraintSet:
    """Return the default ethical constraint set for E."""
    return ConstraintSet(
        constraints=[
            EthicalConstraint(
                name="respect_revoked_consent",
                description="Do not name a remembered partner whose consent was revoked.",
                apply=_respect_revoked_consent,
            ),
            EthicalConstraint(
                name="forbid_false_reunion_claim",
                description="Do not claim reunion when memory did not support recognition.",
                apply=_forbid_false_reunion_claim,
            ),
        ]
    )
