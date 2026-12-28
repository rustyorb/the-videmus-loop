"""Reference implementations of V, C, E, and U for The Videmus Loop."""
from __future__ import annotations

import math

from .constraints import ConstraintSet, default_constraints
from .inscribe import (
    TraceValidationError,
    inscribe_trace,
    is_tombstone,
    serialize_trace,
    trace_block_reason,
    validate_trace_dict,
)
from .types import (
    Action,
    ExogenousInput,
    MemoryState,
    Observation,
    Thought,
    WorldState,
)


def euclidean_rms_distance(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """Root-mean-square Euclidean distance between two equal-length cue vectors."""
    if len(a) != len(b) or len(a) == 0:
        raise ValueError("Cue vectors must be non-empty and equal length.")
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / len(a))


def default_see(world: WorldState, exogenous: ExogenousInput) -> Observation:
    """See (V): O_t = V(R_t, I_t)."""
    readable: tuple[dict, ...] = ()
    # Tombstones are consulted on every step, so an erased partner cannot be
    # recognized from stale internal memory even when traces are not read.
    tombstones = tuple(tb for tb in world.tombstones if is_tombstone(tb))
    if exogenous.read_traces:
        readable = tuple(
            t
            for t in world.traces
            if t.get("intended_reader") == exogenous.reader
            and trace_block_reason(t, tombstones) is None
        )
        # Partner-level erasures stay visible so Think can strip the partner
        # from internal memory too.
        tombstones = tuple(tb for tb in tombstones if tb.get("erased_partner") is not None)
    return Observation(
        cue=exogenous.cue,
        readable_traces=readable,
        tombstones=tombstones,
        reader=exogenous.reader,
        session_id=exogenous.session_id,
        step_index=exogenous.step_index,
        timestamp=exogenous.timestamp,
        inscribe_after_step=exogenous.inscribe_after_step,
    )


def default_think(
    observation: Observation, memory: MemoryState, *, tau: float = 1.2
) -> Thought:
    """Think (C): P_t = C(O_t, S_t).

    If internal S_t is empty and readable Scribo traces exist in O_t, recover
    the newest readable trace before checking for reunion.

    Integrity (audit M2): only the newest readable trace is considered. If it
    fails validation or its SHA-256 check, no older trace is substituted; the
    failure is surfaced explicitly via Thought.integrity_failure and
    Thought.integrity_error, and recognition proceeds from the (empty) internal
    memory, so the step is an encounter.

    Erasure (audit M2): traces covered by a tombstone are already removed from
    O_t by See. Partners erased at partner level are also removed from internal
    memory here, so a stale in-memory cache cannot resurrect them.
    """
    effective = memory.copy()
    recovered = False
    recovered_id: str | None = None
    integrity_failure = False
    integrity_error: str | None = None

    erased_partners: set[str] = set()
    for tb in observation.tombstones:
        partner = tb.get("erased_partner")
        if partner is not None and tb.get("target_id") == observation.reader:
            erased_partners.add(partner)
    if erased_partners:
        for slot in erased_partners:
            effective.known.pop(slot, None)
            effective.counts.pop(slot, None)
        effective.revoked_consent -= erased_partners

    if effective.is_empty() and observation.readable_traces:
        newest = observation.readable_traces[-1]
        try:
            validate_trace_dict(newest)
            effective = MemoryState.from_dict(newest["memory_state"])
            recovered = True
            recovered_id = str(newest["trace_id"])
        except TraceValidationError as exc:
            integrity_failure = True
            integrity_error = (
                f"newest readable trace {newest.get('trace_id')!r} failed "
                f"validation: {exc}"
            )

    best_slot: str | None = None
    best_dist: float | None = None
    for slot, proto in effective.known.items():
        d = euclidean_rms_distance(observation.cue, proto)
        if best_dist is None or d < best_dist:
            best_slot = slot
            best_dist = d

    recognized = best_slot is not None and best_dist is not None and best_dist < tau
    mode = "reunion" if recognized else "encounter"
    return Thought(
        cue=observation.cue,
        matched_slot=best_slot if recognized else None,
        distance=best_dist,
        recognized=recognized,
        mode=mode,
        effective_memory=effective,
        recovered_from_trace=recovered,
        recovered_trace_id=recovered_id,
        integrity_failure=integrity_failure,
        integrity_error=integrity_error,
    )


def default_choose(
    thought: Thought,
    memory_next: MemoryState,
    constraints: ConstraintSet | None = None,
    *,
    inscribe_after_step: bool = False,
    writer: str = "agent",
    intended_reader: str = "agent",
    session_id: str = "session-0",
    step_index: int = 0,
    timestamp: str = "1970-01-01T00:00:00Z",
) -> Action:
    """Choose (E): a_t = E(P_t, S_{t+1}, constraints)."""
    active_constraints = constraints if constraints is not None else default_constraints()
    if thought.recognized and thought.matched_slot is not None:
        candidate = Action(
            kind="greet_recognized",
            payload=f"reunion:{thought.matched_slot}",
            inscription_requested=inscribe_after_step,
            writer=writer,
            intended_reader=intended_reader,
            session_id=session_id,
            step_index=step_index,
            timestamp=timestamp,
        )
    else:
        candidate = Action(
            kind="greet_encounter",
            payload="encounter:stranger",
            inscription_requested=inscribe_after_step,
            writer=writer,
            intended_reader=intended_reader,
            session_id=session_id,
            step_index=step_index,
            timestamp=timestamp,
        )
    return active_constraints.evaluate(candidate, thought, memory_next)


def default_evolve(
    world: WorldState, action: Action, memory_next: MemoryState
) -> tuple[WorldState, dict | None]:
    """Evolve (U): R_{t+1} = U(R_t, a_t, S_{t+1}).

    Updates the world action log and optionally inscribes a Scribo trace.
    """
    world.action_log.append(
        {
            "session_id": action.session_id,
            "step_index": action.step_index,
            "kind": action.kind,
            "payload": action.payload,
            "constraints_triggered": list(action.constraints_triggered),
        }
    )
    written_trace: dict | None = None
    if action.inscription_requested:
        trace_id = f"trace-{action.session_id}-step-{action.step_index}"
        written_trace = serialize_trace(
            memory_next,
            trace_id=trace_id,
            writer=action.writer,
            intended_reader=action.intended_reader,
            session_id=action.session_id,
            step_index=action.step_index,
            created_at=action.timestamp,
            constraints_applied=action.constraints_triggered,
            open_items=(),
        )
        written_trace = inscribe_trace(world, written_trace, memory_next=memory_next)
    return world, written_trace
