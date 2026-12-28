"""Memory update rules for Remember (M): S_{t+1} = M(S_t, P_t)."""
from __future__ import annotations

from typing import Protocol

from .types import MemoryState, Thought


class MemoryUpdater(Protocol):
    """Protocol for the Remember (M) node."""

    def __call__(self, memory: MemoryState, thought: Thought) -> MemoryState: ...


class RunningMeanMemory:
    """Videmus accumulation rule: running centroid per recognized partner slot."""

    def __call__(self, memory: MemoryState, thought: Thought) -> MemoryState:
        # Use effective_memory from Think (C), which includes any recovered Scribo trace.
        next_state = thought.effective_memory.copy()
        cue = thought.cue
        if thought.recognized and thought.matched_slot is not None:
            slot = thought.matched_slot
            n = next_state.counts[slot]
            prev = next_state.known[slot]
            updated = tuple((n * m + c) / (n + 1) for m, c in zip(prev, cue))
            next_state.known[slot] = updated
            next_state.counts[slot] = n + 1
        else:
            slot = f"slot-{len(next_state.known)}"
            next_state.known[slot] = tuple(cue)
            next_state.counts[slot] = 1
        return next_state


class ResetMemory:
    """Markov ablation rule: drops all accumulated memory every pass."""

    def __call__(self, memory: MemoryState, thought: Thought) -> MemoryState:
        return MemoryState()
