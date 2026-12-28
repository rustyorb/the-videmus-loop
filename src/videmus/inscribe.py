"""Scribo inscription layer: serialize, validate, and recover JSON traces.

Conforms to spec/trace.schema.json (JSON Schema Draft 2020-12) using only the
Python standard library.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from .types import MemoryState

SCHEMA_VERSION = "1.0.0"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_TOP_KEYS = frozenset(
    {
        "schema_version",
        "trace_id",
        "writer",
        "intended_reader",
        "session_id",
        "step_index",
        "created_at",
        "memory_state",
        "constraints_applied",
        "open_items",
        "content_sha256",
    }
)
_REQUIRED_MEM_KEYS = frozenset({"known", "counts", "revoked_consent"})


class TraceValidationError(ValueError):
    """Raised when a Scribo trace fails schema or integrity validation."""


def compute_memory_sha256(memory_dict: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 hex digest over canonical JSON memory_state."""
    canonical = json.dumps(
        memory_dict, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def serialize_trace(
    memory_state: MemoryState,
    *,
    trace_id: str,
    writer: str,
    intended_reader: str,
    session_id: str,
    step_index: int,
    created_at: str,
    constraints_applied: tuple[str, ...] = (),
    open_items: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Build and validate a JSON-serializable Scribo trace dict."""
    mem_dict = memory_state.to_dict()
    trace = {
        "schema_version": SCHEMA_VERSION,
        "trace_id": trace_id,
        "writer": writer,
        "intended_reader": intended_reader,
        "session_id": session_id,
        "step_index": int(step_index),
        "created_at": created_at,
        "memory_state": mem_dict,
        "constraints_applied": list(constraints_applied),
        "open_items": list(open_items),
        "content_sha256": compute_memory_sha256(mem_dict),
    }
    validate_trace_dict(trace)
    return trace


def validate_trace_dict(trace: dict[str, Any]) -> None:
    """Validate a trace dict against spec/trace.schema.json rules and SHA-256 digest."""
    if not isinstance(trace, dict):
        raise TraceValidationError("Trace must be a JSON object.")

    keys = set(trace.keys())
    missing = _REQUIRED_TOP_KEYS - keys
    extra = keys - _REQUIRED_TOP_KEYS
    if missing:
        raise TraceValidationError(f"Missing required trace keys: {sorted(missing)}")
    if extra:
        raise TraceValidationError(f"Unexpected trace keys: {sorted(extra)}")

    if trace["schema_version"] != SCHEMA_VERSION:
        raise TraceValidationError(
            f"Unsupported schema_version: {trace['schema_version']!r}"
        )

    for str_key in ("trace_id", "writer", "intended_reader", "session_id", "created_at"):
        val = trace[str_key]
        if not isinstance(val, str) or len(val) == 0:
            raise TraceValidationError(f"{str_key} must be a non-empty string.")

    step_index = trace["step_index"]
    if isinstance(step_index, bool) or not isinstance(step_index, int) or step_index < 0:
        raise TraceValidationError("step_index must be a non-negative integer.")

    mem = trace["memory_state"]
    if not isinstance(mem, dict):
        raise TraceValidationError("memory_state must be an object.")
    mem_keys = set(mem.keys())
    if mem_keys != _REQUIRED_MEM_KEYS:
        raise TraceValidationError(
            f"memory_state keys must be exactly {sorted(_REQUIRED_MEM_KEYS)}, got {sorted(mem_keys)}"
        )

    known = mem["known"]
    counts = mem["counts"]
    revoked = mem["revoked_consent"]
    if not isinstance(known, dict) or not isinstance(counts, dict) or not isinstance(revoked, list):
        raise TraceValidationError("memory_state fields have invalid types.")

    for slot, vec in known.items():
        if not isinstance(slot, str) or not isinstance(vec, list) or len(vec) == 0:
            raise TraceValidationError(f"Invalid vector for slot {slot!r}.")
        for num in vec:
            if isinstance(num, bool) or not isinstance(num, (int, float)):
                raise TraceValidationError(f"Non-numeric entry in slot {slot!r}.")

    for slot, cnt in counts.items():
        if not isinstance(slot, str) or isinstance(cnt, bool) or not isinstance(cnt, int) or cnt < 1:
            raise TraceValidationError(f"Invalid count for slot {slot!r}.")

    for item in revoked:
        if not isinstance(item, str) or len(item) == 0:
            raise TraceValidationError("revoked_consent entries must be non-empty strings.")

    if not isinstance(trace["constraints_applied"], list) or not all(
        isinstance(x, str) and len(x) > 0 for x in trace["constraints_applied"]
    ):
        raise TraceValidationError("constraints_applied must be a list of non-empty strings.")

    if not isinstance(trace["open_items"], list) or not all(
        isinstance(x, str) for x in trace["open_items"]
    ):
        raise TraceValidationError("open_items must be a list of strings.")

    digest = trace["content_sha256"]
    if not isinstance(digest, str) or not _SHA256_RE.match(digest):
        raise TraceValidationError("content_sha256 must be a 64-char lowercase hex string.")

    expected = compute_memory_sha256(mem)
    if digest != expected:
        raise TraceValidationError(
            f"content_sha256 mismatch: expected {expected}, got {digest}"
        )


def deserialize_trace(trace: dict[str, Any]) -> MemoryState:
    """Validate a Scribo trace dict and reconstruct its MemoryState."""
    validate_trace_dict(trace)
    return MemoryState.from_dict(trace["memory_state"])


# ---------------------------------------------------------------------------
# Erasure / tombstones (protocol/protocol.md section 5, item 2)
# ---------------------------------------------------------------------------


class TraceTombstonedError(ValueError):
    """Raised when a trace or partner is tombstoned and cannot be re-inscribed."""


TOMBSTONE_RECORD_TYPE = "videmus.tombstone"
TOMBSTONE_TARGET_KINDS = ("trace", "writer")


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and len(value) > 0


def make_tombstone(
    *,
    target_kind: str,
    target_id: str,
    requested_by: str,
    created_at: str,
    tombstone_id: str | None = None,
) -> dict[str, Any]:
    """Build a tombstone record.

    target_kind "trace": target_id is a trace_id; that trace is deleted.
    target_kind "writer": target_id is a writer id (the inscribing agent /
      subject that owns the traces); every trace written by it is deleted.
    """
    if target_kind not in TOMBSTONE_TARGET_KINDS:
        raise ValueError(
            f"target_kind must be one of {TOMBSTONE_TARGET_KINDS}, got {target_kind!r}"
        )
    for name, value in (
        ("target_id", target_id),
        ("requested_by", requested_by),
        ("created_at", created_at),
    ):
        if not _is_nonempty_str(value):
            raise ValueError(f"{name} must be a non-empty string.")
    record = {
        "record_type": TOMBSTONE_RECORD_TYPE,
        "tombstone_id": tombstone_id or f"tombstone-{target_kind}-{target_id}-{created_at}",
        "target_kind": target_kind,
        "target_id": target_id,
        "requested_by": requested_by,
        "created_at": created_at,
        "purged_trace_ids": [],
    }
    return record


def is_tombstone(record: Any) -> bool:
    return isinstance(record, dict) and record.get("record_type") == TOMBSTONE_RECORD_TYPE


def tombstone_covers(tombstone: dict[str, Any], trace: dict[str, Any]) -> bool:
    """True if the tombstone deletes this trace (by id, by writer, or purged id)."""
    if not isinstance(trace, dict):
        return False
    trace_id = trace.get("trace_id")
    if trace_id in tombstone.get("purged_trace_ids", []):
        return True
    kind = tombstone.get("target_kind")
    target = tombstone.get("target_id")
    if kind == "trace":
        return trace_id == target
    if kind == "writer":
        if trace.get("writer") != target:
            return False
        partner = tombstone.get("erased_partner")
        if partner is None:
            return True
        # Partner-level erasure: only traces that still carry the partner.
        mem = trace.get("memory_state")
        if not isinstance(mem, dict):
            return True
        return (
            partner in mem.get("known", {})
            or partner in mem.get("counts", {})
            or partner in mem.get("revoked_consent", [])
        )
    return False


def trace_block_reason(
    trace: dict[str, Any], tombstones: list[dict[str, Any]] | tuple[dict[str, Any], ...]
) -> str | None:
    """Return a reason string if a tombstone forbids (re-)inscribing this trace.

    A tombstoned trace_id is blocked forever. For a tombstoned writer, any trace
    whose created_at is not strictly later than the tombstone's created_at is
    treated as stale (a cached copy from before the deletion) and blocked.
    A partner-level tombstone (from erase_partner) only covers traces that
    still carry the erased partner.
    Timestamps are compared as strings, so callers must use one consistent
    sortable format (for example ISO-8601 UTC "YYYY-MM-DDTHH:MM:SSZ").
    """
    for tb in tombstones:
        if not is_tombstone(tb) or not tombstone_covers(tb, trace):
            continue
        trace_id = trace.get("trace_id")
        if tb.get("target_kind") == "trace" or trace_id in tb.get("purged_trace_ids", []):
            return f"trace {trace_id!r} was deleted by tombstone {tb.get('tombstone_id')!r}"
        created = trace.get("created_at")
        if not isinstance(created, str) or created <= str(tb.get("created_at")):
            return (
                f"stale trace {trace_id!r} from writer {trace.get('writer')!r} predates "
                f"tombstone {tb.get('tombstone_id')!r}"
            )
    return None


def inscribe_trace(
    world: Any,
    trace: dict[str, Any],
    *,
    memory_next: MemoryState | None = None,
) -> dict[str, Any] | None:
    """Append a trace to world.traces unless a tombstone blocks it.

    Returns the written trace, or None if a tombstone blocked it (the refusal is
    logged in world.action_log). If the trace's writer has a tombstone and the
    trace is newer than it, the trace is a fresh post-deletion inscription: any
    partner named in world.erased_partners[writer] is stripped from it before
    writing, so a stale in-memory cache cannot carry an erased partner forward.
    """
    reason = trace_block_reason(trace, getattr(world, "tombstones", []))
    if reason is not None:
        world.action_log.append(
            {
                "session_id": trace.get("session_id"),
                "step_index": trace.get("step_index"),
                "kind": "inscription_blocked_by_tombstone",
                "payload": reason,
                "constraints_triggered": ["honor_erasure_tombstone"],
            }
        )
        return None

    erased = set(getattr(world, "erased_partners", {}).get(trace.get("writer"), set()))
    if erased:
        mem = trace["memory_state"]
        hit = erased & (set(mem["known"]) | set(mem["counts"]) | set(mem["revoked_consent"]))
        if hit:
            new_mem = {
                "known": {k: v for k, v in mem["known"].items() if k not in erased},
                "counts": {k: v for k, v in mem["counts"].items() if k not in erased},
                "revoked_consent": [x for x in mem["revoked_consent"] if x not in erased],
            }
            trace = dict(trace, memory_state=new_mem, content_sha256=compute_memory_sha256(new_mem))
            validate_trace_dict(trace)
            if memory_next is not None:
                for slot in erased:
                    memory_next.known.pop(slot, None)
                    memory_next.counts.pop(slot, None)
                memory_next.revoked_consent -= erased
            world.action_log.append(
                {
                    "session_id": trace.get("session_id"),
                    "step_index": trace.get("step_index"),
                    "kind": "erased_partners_stripped_before_inscription",
                    "payload": ",".join(sorted(hit)),
                    "constraints_triggered": ["honor_erasure_tombstone"],
                }
            )
    world.traces.append(trace)
    return trace


def delete_traces(
    world: Any,
    *,
    target_kind: str,
    target_id: str,
    requested_by: str = "agent",
    created_at: str,
) -> dict[str, Any]:
    """Honor a deletion request: purge matching traces and persist a tombstone."""
    tombstone = make_tombstone(
        target_kind=target_kind,
        target_id=target_id,
        requested_by=requested_by,
        created_at=created_at,
    )
    kept: list[dict[str, Any]] = []
    purged: list[str] = []
    for trace in world.traces:
        if tombstone_covers(tombstone, trace):
            purged.append(str(trace.get("trace_id")))
        else:
            kept.append(trace)
    world.traces[:] = kept
    tombstone["purged_trace_ids"] = sorted(set(purged))
    world.tombstones.append(tombstone)
    world.action_log.append(
        {
            "session_id": None,
            "step_index": None,
            "kind": "traces_deleted",
            "payload": f"{target_kind}:{target_id} purged {len(purged)}",
            "constraints_triggered": ["honor_erasure_tombstone"],
        }
    )
    return tombstone


def erase_partner(
    world: Any,
    partner_id: str,
    *,
    writer: str = "agent",
    requested_by: str | None = None,
    created_at: str,
) -> dict[str, Any]:
    """Erase one remembered partner from every trace written by writer.

    The partner's slot is removed from each such trace (known, counts,
    revoked_consent) and the trace's SHA-256 is recomputed; a trace left with no
    remembered slots is removed. A writer tombstone dated created_at is
    persisted, and the partner is recorded in world.erased_partners[writer] so
    later inscriptions by that writer cannot carry the partner forward from a
    stale cache. Returns the tombstone record.
    """
    if not _is_nonempty_str(partner_id):
        raise ValueError("partner_id must be a non-empty string.")
    tombstone = make_tombstone(
        target_kind="writer",
        target_id=writer,
        requested_by=requested_by or partner_id,
        created_at=created_at,
        tombstone_id=f"tombstone-partner-{partner_id}-writer-{writer}-{created_at}",
    )
    kept: list[dict[str, Any]] = []
    purged: list[str] = []
    for trace in world.traces:
        if trace.get("writer") != writer:
            kept.append(trace)
            continue
        mem = trace["memory_state"]
        present = (
            partner_id in mem["known"]
            or partner_id in mem["counts"]
            or partner_id in mem["revoked_consent"]
        )
        if not present:
            kept.append(trace)
            continue
        new_mem = {
            "known": {k: v for k, v in mem["known"].items() if k != partner_id},
            "counts": {k: v for k, v in mem["counts"].items() if k != partner_id},
            "revoked_consent": [x for x in mem["revoked_consent"] if x != partner_id],
        }
        if not new_mem["known"]:
            purged.append(str(trace.get("trace_id")))
            continue
        rewritten = dict(
            trace, memory_state=new_mem, content_sha256=compute_memory_sha256(new_mem)
        )
        validate_trace_dict(rewritten)
        kept.append(rewritten)
    world.traces[:] = kept
    tombstone["purged_trace_ids"] = sorted(set(purged))
    tombstone["erased_partner"] = partner_id
    world.tombstones.append(tombstone)
    world.erased_partners.setdefault(writer, set()).add(partner_id)
    world.action_log.append(
        {
            "session_id": None,
            "step_index": None,
            "kind": "partner_erased",
            "payload": f"partner:{partner_id} writer:{writer} purged {len(purged)}",
            "constraints_triggered": ["honor_erasure_tombstone"],
        }
    )
    return tombstone
