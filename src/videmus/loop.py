"""VidemusLoop runner executing V -> C -> M -> E -> U with optional reset."""
from __future__ import annotations

from dataclasses import dataclass, field

from .constraints import ConstraintSet, default_constraints
from .memory import MemoryUpdater, RunningMeanMemory
from .nodes import default_choose, default_evolve, default_see, default_think
from .types import ExogenousInput, MemoryState, StepResult, WorldState


@dataclass
class VidemusLoop:
    """Stateful runner for The Videmus Loop dynamical system.

    Computational reference model only (not a claim of machine consciousness).
    """

    tau: float = 1.2
    memory_updater: MemoryUpdater = field(default_factory=RunningMeanMemory)
    constraints: ConstraintSet = field(default_factory=default_constraints)
    memory: MemoryState = field(default_factory=MemoryState)

    def reset_internal_memory(self) -> None:
        """Apply discontinuity marker d_t = 1: clear internal S_t."""
        self.memory = MemoryState()

    def step(self, world: WorldState, exogenous: ExogenousInput) -> StepResult:
        """Execute one full circuit: V -> C -> M -> E -> U."""
        order: list[str] = []

        observation = default_see(world, exogenous)
        order.append("V")

        thought = default_think(observation, self.memory, tau=self.tau)
        order.append("C")

        memory_next = self.memory_updater(self.memory, thought)
        order.append("M")

        action = default_choose(
            thought,
            memory_next,
            self.constraints,
            inscribe_after_step=observation.inscribe_after_step,
            writer=exogenous.reader,
            intended_reader=exogenous.reader,
            session_id=exogenous.session_id,
            step_index=exogenous.step_index,
            timestamp=exogenous.timestamp,
        )
        order.append("E")

        _, trace_written = default_evolve(world, action, memory_next)
        order.append("U")

        self.memory = memory_next
        return StepResult(
            observation=observation,
            thought=thought,
            memory_next=memory_next,
            action=action,
            trace_written=trace_written,
            execution_order=tuple(order),
        )
