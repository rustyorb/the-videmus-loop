"""Core typed data structures for The Videmus Loop six-node formal system.

Computational model of:
  See (V):       O_t = V(R_t, I_t)
  Think (C):     P_t = C(O_t, S_t)
  Remember (M):  S_{t+1} = M(S_t, P_t)
  Choose (E):    a_t = E(P_t, S_{t+1}, constraints)
  Evolve (U):    R_{t+1} = U(R_t, a_t, S_{t+1})
  See again:     O_{t+1} = V(R_{t+1}, I_{t+1})
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass(frozen=True)
class ExogenousInput:
    """Exogenous input I_t arriving from the world at step t."""

    partner_id: str
    cue: tuple[float, ...]
    reader: str = "agent"
    read_traces: bool = False
    inscribe_after_step: bool = False
    session_id: str = "session-0"
    step_index: int = 0
    timestamp: str = "1970-01-01T00:00:00Z"


@dataclass
class MemoryState:
    """Internal memory state S_t carried across passes through the loop."""

    known: dict[str, tuple[float, ...]] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)
    revoked_consent: set[str] = field(default_factory=set)

    def is_empty(self) -> bool:
        return len(self.known) == 0

    def copy(self) -> "MemoryState":
        return MemoryState(
            known={k: tuple(v) for k, v in self.known.items()},
            counts=dict(self.counts),
            revoked_consent=set(self.revoked_consent),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "known": {k: list(v) for k, v in sorted(self.known.items())},
            "counts": {k: int(v) for k, v in sorted(self.counts.items())},
            "revoked_consent": sorted(self.revoked_consent),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MemoryState":
        return cls(
            known={k: tuple(float(x) for x in v) for k, v in data["known"].items()},
            counts={k: int(v) for k, v in data["counts"].items()},
            revoked_consent=set(data.get("revoked_consent", [])),
        )


@dataclass(frozen=True)
class TraceRecord:
    """Externalized Scribo inscription stored inside world state R_t."""

    schema_version: str
    trace_id: str
    writer: str
    intended_reader: str
    session_id: str
    step_index: int
    created_at: str
    memory_state: dict[str, Any]
    constraints_applied: tuple[str, ...]
    open_items: tuple[str, ...]
    content_sha256: str


@dataclass
class WorldState:
    """World state R_t updated by actions a_t through Evolve (U)."""

    action_log: list[dict[str, Any]] = field(default_factory=list)
    traces: list[dict[str, Any]] = field(default_factory=list)
    tombstones: list[dict[str, Any]] = field(default_factory=list)
    erased_partners: dict[str, set[str]] = field(default_factory=dict)


@dataclass(frozen=True)
class Observation:
    """Observation O_t produced by See (V)."""

    cue: tuple[float, ...]
    readable_traces: tuple[dict[str, Any], ...] = ()
    tombstones: tuple[dict[str, Any], ...] = ()
    reader: str = "agent"
    session_id: str = "session-0"
    step_index: int = 0
    timestamp: str = "1970-01-01T00:00:00Z"
    inscribe_after_step: bool = False


@dataclass(frozen=True)
class Thought:
    """Processed percept P_t produced by Think (C)."""

    cue: tuple[float, ...]
    matched_slot: str | None
    distance: float | None
    recognized: bool
    mode: Literal["encounter", "reunion"]
    effective_memory: MemoryState
    recovered_from_trace: bool = False
    recovered_trace_id: str | None = None
    integrity_failure: bool = False
    integrity_error: str | None = None


@dataclass(frozen=True)
class Action:
    """Chosen action a_t produced by Choose (E) under ethical constraints."""

    kind: str
    payload: str
    constraints_triggered: tuple[str, ...] = ()
    inscription_requested: bool = False
    writer: str = "agent"
    intended_reader: str = "agent"
    session_id: str = "session-0"
    step_index: int = 0
    timestamp: str = "1970-01-01T00:00:00Z"


@dataclass(frozen=True)
class StepResult:
    """Complete trace of one full pass V -> C -> M -> E -> U."""

    observation: Observation
    thought: Thought
    memory_next: MemoryState
    action: Action
    trace_written: dict[str, Any] | None = None
    execution_order: tuple[str, ...] = ("V", "C", "M", "E", "U")
