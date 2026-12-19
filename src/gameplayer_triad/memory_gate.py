"""Three-State Evidentiary Memory Gate and Delayed-Settlement Anti-Poisoning Ledger.

Addresses three failure modes observed across the 26,597-step survival campaign:
1. Hallucinated completion when proposed/delivered actions produce zero world delta
   (e.g., 3 ground sword swings missing the Ender Dragon; 10/16 contact-interrupted rushes).
2. Unobservable dark-frame interactions before illumination threshold (>= 24/255 luminance
   across >= 85% central patch, calibrated from step 23,063: 82.08% -> 96.98%).
3. Delayed stochastic settlement & save-reload phantom double-counting
   (calibrated from 207 piglin gold barters with 10 delayed settlements such as 23,161 -> 23,164,
   and 105 campaign save reloads).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .models import (
    ActionProposal,
    DeliveryReceipt,
    GoalLease,
    MemoryCommitDecision,
    MemoryRecord,
    SettlementState,
    WorldDeltaWitness,
    WorldSnapshot,
)


class MemoryPoisoningError(ValueError):
    """Raised when strict mode catches an attempt to bypass evidentiary verification."""


@dataclass
class _PendingSettlement:
    ticket_id: str
    origin_tick: int
    expires_at_tick: int
    save_epoch: int
    lease_id: str
    cost_item: str
    cost_deducted: int
    reward_item: str


class DelayedSettlementLedger:
    """Tracks paid-but-unsettled interactions and purges rolled-back epochs."""

    def __init__(self) -> None:
        self._pending: Dict[str, _PendingSettlement] = {}
        self._seq: int = 0

    @property
    def pending_count(self) -> int:
        return len(self._pending)

    def has_open_settlement_for_lease(self, lease_id: str, save_epoch: int) -> bool:
        return any(
            p.lease_id == lease_id and p.save_epoch == save_epoch
            for p in self._pending.values()
        )

    def open_ticket(
        self,
        *,
        origin_tick: int,
        horizon_ticks: int,
        save_epoch: int,
        lease_id: str,
        cost_item: str,
        cost_deducted: int,
        reward_item: str,
    ) -> str:
        self._seq += 1
        tid = f"stl-{save_epoch}-{origin_tick}-{self._seq}"
        self._pending[tid] = _PendingSettlement(
            ticket_id=tid,
            origin_tick=origin_tick,
            expires_at_tick=origin_tick + max(1, horizon_ticks),
            save_epoch=save_epoch,
            lease_id=lease_id,
            cost_item=cost_item,
            cost_deducted=cost_deducted,
            reward_item=reward_item,
        )
        return tid

    def invalidate_other_epochs(self, active_epoch: int) -> int:
        stale = [k for k, v in self._pending.items() if v.save_epoch != active_epoch]
        for k in stale:
            del self._pending[k]
        return len(stale)

    def reconcile(
        self,
        before: WorldSnapshot,
        after: WorldSnapshot,
        min_luminance_ratio: float = 0.0,
    ) -> List[MemoryCommitDecision]:
        """Settle open tickets if reward items arrive within their active epoch, visibility, and horizon."""
        decisions: List[MemoryCommitDecision] = []
        if before.save_epoch != after.save_epoch:
            self.invalidate_other_epochs(after.save_epoch)
            return decisions

        if after.luminance_ratio < min_luminance_ratio:
            return decisions

        for tid in list(self._pending.keys()):
            ticket = self._pending[tid]
            if ticket.save_epoch != after.save_epoch:
                del self._pending[tid]
                decisions.append(
                    MemoryCommitDecision(
                        state=SettlementState.REJECTED_RELOAD_EPOCH_MISMATCH,
                        committed=False,
                        reason=f"Purged ticket {tid} from rolled-back save epoch {ticket.save_epoch}",
                        pending_ticket_id=tid,
                    )
                )
                continue

            gained = int(after.inventory.get(ticket.reward_item, 0)) - int(
                before.inventory.get(ticket.reward_item, 0)
            )
            if gained > 0 and after.tick <= ticket.expires_at_tick:
                del self._pending[tid]
                rec = MemoryRecord(
                    record_id=f"mem-{after.save_epoch}-{after.tick}-{tid}",
                    tick_committed=after.tick,
                    origin_tick=ticket.origin_tick,
                    save_epoch=after.save_epoch,
                    lease_id=ticket.lease_id,
                    delta_kind="delayed_inventory_settlement",
                    summary=(
                        f"Settled {gained}x {ticket.reward_item} at tick {after.tick} "
                        f"for {ticket.cost_deducted}x {ticket.cost_item} paid at tick {ticket.origin_tick}"
                    ),
                    metrics={
                        "gained": float(gained),
                        "cost_deducted": float(ticket.cost_deducted),
                        "settlement_lag_ticks": float(after.tick - ticket.origin_tick),
                    },
                )
                decisions.append(
                    MemoryCommitDecision(
                        state=SettlementState.VERIFIED_COMMITTED,
                        committed=True,
                        reason="Delayed settlement verified by inventory delta within active save epoch",
                        record=rec,
                        pending_ticket_id=tid,
                    )
                )
            elif after.tick > ticket.expires_at_tick:
                del self._pending[tid]
                decisions.append(
                    MemoryCommitDecision(
                        state=SettlementState.EXPIRED_UNSETTLED,
                        committed=False,
                        reason=f"Ticket {tid} expired at tick {after.tick} without {ticket.reward_item} gain",
                        pending_ticket_id=tid,
                    )
                )
        return decisions


class EvidentiaryMemoryGate:
    """Enforces the separation between Proposed Action, Delivered Input, and World State Delta."""

    def __init__(self, min_translation_blocks: float = 0.12) -> None:
        self.min_translation_blocks = min_translation_blocks
        self.settlements = DelayedSettlementLedger()
        self._records: List[MemoryRecord] = []
        self._active_epoch: Optional[int] = None

    @property
    def active_epoch(self) -> Optional[int]:
        return self._active_epoch

    @property
    def records(self) -> List[MemoryRecord]:
        return [r for r in self._records if self._active_epoch is None or r.save_epoch == self._active_epoch]

    def all_records_including_rolled_back(self) -> List[MemoryRecord]:
        return list(self._records)

    def switch_save_epoch(self, new_epoch: int) -> int:
        """Activate a save-reload epoch so rolled-back branch loot is never double-counted."""
        self._active_epoch = new_epoch
        return self.settlements.invalidate_other_epochs(new_epoch)

    def record_survival_reflex(
        self,
        *,
        lease_id: str,
        receipt: DeliveryReceipt,
        witness: WorldDeltaWitness,
    ) -> MemoryCommitDecision:
        """Audit and record a preemptive survival reflex transition consistently across epochs."""
        if witness.before.save_epoch != witness.after.save_epoch:
            self.switch_save_epoch(witness.after.save_epoch)
            return MemoryCommitDecision(
                state=SettlementState.REJECTED_RELOAD_EPOCH_MISMATCH,
                committed=False,
                reason="Save-reload epoch boundary crossed during survival reflex",
            )
        if self._active_epoch != witness.after.save_epoch:
            self.switch_save_epoch(witness.after.save_epoch)
        if not receipt.delivered or not receipt.foreground_verified or receipt.delivered_slices <= 0:
            return MemoryCommitDecision(
                state=SettlementState.REJECTED_UNDELIVERED,
                committed=False,
                reason="Survival reflex input not delivered to active foreground window",
            )
        for dec in self.settlements.reconcile(witness.before, witness.after):
            if dec.committed and dec.record is not None:
                self._records.append(dec.record)

        recovered = (witness.after.hp > witness.before.hp) or (
            witness.after.threat_level < witness.before.threat_level and witness.displacement >= self.min_translation_blocks
        )
        if not recovered:
            return MemoryCommitDecision(
                state=SettlementState.REJECTED_NO_WORLD_DELTA,
                committed=False,
                reason="Survival reflex executed without verified HP recovery or hazard escape delta",
            )
        rec = MemoryRecord(
            record_id=f"mem-{witness.after.save_epoch}-{witness.after.tick}-{len(self._records) + 1}",
            tick_committed=witness.after.tick,
            origin_tick=witness.before.tick,
            save_epoch=witness.after.save_epoch,
            lease_id=lease_id,
            delta_kind="survival_reflex",
            summary="Verified preemptive survival reflex recovery/evasion",
            metrics={"hp_delta": float(witness.hp_delta), "displacement": witness.displacement},
        )
        self._records.append(rec)
        return MemoryCommitDecision(
            state=SettlementState.VERIFIED_COMMITTED,
            committed=True,
            reason="Preemptive survival reflex verified by HP/threat world delta",
            record=rec,
        )

    def evaluate_and_commit(
        self,
        lease: GoalLease,
        proposal: ActionProposal,
        receipt: DeliveryReceipt,
        witness: WorldDeltaWitness,
    ) -> MemoryCommitDecision:
        # Gate 0: Epoch consistency across lease, proposal, before, and after snapshots
        if (
            proposal.save_epoch != witness.before.save_epoch
            or witness.before.save_epoch != witness.after.save_epoch
            or lease.save_epoch != witness.after.save_epoch
        ):
            self.switch_save_epoch(witness.after.save_epoch)
            return MemoryCommitDecision(
                state=SettlementState.REJECTED_RELOAD_EPOCH_MISMATCH,
                committed=False,
                reason="Save-reload epoch boundary crossed; rejecting cross-epoch transition",
            )

        # Ensure active working-set epoch tracks new post-reload leases cleanly (Rule M1)
        if self._active_epoch != witness.after.save_epoch:
            self.switch_save_epoch(witness.after.save_epoch)

        # Gate 1: OS/Window input delivery verification
        if not receipt.delivered or not receipt.foreground_verified or receipt.delivered_slices <= 0:
            return MemoryCommitDecision(
                state=SettlementState.REJECTED_UNDELIVERED,
                committed=False,
                reason="Action was proposed by model but not delivered to active game window",
            )

        # Gate 2: Perceptual illumination gate (calibrated from Nether torch step 23,063)
        if (
            lease.expected_delta_kind != "illumination_restore"
            and witness.before.luminance_ratio < lease.min_luminance_ratio
        ):
            return MemoryCommitDecision(
                state=SettlementState.REJECTED_DARK_FRAME,
                committed=False,
                reason=(
                    f"Frame luminance {witness.before.luminance_ratio:.4f} below evidentiary threshold "
                    f"{lease.min_luminance_ratio:.4f}; require illumination before interaction commit"
                ),
            )

        # Reconcile open delayed settlements only AFTER Gates 0, 1, and 2 hold
        settled = self.settlements.reconcile(
            witness.before, witness.after, min_luminance_ratio=lease.min_luminance_ratio
        )
        for dec in settled:
            if dec.committed and dec.record is not None:
                self._records.append(dec.record)

        # Gate 3: World-state delta verification by expected_delta_kind
        kind = lease.expected_delta_kind

        if kind == "translation":
            dist = witness.displacement
            if dist < self.min_translation_blocks:
                return MemoryCommitDecision(
                    state=SettlementState.REJECTED_NO_WORLD_DELTA,
                    committed=False,
                    reason=(
                        f"Displacement {dist:.4f} below minimum translation threshold "
                        f"{self.min_translation_blocks:.4f} (camera-only or blocked step)"
                    ),
                )
            return self._commit(
                witness=witness,
                lease=lease,
                summary=f"Verified forward translation of {dist:.3f} units",
                metrics={"displacement": dist},
            )

        if kind == "entity_hit":
            if "entity_damaged" not in witness.after.events and "boss_defeated" not in witness.after.events:
                return MemoryCommitDecision(
                    state=SettlementState.REJECTED_NO_WORLD_DELTA,
                    committed=False,
                    reason="Melee/ranged attack delivered without verified entity damage event (whiffed swing)",
                )
            return self._commit(
                witness=witness,
                lease=lease,
                summary="Verified combat hit against target entity",
                metrics={"interrupted": 1.0 if receipt.interrupted_by_contact else 0.0},
            )

        if kind == "node_place":
            if "node_placed" not in witness.after.events:
                return MemoryCommitDecision(
                    state=SettlementState.REJECTED_NO_WORLD_DELTA,
                    committed=False,
                    reason="Placement input delivered without verified node_placed event",
                )
            return self._commit(
                witness=witness,
                lease=lease,
                summary="Verified world block placement",
                metrics={
                    "luminance_before": witness.before.luminance_ratio,
                    "luminance_after": witness.after.luminance_ratio,
                },
            )

        if kind == "illumination_restore":
            placed = "node_placed" in witness.after.events or (
                witness.after.luminance_ratio - witness.before.luminance_ratio >= 0.08
            )
            if not placed:
                return MemoryCommitDecision(
                    state=SettlementState.REJECTED_NO_WORLD_DELTA,
                    committed=False,
                    reason="Illumination input delivered without light placement event or >=8% luminance jump",
                )
            return self._commit(
                witness=witness,
                lease=lease,
                summary="Verified illumination restoration",
                metrics={
                    "luminance_before": witness.before.luminance_ratio,
                    "luminance_after": witness.after.luminance_ratio,
                },
            )

        if kind == "inventory_gain":
            for dec in settled:
                if dec.committed:
                    return dec
            reward_item = proposal.reward_item or lease.stop_inventory_item or ""
            gained = witness.inventory_delta(reward_item) if reward_item else 0
            if gained > 0:
                return self._commit(
                    witness=witness,
                    lease=lease,
                    summary=f"Verified immediate gain of {gained}x {reward_item}",
                    metrics={"gained": float(gained)},
                )
            if proposal.cost_item and lease.settlement_horizon_ticks > 0:
                paid = -witness.inventory_delta(proposal.cost_item)
                if paid > 0:
                    tid = self.settlements.open_ticket(
                        origin_tick=witness.before.tick,
                        horizon_ticks=lease.settlement_horizon_ticks,
                        save_epoch=witness.after.save_epoch,
                        lease_id=lease.lease_id,
                        cost_item=proposal.cost_item,
                        cost_deducted=paid,
                        reward_item=reward_item,
                    )
                    return MemoryCommitDecision(
                        state=SettlementState.PENDING_DELAYED_SETTLEMENT,
                        committed=False,
                        reason=f"Deducted {paid}x {proposal.cost_item}; awaiting delayed settlement ({tid})",
                        pending_ticket_id=tid,
                    )
            return MemoryCommitDecision(
                state=SettlementState.REJECTED_NO_WORLD_DELTA,
                committed=False,
                reason=f"No verified gain of {reward_item or 'target item'} observed",
            )

        return MemoryCommitDecision(
            state=SettlementState.REJECTED_NO_WORLD_DELTA,
            committed=False,
            reason=f"Unrecognized delta kind: {kind}",
        )

    def _commit(
        self,
        *,
        witness: WorldDeltaWitness,
        lease: GoalLease,
        summary: str,
        metrics: Dict[str, float],
    ) -> MemoryCommitDecision:
        rec = MemoryRecord(
            record_id=f"mem-{witness.after.save_epoch}-{witness.after.tick}-{len(self._records) + 1}",
            tick_committed=witness.after.tick,
            origin_tick=witness.before.tick,
            save_epoch=witness.after.save_epoch,
            lease_id=lease.lease_id,
            delta_kind=lease.expected_delta_kind,
            summary=summary,
            metrics=metrics,
        )
        self._records.append(rec)
        return MemoryCommitDecision(
            state=SettlementState.VERIFIED_COMMITTED,
            committed=True,
            reason="Verified world-state delta matches goal lease contract",
            record=rec,
        )
