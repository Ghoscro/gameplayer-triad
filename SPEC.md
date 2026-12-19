# Gameplayer Triad Formal Protocol Specification (`SPEC.md`)

**Version:** `1.0.0`  
**Status:** Reference Specification (verified by `spec/conformance_vectors.json` and `tests/test_triad_protocol.py`)  
**Author:** Wenyu.Yang/Micker  
**License:** CC BY 4.0 (specification text) / MIT (reference engine)

---

## 1. Scope and Architectural Invariant

The **Gameplayer Triad** defines a minimal, language-independent runtime contract for long-horizon 3D gameplay agents composed of three asymmetric modules:

$$\mathcal{A} = \bigl(\Pi_{\text{strong}},\; \mathcal{M}_{\text{gate}},\; \pi_{\text{fast}}\bigr)$$

1. **Strong Slow-Loop Planner ($\Pi_{\text{strong}}$, $0.01\text{--}0.2\text{ Hz}$):** Performs cross-episode causal diagnosis, route planning, resource budgeting, and failure recovery, emitting bounded **Goal Leases** without blocking real-time motor execution.
2. **Evidentiary Memory Gate ($\mathcal{M}_{\text{gate}}$, $0.2\text{--}1.0\text{ Hz}$):** Enforces a strict three-state evidentiary split between *Proposed Action*, *Delivered OS Input*, and *Verified World-State Delta*, admitting long-term episodic and procedural records only upon observable environment confirmation within the active save-reload epoch.
3. **High-Framerate Small Model ($\pi_{\text{fast}}$, $3.0\text{--}5.0\text{ Hz}$ batches / $18\text{--}30\text{ slices/s}$):** Maintains a resident KV/weight context to emit continuous key-mouse time-slice chunks (`ActionChunk`) and preemptive survival reflexes.

---

## 2. Wire Entities

### 2.1 `GoalLease` (Planner $\rightarrow$ Fast Loop & Memory Gate)

| Field | Type | Invariant |
| :--- | :--- | :--- |
| `lease_id` | `string` | Unique identifier within `save_epoch`. |
| `goal_text` | `string` | Grounded subgoal specification with explicit completion condition. |
| `issued_at_tick` | `int` | Monotonic motor tick at lease creation. |
| `expires_at_tick` | `int` | Hard lease TTL (`expires_at_tick >= issued_at_tick`); prevents runaway stale loops. |
| `save_epoch` | `int` | Monotonic world-save generation counter; incremented on every load/rollback. |
| `expected_delta_kind` | `enum` | `"translation"`, `"entity_hit"`, `"node_place"`, `"illumination_restore"`, or `"inventory_gain"`. |
| `min_luminance_ratio` | `float` | Fraction of central pixels meeting visibility floor (`default = 0.85`). |
| `settlement_horizon_ticks` | `int` | Delayed reward window ($W_{\text{settle}} \ge 0$) for stochastic/asynchronous trades. |
| `stop_inventory_item` | `string?` | Optional target item triggering immediate subgoal termination. |
| `stop_inventory_target` | `int?` | Required inventory threshold for `stop_inventory_item`. |

### 2.2 Three-State Evidentiary Split (`ActionProposal` $\neq$ `DeliveryReceipt` $\neq$ `WorldDeltaWitness`)

An implementation **MUST NOT** record a proposed action token string as an accomplished world event. Every motor step is factored into three distinct records:

1. **`ActionProposal` ($a_t^{\text{prop}}$):** The motor chunk emitted by $\pi_{\text{fast}}$ under active `lease_id` and `save_epoch`.
2. **`DeliveryReceipt` ($a_t^{\text{deliv}}$):** Confirmation from the OS/window input driver that target foreground focus held (`foreground_verified == true`) and `delivered_slices > 0`.
3. **`WorldDeltaWitness` ($\Delta s_t = s_{t+1} \ominus s_t$):** Pre-action and post-action `WorldSnapshot` pair measuring Euclidean displacement $\|\Delta \mathbf{p}\|_2$, luminance shift $\Delta L$, health delta $\Delta \text{HP}$, inventory vector delta $\Delta \mathbf{I}$, and discrete engine/HUD events $E_{t+1}$.

---

## 3. State-Machine Rules

### Rule M1 — Save-Epoch Isolation (Anti-Phantom-Loot)
Whenever `save_epoch` changes (due to death recovery, checkpoint rollback, or branch switching), $\mathcal{M}_{\text{gate}}$ **MUST** immediately purge all unsettled `DelayedSettlementLedger` tickets belonging to prior epochs and exclude rolled-back epoch records from the active episodic working set.

### Rule M2 — Perceptual Illumination Gate
If `lease.expected_delta_kind != "illumination_restore"` and `before.luminance_ratio < lease.min_luminance_ratio`, $\mathcal{M}_{\text{gate}}$ **MUST** reject memory admission with `REJECTED_DARK_FRAME` even if `DeliveryReceipt.delivered == true`.

### Rule M3 — Delayed-Settlement Anti-Double-Spend Lock
When an `inventory_gain` action deducts `cost_item` (`paid > 0`) without immediate `reward_item` arrival and `settlement_horizon_ticks > 0`:
1. $\mathcal{M}_{\text{gate}}$ transitions to `PENDING_DELAYED_SETTLEMENT` and opens ticket `stl-{epoch}-{tick}-{seq}`.
2. While an open ticket exists for `(lease_id, save_epoch)`, `DualLoopCoordinator` **MUST** hold payment (`HOLD_COUNTER`, `COLLECT_DROP`) rather than spending additional currency before the prior transaction settles or expires.

### Rule M4 — Non-Blocking Asynchronous Motor Priority
On every motor tick $t$, `DualLoopCoordinator.step` evaluates four strict priority tiers:
1. **`PREEMPTIVE_SURVIVAL_REFLEX`:** Triggered immediately when $\text{HP}/\text{HP}_{\max} \le \theta_{\text{hp}}$ or `threat_level >= theta_threat`, preempting $\Pi_{\text{strong}}$ without awaiting planner inference.
2. **`HOLD_SAFE_HEARTBEAT`:** Triggered when `GoalLease` is absent, expired (`t > expires_at_tick`), or belongs to a superseded `save_epoch`. Prevents synchronous turn-stop freezes while $\Pi_{\text{strong}}$ deliberates.
3. **`AWAIT_DELAYED_SETTLEMENT`:** Enforces Rule M3 payment lock while open tickets remain active.
4. **`PRECONDITION_ACTION_OVERRIDE` / `FOLLOW_GOAL_LEASE`:** Intercepts redundant `"explore"` proposals whenever `PreconditionSpec.required_items` are already satisfied in `before.inventory`; otherwise executes $\pi_{\text{fast}}(s_t, g_k)$.

---

## 4. Conformance Verification

Implementations claim conformance to `Gameplayer-Triad-Spec/1.0` by passing all 5 normal vectors (`CV-01..CV-05`) and all 6 adversarial anti-poisoning vectors (`ADV-01..ADV-06`) in `spec/conformance_vectors.json`:

```bash
python -m unittest discover -s tests -v
```
