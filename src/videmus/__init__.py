"""Zero-dependency reference implementation of The Videmus Loop formal system.

IMPORTANT: This package is a computational reference model of K. Mars's six
dynamical equations (V, C, M, E, U, V_{t+1}) and the optional Scribo trace /
reunion extension. It is a software model, not a reading of any real system
and not a claim of machine consciousness.
"""
from .constraints import ConstraintSet, EthicalConstraint, default_constraints
from .inscribe import (
    SCHEMA_VERSION,
    TraceTombstonedError,
    TraceValidationError,
    compute_memory_sha256,
    delete_traces,
    erase_partner,
    inscribe_trace,
    deserialize_trace,
    serialize_trace,
    validate_trace_dict,
)
from .loop import VidemusLoop
from .memory import ResetMemory, RunningMeanMemory
from .nodes import (
    default_choose,
    default_evolve,
    default_see,
    default_think,
    euclidean_rms_distance,
)
from .types import (
    Action,
    ExogenousInput,
    MemoryState,
    Observation,
    StepResult,
    Thought,
    TraceRecord,
    WorldState,
)

__all__ = [
    "Action",
    "ConstraintSet",
    "EthicalConstraint",
    "ExogenousInput",
    "MemoryState",
    "Observation",
    "ResetMemory",
    "RunningMeanMemory",
    "SCHEMA_VERSION",
    "StepResult",
    "Thought",
    "TraceRecord",
    "TraceTombstonedError",
    "TraceValidationError",
    "VidemusLoop",
    "WorldState",
    "compute_memory_sha256",
    "delete_traces",
    "default_choose",
    "default_constraints",
    "default_evolve",
    "default_see",
    "default_think",
    "deserialize_trace",
    "erase_partner",
    "euclidean_rms_distance",
    "inscribe_trace",
    "serialize_trace",
    "validate_trace_dict",
]
