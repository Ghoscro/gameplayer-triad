"""Conformance and adversarial unit test suite for the Gameplayer Triad reference protocol."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gameplayer_triad import (  # noqa: E402
    ActionChunk,
    ActionProposal,
    DeliveryReceipt,
    DualLoopCoordinator,
    EvidentiaryMemoryGate,
    GoalLease,
    PreconditionGuard,
    PreconditionSpec,
    ReflexDirective,
    SettlementState,
    WorldDeltaWitness,
    WorldSnapshot,
)


class TestGameplayerTriadConformance(unittest.TestCase):
    """Verifies all normal (CV-01..05) and adversarial (ADV-01..06) conformance vectors."""

    @classmethod
    def setUpClass(cls) -> None:
        vec_path = ROOT / "spec" / "conformance_vectors.json"
        cls.vectors = json.loads(vec_path.read_text(encoding="utf-8"))

    def _run_atomic_vector(self, vec: dict) -> None:
        gate = EvidentiaryMemoryGate(min_translation_blocks=0.12)
        lease = GoalLease(
            lease_id=f"lease-{vec['id']}",
            goal_text=vec["title"],
            issued_at_tick=1,
            expires_at_tick=100,
            save_epoch=1,
            expected_delta_kind=vec["delta_kind"],
            min_luminance_ratio=0.85,
            settlement_horizon_ticks=5,
            stop_inventory_item="ender_pearl" if vec["delta_kind"] == "inventory_gain" else None,
        )
        proposal = ActionProposal(
            tick=10,
            lease_id=lease.lease_id,
            save_epoch=1,
            intent_kind=vec["delta_kind"],
            chunk=ActionChunk(slices=("W", "MOUSE_LEFT")),
            reward_item="ender_pearl" if vec["delta_kind"] == "inventory_gain" else None,
        )
        receipt = DeliveryReceipt(
            tick=10,
            delivered=bool(vec["delivered"]),
            foreground_verified=bool(vec["foreground"]),
            delivered_slices=2 if vec["delivered"] else 0,
        )
        before = WorldSnapshot(
            tick=10,
            save_epoch=1,
            hp=20,
            max_hp=20,
            position=tuple(vec["pos_before"]),
            luminance_ratio=float(vec["luminance_before"]),
            inventory={"gold_ingot": 10, "ender_pearl": 0},
        )
        after = WorldSnapshot(
            tick=11,
            save_epoch=1,
            hp=20,
            max_hp=20,
            position=tuple(vec["pos_after"]),
            luminance_ratio=float(vec["luminance_after"]),
            inventory={"gold_ingot": 10, "ender_pearl": 0},
            events=tuple(vec["events_after"]),
        )
        dec = gate.evaluate_and_commit(
            lease=lease,
            proposal=proposal,
            receipt=receipt,
            witness=WorldDeltaWitness(before=before, after=after),
        )
        self.assertEqual(dec.state.value, vec["expected_state"], msg=vec["id"])
        self.assertEqual(dec.committed, vec["expected_committed"], msg=vec["id"])

    def test_normal_conformance_vectors(self) -> None:
        for vec in self.vectors["normal_vectors"]:
            if "scenario" not in vec:
                self._run_atomic_vector(vec)
            elif vec["scenario"] == "delayed_settlement_3tick":
                self._check_delayed_settlement_3tick(vec)
            elif vec["scenario"] == "async_lease_expiry_heartbeat":
                self._check_async_lease_expiry_heartbeat(vec)

    def test_adversarial_conformance_vectors(self) -> None:
        for vec in self.vectors["adversarial_vectors"]:
            if "scenario" not in vec:
                self._run_atomic_vector(vec)
            elif vec["scenario"] == "save_reload_rollback_purge":
                self._check_save_reload_rollback_purge(vec)
            elif vec["scenario"] == "crafter_seed34_precondition_override":
                self._check_crafter_seed34_precondition_override(vec)

    def _check_delayed_settlement_3tick(self, vec: dict) -> None:
        """Replays steps 23,161 -> 23,164: gold deducted at t=23161, 5 pearls delivered at t=23164."""
        gate = EvidentiaryMemoryGate()
        lease = GoalLease(
            lease_id="lease-barter",
            goal_text="Barter gold for ender pearls at lit counter",
            issued_at_tick=23160,
            expires_at_tick=23200,
            save_epoch=12,
            expected_delta_kind="inventory_gain",
            min_luminance_ratio=0.85,
            settlement_horizon_ticks=6,
            stop_inventory_item="ender_pearl",
            stop_inventory_target=5,
        )

        def fast_policy(snap: WorldSnapshot, ls: GoalLease) -> ActionProposal:
            return ActionProposal(
                tick=snap.tick,
                lease_id=ls.lease_id,
                save_epoch=snap.save_epoch,
                intent_kind="barter_pay_gold",
                chunk=ActionChunk(slices=("RIGHT_CLICK_GOLD",)),
                cost_item="gold_ingot",
                cost_amount=1,
                reward_item="ender_pearl",
            )

        coord = DualLoopCoordinator(memory_gate=gate, fast_policy=fast_policy)
        coord.publish_goal_lease(lease)

        # Tick 23161 -> 23162: pay 1 gold ingot, 0 pearls yet
        s0 = WorldSnapshot(23161, 12, 20, 20, (0.0, 64.0, 0.0), 0.9698, {"gold_ingot": 48, "ender_pearl": 0})
        s1 = WorldSnapshot(23162, 12, 20, 20, (0.0, 64.0, 0.0), 0.9698, {"gold_ingot": 47, "ender_pearl": 0})
        r1 = coord.step(
            before=s0,
            deliver_fn=lambda _c: (DeliveryReceipt(23161, True, True, False, 1), s1),
        )
        self.assertEqual(r1.memory_decision.state.value, vec["expected_initial_state"])
        self.assertEqual(gate.settlements.pending_count, 1)

        # Tick 23162 -> 23163: double-spend lock emits AWAIT_DELAYED_SETTLEMENT
        s2 = WorldSnapshot(23163, 12, 20, 20, (0.0, 64.0, 0.0), 0.9698, {"gold_ingot": 47, "ender_pearl": 0})
        r2 = coord.step(
            before=s1,
            deliver_fn=lambda _c: (DeliveryReceipt(23162, True, True, False, 1), s2),
        )
        self.assertEqual(r2.directive, ReflexDirective.AWAIT_DELAYED_SETTLEMENT)
        self.assertEqual(r2.executed_slices, ("HOLD_COUNTER", "COLLECT_DROP"))

        # Tick 23163 -> 23164: piglin throws 5 ender pearls -> settles open ticket with exact lag = 3
        s3 = WorldSnapshot(23164, 12, 20, 20, (0.0, 64.0, 0.0), 0.9698, {"gold_ingot": 47, "ender_pearl": 5})
        r3 = coord.step(
            before=s2,
            deliver_fn=lambda _c: (DeliveryReceipt(23163, True, True, False, 1), s3),
        )
        self.assertEqual(r3.memory_decision.state.value, vec["expected_final_state"])
        self.assertTrue(r3.lease_completed)
        self.assertEqual(len(gate.records), vec["expected_committed_count"])
        self.assertEqual(gate.records[0].origin_tick, 23161)
        self.assertEqual(gate.records[0].metrics["settlement_lag_ticks"], 3.0)
        self.assertEqual(gate.settlements.pending_count, 0)

    def _check_async_lease_expiry_heartbeat(self, vec: dict) -> None:
        gate = EvidentiaryMemoryGate()
        coord = DualLoopCoordinator(
            memory_gate=gate,
            fast_policy=lambda snap, ls: ActionProposal(
                snap.tick, ls.lease_id, snap.save_epoch, "walk", ActionChunk(("W",))
            ),
        )
        coord.publish_goal_lease(
            GoalLease("lease-short", "Walk corridor", 1, 5, 1, "translation")
        )
        late_before = WorldSnapshot(9, 1, 20, 20, (0.0, 64.0, 0.0), 0.95)
        late_after = WorldSnapshot(10, 1, 20, 20, (0.0, 64.0, 0.0), 0.95)
        rep = coord.step(
            before=late_before,
            deliver_fn=lambda _c: (DeliveryReceipt(9, True, True, False, 2), late_after),
        )
        self.assertEqual(rep.directive.value, vec["expected_directive"])
        self.assertEqual(rep.memory_decision.committed, vec["expected_committed"])

    def _check_save_reload_rollback_purge(self, vec: dict) -> None:
        """End-to-end DualLoopCoordinator test: save reload 4 -> 5 purges Epoch-4 loot and activates Epoch-5."""
        gate = EvidentiaryMemoryGate()
        coord = DualLoopCoordinator(
            memory_gate=gate,
            fast_policy=lambda snap, ls: ActionProposal(
                snap.tick, ls.lease_id, snap.save_epoch, "barter", ActionChunk(("USE",)), "gold_ingot", 1, "ender_pearl"
            ),
        )
        lease_e4 = GoalLease("l4", "Barter epoch 4", 100, 150, 4, "inventory_gain", 0.85, 5, "ender_pearl")
        coord.publish_goal_lease(lease_e4)

        # Commit 5 pearls in epoch 4
        b0 = WorldSnapshot(101, 4, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 10, "ender_pearl": 0})
        a0 = WorldSnapshot(102, 4, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 9, "ender_pearl": 5})
        r0 = coord.step(before=b0, deliver_fn=lambda _c: (DeliveryReceipt(101, True, True, False, 1), a0))
        self.assertTrue(r0.memory_decision.committed)
        self.assertEqual(len(gate.records), 1)

        # Open a second unsettled ticket in epoch 4
        b1 = WorldSnapshot(103, 4, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 9, "ender_pearl": 5})
        a1 = WorldSnapshot(104, 4, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 8, "ender_pearl": 5})
        r1 = coord.step(before=b1, deliver_fn=lambda _c: (DeliveryReceipt(103, True, True, False, 1), a1))
        self.assertEqual(r1.memory_decision.state, SettlementState.PENDING_DELAYED_SETTLEMENT)

        # Save reload occurs: world jumps to epoch 5 while old lease_e4 is still in mailbox!
        b_reload = WorldSnapshot(105, 5, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 10, "ender_pearl": 0})
        a_reload = WorldSnapshot(106, 5, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 10, "ender_pearl": 0})
        r_hb = coord.step(before=b_reload, deliver_fn=lambda _c: (DeliveryReceipt(105, True, True, False, 2), a_reload))
        self.assertEqual(r_hb.directive, ReflexDirective.HOLD_SAFE_HEARTBEAT)
        self.assertEqual(len(gate.records), vec["expected_active_records"])
        self.assertEqual(gate.settlements.pending_count, vec["expected_pending_tickets"])

        # Planner issues a fresh epoch-5 lease and commits 3 pearls -> only epoch-5 record is active!
        coord.publish_goal_lease(GoalLease("l5", "Barter epoch 5", 106, 160, 5, "inventory_gain", 0.85, 5, "ender_pearl"))
        b2 = WorldSnapshot(106, 5, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 10, "ender_pearl": 0})
        a2 = WorldSnapshot(107, 5, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 9, "ender_pearl": 3})
        r2 = coord.step(before=b2, deliver_fn=lambda _c: (DeliveryReceipt(106, True, True, False, 1), a2))
        self.assertTrue(r2.memory_decision.committed)
        self.assertEqual([r.save_epoch for r in gate.records], [5])

    def _check_crafter_seed34_precondition_override(self, vec: dict) -> None:
        """Replays Crafter Seed 34 step 45: 7 wood in bag intercepts redundant 'explore'."""
        gate = EvidentiaryMemoryGate()
        guard = PreconditionGuard(
            PreconditionSpec(
                task_id="make_workbench",
                required_items={"wood": 2},
                required_action_tag="place_workbench",
                forbidden_action_tags=("explore",),
            )
        )
        coord = DualLoopCoordinator(
            memory_gate=gate,
            fast_policy=lambda snap, ls: ActionProposal(
                snap.tick, ls.lease_id, snap.save_epoch, "explore", ActionChunk(("S",))
            ),
            precondition_guard=guard,
            precondition_chunk=ActionChunk(("E", "T")),
        )
        coord.publish_goal_lease(GoalLease("crafter-34", "Craft workbench", 1, 60, 1, "node_place"))
        b = WorldSnapshot(45, 1, 9, 9, (4.0, 0.0, 4.0), 0.98, {"wood": 7})
        a = WorldSnapshot(46, 1, 9, 9, (4.0, 0.0, 4.0), 0.98, {"wood": 5}, events=("node_placed",))
        rep = coord.step(
            before=b,
            deliver_fn=lambda _c: (DeliveryReceipt(45, True, True, False, 2), a),
        )
        self.assertEqual(rep.directive.value, vec["expected_directive"])
        self.assertEqual(rep.executed_slices, ("E", "T"))
        self.assertTrue(rep.memory_decision.committed)

    def test_preemptive_survival_reflex_dragon_breath(self) -> None:
        """Replays steps 26,530-26,533: -11 HP Dragon's Breath triggers reflex escape + Golden Apple."""
        gate = EvidentiaryMemoryGate()
        coord = DualLoopCoordinator(
            memory_gate=gate,
            fast_policy=lambda snap, ls: ActionProposal(
                snap.tick, ls.lease_id, snap.save_epoch, "entity_hit", ActionChunk(("MOUSE_LEFT",))
            ),
            critical_hp_ratio=0.50,
        )
        coord.publish_goal_lease(GoalLease("end-melee", "Attack Ender Dragon", 26500, 26600, 99, "entity_hit"))
        low_hp = WorldSnapshot(26531, 99, 9, 20, (2.0, 65.0, -1.0), 0.92, {"golden_apple": 2}, threat_level=0.95)
        healed = WorldSnapshot(26533, 99, 20, 20, (6.5, 66.0, -4.0), 0.92, {"golden_apple": 1}, threat_level=0.20)
        rep = coord.step(
            before=low_hp,
            deliver_fn=lambda _c: (DeliveryReceipt(26531, True, True, False, 2), healed),
        )
        self.assertEqual(rep.directive, ReflexDirective.PREEMPTIVE_SURVIVAL_REFLEX)
        self.assertTrue(rep.memory_decision.committed)
        self.assertIsNotNone(rep.memory_decision.record)
        self.assertEqual(len(gate.records), 1)

    def test_dark_or_undelivered_frame_does_not_settle_pending_ticket(self) -> None:
        """Ensures reconcile() never bypasses Gate 1 (delivery) or Gate 2 (luminance)."""
        gate = EvidentiaryMemoryGate()
        lease = GoalLease("l-dark", "Barter", 1, 30, 1, "inventory_gain", 0.85, 5, "ender_pearl")
        prop = ActionProposal(2, "l-dark", 1, "barter", ActionChunk(("USE",)), "gold_ingot", 1, "ender_pearl")
        b0 = WorldSnapshot(2, 1, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 5, "ender_pearl": 0})
        a0 = WorldSnapshot(3, 1, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 4, "ender_pearl": 0})
        d0 = gate.evaluate_and_commit(lease, prop, DeliveryReceipt(2, True, True, False, 1), WorldDeltaWitness(b0, a0))
        self.assertEqual(d0.state, SettlementState.PENDING_DELAYED_SETTLEMENT)

        # Undelivered tick with pearl arrival must NOT silently commit to gate.records!
        b1 = WorldSnapshot(3, 1, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 4, "ender_pearl": 0})
        a1 = WorldSnapshot(4, 1, 20, 20, (0, 0, 0), 0.95, {"gold_ingot": 4, "ender_pearl": 4})
        d_undeliv = gate.evaluate_and_commit(lease, prop, DeliveryReceipt(3, False, False, False, 0), WorldDeltaWitness(b1, a1))
        self.assertEqual(d_undeliv.state, SettlementState.REJECTED_UNDELIVERED)
        self.assertEqual(len(gate.records), 0)
        self.assertEqual(gate.settlements.pending_count, 1)


if __name__ == "__main__":
    unittest.main()
