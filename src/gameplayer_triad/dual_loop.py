"""Asynchronous Dual-Loop Coordinator coupling Strong Planner, Memory Gate, and Fast Motor Policy.

Eliminates the synchronous turn-stop bottleneck (where motor control freezes whenever the
strong reasoning model pauses or times out) by running the fast motor policy continuously
against a non-blocking GoalLease mailbox with preemptive survival reflex interrupts.
"""

from __future__ import annotations

from typing import Callable, Optional

from .memory_gate import EvidentiaryMemoryGate
from .models import (
    ActionChunk,
    ActionProposal,
    DeliveryReceipt,
    GoalLease,
    MemoryCommitDecision,
    ReflexDirective,
    SettlementState,
    TriadTickReport,
    WorldDeltaWitness,
    WorldSnapshot,
)
from .precondition import PreconditionGuard


FastPolicyFn = Callable[[WorldSnapshot, GoalLease], ActionProposal]
SurvivalReflexFn = Callable[[WorldSnapshot], ActionChunk]


class DualLoopCoordinator:
    """Couples slow strong-model GoalLeases with persistent high-framerate motor execution."""

    def __init__(
        self,
        *,
        memory_gate: EvidentiaryMemoryGate,
        fast_policy: FastPolicyFn,
        survival_reflex: Optional[SurvivalReflexFn] = None,
        precondition_guard: Optional[PreconditionGuard] = None,
        precondition_chunk: Optional[ActionChunk] = None,
        critical_hp_ratio: float = 0.45,
        critical_threat_threshold: float = 0.80,
    ) -> None:
        self.memory_gate = memory_gate
        self.fast_policy = fast_policy
        self.survival_reflex = survival_reflex or (
            lambda _snap: ActionChunk(slices=("JUMP_STRAFE", "CONSUME_HEAL"))
        )
        self.precondition_guard = precondition_guard
        self.precondition_chunk = precondition_chunk or ActionChunk(slices=("INTERACT", "CRAFT_TARGET"))
        self.critical_hp_ratio = critical_hp_ratio
        self.critical_threat_threshold = critical_threat_threshold
        self._active_lease: Optional[GoalLease] = None

    @property
    def active_lease(self) -> Optional[GoalLease]:
        return self._active_lease

    def publish_goal_lease(self, lease: GoalLease) -> None:
        """Non-blocking mailbox update from the strong planner."""
        self._active_lease = lease

    def _needs_survival_reflex(self, snapshot: WorldSnapshot) -> bool:
        hp_ratio = snapshot.hp / max(1, snapshot.max_hp)
        return hp_ratio <= self.critical_hp_ratio or snapshot.threat_level >= self.critical_threat_threshold

    def _lease_stop_met(self, lease: GoalLease, snapshot: WorldSnapshot) -> bool:
        if lease.stop_inventory_item and lease.stop_inventory_target is not None:
            current = int(snapshot.inventory.get(lease.stop_inventory_item, 0))
            if current >= lease.stop_inventory_target:
                return True
        return False

    def step(
        self,
        *,
        before: WorldSnapshot,
        deliver_fn: Callable[[ActionChunk], tuple[DeliveryReceipt, WorldSnapshot]],
    ) -> TriadTickReport:
        """Execute one non-blocking motor tick even if the strong planner is mid-thought."""
        tick = before.tick

        # Priority 1: Preemptive survival reflex (e.g. Dragon's Breath -11 HP cloud escape)
        if self._needs_survival_reflex(before):
            reflex_chunk = self.survival_reflex(before)
            receipt, after = deliver_fn(reflex_chunk)
            lease_id = self._active_lease.lease_id if self._active_lease else "reflex-unleased"
            decision = self.memory_gate.record_survival_reflex(
                lease_id=lease_id,
                receipt=receipt,
                witness=WorldDeltaWitness(before=before, after=after),
            )
            return TriadTickReport(
                tick=tick,
                directive=ReflexDirective.PREEMPTIVE_SURVIVAL_REFLEX,
                active_lease_id=self._active_lease.lease_id if self._active_lease else None,
                executed_slices=reflex_chunk.slices,
                memory_decision=decision,
                lease_completed=False,
            )

        # Priority 2: Check active GoalLease validity (never freeze motor heartbeat if planner lags!)
        lease = self._active_lease
        if lease is None or not lease.is_active(tick, before.save_epoch):
            heartbeat_chunk = ActionChunk(slices=("HOLD_GUARD", "SCAN_HORIZON"))
            receipt, after = deliver_fn(heartbeat_chunk)
            if self.memory_gate.active_epoch != after.save_epoch:
                self.memory_gate.switch_save_epoch(after.save_epoch)
            elif receipt.delivered and receipt.foreground_verified and receipt.delivered_slices > 0:
                for dec in self.memory_gate.settlements.reconcile(before, after):
                    if dec.committed and dec.record is not None:
                        self.memory_gate._records.append(dec.record)
            return TriadTickReport(
                tick=tick,
                directive=ReflexDirective.HOLD_SAFE_HEARTBEAT,
                active_lease_id=None,
                executed_slices=heartbeat_chunk.slices,
                memory_decision=MemoryCommitDecision(
                    state=SettlementState.REJECTED_NO_WORLD_DELTA,
                    committed=False,
                    reason="Strong planner lease expired or superseded by save reload; fast loop maintained safe heartbeat",
                ),
                lease_completed=False,
            )

        # Priority 3: Payment double-spend lock while awaiting delayed barter settlement
        if (
            lease.expected_delta_kind == "inventory_gain"
            and lease.settlement_horizon_ticks > 0
            and self.memory_gate.settlements.has_open_settlement_for_lease(lease.lease_id, before.save_epoch)
        ):
            wait_chunk = ActionChunk(slices=("HOLD_COUNTER", "COLLECT_DROP"))
            receipt, after = deliver_fn(wait_chunk)
            proposal = ActionProposal(
                tick=tick,
                lease_id=lease.lease_id,
                save_epoch=before.save_epoch,
                intent_kind="await_settlement",
                chunk=wait_chunk,
                reward_item=lease.stop_inventory_item,
            )
            decision = self.memory_gate.evaluate_and_commit(
                lease=lease,
                proposal=proposal,
                receipt=receipt,
                witness=WorldDeltaWitness(before=before, after=after),
            )
            done = self._lease_stop_met(lease, after)
            return TriadTickReport(
                tick=tick,
                directive=ReflexDirective.AWAIT_DELAYED_SETTLEMENT,
                active_lease_id=lease.lease_id,
                executed_slices=wait_chunk.slices,
                memory_decision=decision,
                lease_completed=done,
            )

        # Priority 4: Normal fast-model execution with optional precondition guard
        proposal = self.fast_policy(before, lease)
        directive = ReflexDirective.FOLLOW_GOAL_LEASE
        if self.precondition_guard is not None:
            proposal, overridden = self.precondition_guard.filter_proposal(
                proposal, before.inventory, self.precondition_chunk
            )
            if overridden:
                directive = ReflexDirective.PRECONDITION_ACTION_OVERRIDE

        receipt, after = deliver_fn(proposal.chunk)
        decision = self.memory_gate.evaluate_and_commit(
            lease=lease,
            proposal=proposal,
            receipt=receipt,
            witness=WorldDeltaWitness(before=before, after=after),
        )
        done = self._lease_stop_met(lease, after)
        return TriadTickReport(
            tick=tick,
            directive=directive,
            active_lease_id=lease.lease_id,
            executed_slices=proposal.chunk.slices,
            memory_decision=decision,
            lease_completed=done,
        )
