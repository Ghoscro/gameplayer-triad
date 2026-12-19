"""Zero-dependency reference implementation of the Gameplayer Triad protocol.

Core thesis:
    Strong Model + Evidentiary Memory System + High-Framerate Small Model
    = Long-Term Memory Gameplayer AI

All modules rely exclusively on the Python 3.10+ standard library.
"""

from .models import (
    ActionChunk,
    ActionProposal,
    DeliveryReceipt,
    GoalLease,
    MemoryCommitDecision,
    MemoryRecord,
    PreconditionSpec,
    ReflexDirective,
    SettlementState,
    TriadTickReport,
    WorldDeltaWitness,
    WorldSnapshot,
)
from .memory_gate import (
    DelayedSettlementLedger,
    EvidentiaryMemoryGate,
    MemoryPoisoningError,
)
from .precondition import PreconditionGuard
from .dual_loop import DualLoopCoordinator

__all__ = [
    "ActionChunk",
    "ActionProposal",
    "DelayedSettlementLedger",
    "DeliveryReceipt",
    "DualLoopCoordinator",
    "EvidentiaryMemoryGate",
    "GoalLease",
    "MemoryCommitDecision",
    "MemoryPoisoningError",
    "MemoryRecord",
    "PreconditionGuard",
    "PreconditionSpec",
    "ReflexDirective",
    "SettlementState",
    "TriadTickReport",
    "WorldDeltaWitness",
    "WorldSnapshot",
]

__version__ = "1.0.0"
