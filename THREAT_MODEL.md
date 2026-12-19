# Threat Model & Failure Surface (`THREAT_MODEL.md`)

## 1. System Boundary

The Gameplayer Triad protocol governs **epistemic integrity and real-time control coupling** between a slow reasoning planner ($\Pi_{\text{strong}}$), an evidentiary memory gate ($\mathcal{M}_{\text{gate}}$), and a high-framerate motor policy ($\pi_{\text{fast}}$) interacting with stochastic 3D game environments.

### In-Scope Threats (Mitigated by Protocol & Conformance Suite)

| Threat ID | Failure / Poisoning Mechanism | Empirical Origin | Protocol Mitigation | Vector |
| :--- | :--- | :--- | :--- | :--- |
| **T1 · Hallucinated Action Completion** | Model logs proposed action (`MOUSE_LEFT` / `W`) as completed skill despite whiffing hitbox or colliding with geometry. | 3 ground sword misses (`26,547–26,588`); `2,305/3,340` Nether steps `< 0.12` blocks. | Three-state split (`Proposal` $\neq$ `Delivery` $\neq$ `WorldDelta`); minimum displacement & event witness. | `ADV-01`, `ADV-04` |
| **T2 · Window Focus Hijack / Undelivered Input** | OS focus shifts or driver drops keystrokes while planner assumes state progressed. | Unfocused background window probe during live client handoff. | `DeliveryReceipt` requires `delivered && foreground_verified && delivered_slices > 0`. | `ADV-02` |
| **T3 · Unobservable Dark-Frame Hallucination** | Visual policy hallucinates entity presence or trade outcome under severe under-exposure. | Nether barter wall prior to step `23,063` (`82.08%` vs `96.98%` central luminance). | Perceptual Illumination Gate (`REJECTED_DARK_FRAME`) mandates `illumination_restore` first. | `ADV-03`, `CV-02` |
| **T4 · Delayed-Settlement Loss & Currency Drain** | Agent rapid-fires payments during NPC animation lag (e.g., 6 s piglin barter) or records false `0`-yield memory. | `207` gold payments across branches; `10` delayed settlements (`23,161 -> 23,164`). | `DelayedSettlementLedger` + coordinator double-spend lock (`HOLD_COUNTER`). | `CV-04` |
| **T5 · Save-Reload Phantom Double-Counting** | After checkpoint rollback, agent retains memory of pre-reload loot and miscalculates remaining craft requirements. | `105` save reloads (`97` hot / `8` cold) across 26,597-step campaign. | Monotonic `save_epoch` tagging + immediate cross-epoch ticket & working-set purge. | `ADV-05` |
| **T6 · Precondition-Blind Over-Exploration** | Exploration memory overrides crafting trigger even after required materials are already in inventory. | *Crafter* Seed 34 step 45 (`7` wood held, pressed `S` instead of `E -> T`). | `PreconditionGuard` intercepts `"explore"` once `required_items` hold. | `ADV-06` |
| **T7 · Synchronous Planner Freeze** | Slow VLM reasoning (`3–30 s`) stalls motor loop, causing fatal exposure to environmental hazards. | Live MMORPG synchronous burst probe (`p50 = 2,787 ms`, `p95 = 4,010.8 ms`) & End Dragon's Breath (`-11 HP`). | Non-blocking `GoalLease` mailbox + `PREEMPTIVE_SURVIVAL_REFLEX` & `HOLD_SAFE_HEARTBEAT`. | `CV-05` |

### Out-of-Scope Boundaries (Explicitly Disclosed)

1. **Anti-cheat bypass or covert automation:** This protocol is designed strictly for research sandboxes, open-source engines (*Mineclonia*, *MiniWorld*, *Crafter*), and foreground accessibility/human-in-the-loop research under explicit user supervision. It provides zero mechanisms for bypassing game anti-cheat protections, background packet injection, or unattended commercial botting.
2. **Cryptographic attestation of untrusted game engines:** `WorldDeltaWitness` verifies consistency against engine telemetry or visual HUD extraction; a compromised host OS or tampered simulator binary lies outside the protocol boundary.
3. **Zero-shot semantic perfection of small vision encoders:** Tiny dense text (`< 12 pt`) at downsampled `384 px` width remains bounded by sensor Nyquist limits and requires HUD scaling or planner OCR cropping rather than memory gating alone.
