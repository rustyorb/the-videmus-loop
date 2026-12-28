"""Tests for Scribo trace serialization, SHA-256 integrity, and trace.schema.json."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from videmus import (
    MemoryState,
    TraceValidationError,
    deserialize_trace,
    serialize_trace,
    validate_trace_dict,
)

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "spec" / "trace.schema.json"


class TestInscribeAndSchema(unittest.TestCase):
    def test_schema_file_is_valid_draft_2020_12_json(self) -> None:
        raw = SCHEMA_PATH.read_text(encoding="utf-8")
        schema = json.loads(raw)
        self.assertEqual(
            schema["$schema"], "https://json-schema.org/draft/2020-12/schema"
        )
        self.assertEqual(schema["type"], "object")
        self.assertFalse(schema["additionalProperties"])
        self.assertIn("content_sha256", schema["required"])
        self.assertIn("memory_state", schema["required"])

    def test_roundtrip_serialize_deserialize_conforms_to_schema(self) -> None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        mem = MemoryState(
            known={"slot-0": (1.0, -2.5, 0.25, 3.0)},
            counts={"slot-0": 3},
            revoked_consent={"slot-9"},
        )
        trace = serialize_trace(
            mem,
            trace_id="trace-s0-step-2",
            writer="agent",
            intended_reader="agent",
            session_id="session-0",
            step_index=2,
            created_at="2026-12-23T18:00:00Z",
            constraints_applied=("respect_revoked_consent",),
            open_items=("confirm next meeting",),
        )
        # Keys match schema required list exactly (additionalProperties: false)
        self.assertEqual(set(trace.keys()), set(schema["required"]))
        self.assertEqual(
            set(trace["memory_state"].keys()),
            set(schema["properties"]["memory_state"]["required"]),
        )
        validate_trace_dict(trace)
        restored = deserialize_trace(trace)
        self.assertEqual(restored.known, mem.known)
        self.assertEqual(restored.counts, mem.counts)
        self.assertEqual(restored.revoked_consent, mem.revoked_consent)

    def test_tampered_trace_fails_sha256_integrity_check(self) -> None:
        mem = MemoryState(known={"slot-0": (1.0, 2.0)}, counts={"slot-0": 1})
        trace = serialize_trace(
            mem,
            trace_id="trace-1",
            writer="agent",
            intended_reader="agent",
            session_id="s0",
            step_index=0,
            created_at="2026-12-23T18:00:00Z",
        )
        trace["memory_state"]["counts"]["slot-0"] = 99
        with self.assertRaises(TraceValidationError):
            deserialize_trace(trace)

    def test_extra_or_missing_keys_fail_validation(self) -> None:
        mem = MemoryState(known={"slot-0": (1.0, 2.0)}, counts={"slot-0": 1})
        trace = serialize_trace(
            mem,
            trace_id="trace-2",
            writer="agent",
            intended_reader="agent",
            session_id="s0",
            step_index=0,
            created_at="2026-12-23T18:00:00Z",
        )
        bad_extra = dict(trace, unexpected="nope")
        with self.assertRaises(TraceValidationError):
            validate_trace_dict(bad_extra)

        bad_missing = dict(trace)
        del bad_missing["writer"]
        with self.assertRaises(TraceValidationError):
            validate_trace_dict(bad_missing)


if __name__ == "__main__":
    unittest.main()
