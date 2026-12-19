"""Core data contracts for the Gameplayer Triad asynchronous dual-loop architecture."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Mapping, Optional, Tuple


class SettlementState(str, Enum):
    """Lifecycle of an evidentiary transition before long-term memory commit."""

    VERIFIED_COMMITTED = "verified_committed"
    REJECTED_UNDELIVERED = "rejected_undelivered"
    REJECTED_DARK_FRAME = "rejected_dark_frame"
    REJECTED_NO_WORLD_DELTA = "rejected_no_world_delta"
    REJECTED_RELOAD_EPOCH_MISMATCH = "rejected_reload_epoch_mismatch"
    PENDING_DELAYED_SETTLEMENT = "pending_delayed_settlement"
    EXPIRED_UNSETTLED = "expired_unsettled"


class ReflexDirective(str, Enum):
    """Control mode selected by the high-framerate loop on every motor tick."""

    FOLLOW_GOAL_LEASE = "follow_goal_lease"
    PREEMPTIVE_SURVIVAL_REFLEX = "preemptive_survival_reflex"
    HOLD_SAFE_HEARTBEAT = "hold_safe_heartbeat"
    AWAIT_DELAYED_SETTLEMENT = "await_delayed_settlement"
    PRECONDITION_ACTION_OVERRIDE = "precondition_action_override"


@dataclass(frozen=True)
class GoalLease:
    """Asynchronous strategic subgoal issued by the strong slow-loop planner."""

    lease_id: str
    goal_text: str
    issued_at_tick: int
    expires_at_tick: int
    save_epoch: int
    expected_delta_kind: str  # e.g. "translation", "inventory_gain", "entity_hit", "node_place"
    min_luminance_ratio: float = 0.85
    settlement_horizon_ticks: int = 0
    stop_inventory_item: Optional[str] = None
    stop_inventory_target: Optional[int] = None

    def is_active(self, tick: int, current_epoch: int) -> bool:
        return self.save_epoch == current_epoch and self.issued_at_tick <= tick <= self.expires_at_tick


@dataclass(frozen=True)
class ActionChunk:
    """Continuous key-mouse time-slice chunk emitted by the high-framerate small model."""

    slices: Tuple[str, ...]
    aim_dyaw_deg: float = 0.0
    aim_dpitch_deg: float = 0.0
    slice_ms: int = 33


@dataclass(frozen=True)
class ActionProposal:
    """ Stage 1 of the three-state evidentiary split: model-proposed motor output."""

    tick: int
    lease_id: str
    save_epoch: int
    intent_kind: str
    chunk: ActionChunk
    cost_item: Optional[str] = None
    cost_amount: int = 0
    reward_item: Optional[str] = None


@dataclass(frozen=True)
class DeliveryReceipt:
    """Stage 2 of the three-state evidentiary split: OS/window driver delivery confirmation."""

    tick: int
    delivered: bool
    foreground_verified: bool
    interrupted_by_contact: bool = False
    delivered_slices: int = 0


@dataclass(frozen=True)
class WorldSnapshot:
    """Observable world telemetry captured before and after an action chunk."""

    tick: int
    save_epoch: int
    hp: int
    max_hp: int
    position: Tuple[float, float, float]
    luminance_ratio: float
    inventory: Mapping[str, int] = field(default_factory=dict)
    events: Tuple[str, ...] = field(default_factory=tuple)
    threat_level: float = 0.0


@dataclass(frozen=True)
class WorldDeltaWitness:
    """Stage 3 of the three-state evidentiary split: verified environment delta."""

    before: WorldSnapshot
    after: WorldSnapshot

    @property
    def displacement(self) -> float:
        dx = self.after.position[0] - self.before.position[0]
        dy = self.after.position[1] - self.before.position[1]
        dz = self.after.position[2] - self.before.position[2]
        return (dx * dx + dy * dy + dz * dz) ** 0.5

    @property
    def hp_delta(self) -> int:
        return self.after.hp - self.before.hp

    def inventory_delta(self, item: str) -> int:
        return int(self.after.inventory.get(item, 0)) - int(self.before.inventory.get(item, 0))


@dataclass(frozen=True)
class MemoryRecord:
    """Provenance-tagged episodic/procedural record admitted into long-term memory."""

    record_id: str
    tick_committed: int
    origin_tick: int
    save_epoch: int
    lease_id: str
    delta_kind: str
    summary: str
    metrics: Dict[str, float]


@dataclass(frozen=True)
class MemoryCommitDecision:
    """Deterministic outcome of the Evidentiary Memory Gate."""

    state: SettlementState
    committed: bool
    reason: str
    record: Optional[MemoryRecord] = None
    pending_ticket_id: Optional[str] = None


@dataclass(frozen=True)
class PreconditionSpec:
    """Task precondition guard preventing blind exploration when crafting/interaction inputs suffice."""

    task_id: str
    required_items: Mapping[str, int]
    required_action_tag: str
    forbidden_action_tags: Tuple[str, ...] = ("explore",)


@dataclass(frozen=True)
class TriadTickReport:
    """Per-tick execution report emitted by the asynchronous dual-loop coordinator."""

    tick: int
    directive: ReflexDirective
    active_lease_id: Optional[str]
    executed_slices: Tuple[str, ...]
    memory_decision: MemoryCommitDecision
    lease_completed: bool = False
