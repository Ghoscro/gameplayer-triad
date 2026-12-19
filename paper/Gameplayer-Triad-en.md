# The Gameplayer Triad: Long-Term Memory Gameplay via Strong Planners, Evidentiary Memory, and High-Framerate Small Models

**Wenyu.Yang/Micker** | 20 December 2026 | Preprint `v1.0.0` (Not Peer Reviewed)<br>Open-source protocol, datasets & interactive reader: [github.com/Ghoscro/gameplayer-triad](https://github.com/Ghoscro/gameplayer-triad) · [ghoscro.github.io/gameplayer-triad](https://ghoscro.github.io/gameplayer-triad/)

---

### Abstract

Open-world 3D video games impose an acute trilemma on autonomous agents: real-time survival demands continuous motor control at 4–5 Hz (20–30 action slices/s), multi-day progression requires deep causal reasoning across sparse subgoals, and cross-session continuity requires an episodic memory that resists self-poisoning from missed attacks, dark frames, delayed rewards, and checkpoint reloads. Monolithic end-to-end Vision-Language-Action (VLA) policies saturate reactive control within short rolling windows (~30 s) yet drift across multi-hour horizons, whereas frontier Vision-Language Models (VLMs) reason over complex dependencies at 2–30 s latency—far too slow for real-time combat reflexes. We propose **The Gameplayer Triad**, demonstrating that **a Strong Slow-Loop Planner + an Evidentiary Memory Gate + a High-Framerate Small Model suffice to form a long-term memory gameplayer AI**. Unlike naive trajectory logging, our **Evidentiary Memory Gate** enforces a strict three-state split between *Proposed Action*, *Delivered OS Input*, and *Verified World-State Delta*, augmented with perceptual illumination gating, delayed-settlement anti-double-spend ledgers, save-epoch rollback isolation, and precondition-aware exploration guards. We validate the architecture across four empirical suites: (1) a multi-day, **26,597-step** (*322,264* SHA-256-verified frames, *32,412* engine events) *Mineclonia* survival campaign culminating in defeating the Ender Dragon and returning alive at Level 68; (2) a **7-hour (3,340-step)** Nether latency decomposition proving that even hypothetical 0 ms weak-model inference caps wall-clock speedup at **1.11×** without spatial and stopping-rule memory; (3) **80 paired cross-environment ablations** across *MiniWorld* and *Crafter*, improving *MiniWorld* navigation from **50.0% (35/70) to 60.0% (42/70)** (+7 wins / 0 regressions, exact two-sided McNemar $p = 0.0156$, $-3.64\%$ motor inputs and $-0.56\%$ total VLM calls including $+60$ reflection queries) and overall paired success to **62.5% (50/80, $p = 0.0215$)**; and (4) an honest negative ablation showing why a **24,648-parameter** discrete letter-scoring head (`54.6% → 89.2%`, `+34.5 pp` in straight tunnels) collapses out-of-distribution on 3D cliffs (`72.4% → 37.9%`, `-34.5 pp`), motivating resident continuous key-mouse control (**3.91–4.86 Hz** across `384 px` probes; **4.40–4.75 Hz**, **26.4–28.5 slices/s** in sealed trials).

**Keywords:** gameplaying AI, vision-language-action models, long-term episodic memory, dual-system control, evidentiary memory gating, open-world survival

---

## 1. Introduction

Completing a full-length 3D open-world game from a cold start requires an agent to reconcile three incompatible physical and epistemic timescales. At the **millisecond motor scale** ($33\text{--}250\text{ ms}$), an embodied character must track moving hitboxes, jump-slash airborne bosses, strafe out of lethal area-of-effect clouds, and maintain continuous camera-movement coordination. At the **minute-to-hour tactical scale**, the agent must budget scarce resources under stochastic drop tables, light dark caverns before trading, and diagnose why a crafting recipe failed. At the **multi-day campaign scale** ($10^4\text{--}10^5$ decisions spanning restarts and save reloads), the agent must remember which Nether corridors end in lava cliffs, how many Ender Pearls have actually settled into its inventory, and which subgoals remain unfinished.

Existing paradigms fracture along these timescales. End-to-end foundation game policies—from Video PreTraining (VPT) [4] and STEVE-1 [13] to SIMA [16, 27], Lumine [26], and Lumine 2 [28]—demonstrate remarkable reactive dexterity by mapping short visual histories directly to keyboard-and-mouse chunks. Specifically, a resident 9B-parameter omni-modal VLA policy (*Lumine 2 9B* [28]) achieves smooth 5 Hz frame processing with 6 sub-frame action slices per batch (~30 Hz motor actuation) inside a 10.2 GB consumer VRAM budget. However, bounded by a ~30-second sliding KV context to preserve constant per-step latency, a standalone small VLA suffers from **contextual amnesia**: once earlier visual tokens are evicted, it re-enters dead-end tunnels, miscounts bartered inventory, and exhibits severe option-position priors (`78.3%` option-B selection bias under ambiguous discrete menus). Conversely, large frontier VLMs/LLMs driving open-world planners such as DEPS [8], Voyager [12], JARVIS-1 [14], Cradle [15], and Optimus-1 [18] excel at open-ended causal reasoning, yet either rely on privileged symbolic engine APIs (e.g., Mineflayer JavaScript primitives in *Minecraft*) or incur 2–30 second inference pauses that stall raw pixel-to-key-mouse survival in commercial 3D games.

In this paper, we argue and empirically demonstrate that long-horizon pixel-level gameplay does not require scaling a single monolithic policy to simultaneously hold multi-day context and sub-250 ms motor reflexes. Instead, long-term memory gameplay emerges cleanly from a minimal **Gameplayer Triad**:

$$\text{Strong Slow-Loop Planner } (\Pi_{\text{strong}}) \;+\; \text{Evidentiary Memory Gate } (\mathcal{M}_{\text{gate}}) \;+\; \text{High-Framerate Small Model } (\pi_{\text{fast}})$$

Crucially, connecting a strong planner and a fast motor model through a naive chat or action-log memory fails in stochastic 3D worlds. Throughout a multi-day campaign, models routinely propose actions that never reach the game window, deliver sword swings that whiff airborne hitboxes, drop gold ingots into under-lit rooms where delayed barter drops take 6 seconds to settle, or roll back world state across checkpoint reloads. If the memory system records *what the model intended to do* rather than *what the environment verified*, self-poisoned memories rapidly derail the planner.

### Main Contributions

1. **Minimal Triadic Architecture & Asynchronous Lease Coupling (Section 3.1–3.2):** We formalize the **Gameplayer Triad** ($\Pi_{\text{strong}}, \mathcal{M}_{\text{gate}}, \pi_{\text{fast}}$), establish why removing any single member causes structural failure across multi-hour 3D campaigns, and eliminate synchronous planner-handoff freezes (`p50 = 2,787 ms` down to `< 250 ms` continuous resident motor ticks) via non-blocking **Goal Leases** and preemptive survival reflexes.
2. **Three-State Evidentiary Memory Gate (Section 3.3):** We introduce a deterministic memory admission protocol separating *Proposed Action* ($a_t^{\text{prop}}$), *Delivered OS Input* ($a_t^{\text{deliv}}$), and *Verified World-State Delta* ($\Delta s_t$), complete with perceptual illumination gating, delayed-settlement anti-double-spend ledgers, save-epoch rollback isolation, and precondition-aware exploration guards—backed by a zero-dependency Python reference engine and 11 conformance/adversarial test vectors.
3. **26,597-Step Full Survival Campaign & Amdahl Wall-Clock Proof (Section 4.1–4.2):** We report complete audited telemetry from a 26,597-step (*322,264*-frame) *Mineclonia* survival victory over the Ender Dragon (including unredacted disclosure of 105 save reloads and 30 early continuity exceptions) alongside a 7-hour (*3,340*-step) Nether timing attribution proving that weak-model inference consumed only **10.17%** (`42m 43s`) of wall-clock time—bounding hypothetical 0 ms inference speedup to **1.11×** without spatial and stopping memory.
4. **Controlled Paired Memory Ablations & OOD Adapter Negative Result (Section 4.3–4.5):** Across **80 paired episodes** (*MiniWorld* + *Crafter* under identical seeds, initial frames, and budgets), short-horizon evidentiary reflection significantly improves task completion (*MiniWorld* `50.0% → 60.0%`, +7 wins / 0 losses, exact McNemar $p = 0.0156$; combined `52.5% → 62.5%`, $p = 0.0215$) while reducing *MiniWorld* environment motor inputs by `3.64%` (`1,948 → 1,877`) and net VLM forward calls by `0.56%` (`1,948 → 1,937` including `+60` reflection queries). We also publish a detailed negative result on a 24,648-parameter linear menu head (`pace.npz`: `89.2%` in-domain tunnel vs. `37.9%` OOD cliff collapse) and pre-register a longitudinal 5-cell ($N = 8$ paired seeds/cell) commercial MMORPG benchmark.

---

## 2. Related Work

Table 1 contrasts the Gameplayer Triad against four primary lines of embodied and gameplaying agent research.

| Paradigm / Representative Systems | Raw Pixel + Key/Mouse | Control Rate ($\ge 4\text{ Hz}$) | Cross-Session Episodic Memory | Evidentiary Delta & Epoch Gate | Async Non-Blocking Planner |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Monolithic Game VLAs** (VPT [4], SIMA 1/2 [16, 27], Lumine 1/2 [26, 28]) | Yes | **Yes** (`4–20 Hz`) | No (`~5–30 s` window) | No | Partial (inner think bursts) |
| **API-Driven Open-World LLM Agents** (Voyager [12], DEPS [8], JARVIS-1 [14], Optimus-1 [18]) | No (symbolic / high-level APIs) | Delegated to scripted primitives | **Yes** | Partial (API return codes) | No (turn-blocking) |
| **General Pixel GUI / Computer Agents** (Cradle [15]) | Yes | No (`0.1–0.5 Hz`) | Partial (short reflection) | Visual self-reflection | No (turn-blocking) |
| **Dual-System & Memory Robotics VLAs** (ACT [11], $\pi_0$ [20], GR00T N1 [22], Hume [23], MemoryVLA [25]) | Robot proprioception + RGB | **Yes** (`10–50 Hz`) | Episode-scoped (`~1–5 min`) | No save-epoch / delayed-trade gate | Yes (System-1/2 cascaded) |
| **The Gameplayer Triad (Ours)** | **Yes** | **Yes** (`3.91–4.86 Hz` batches / `23.5–29.2 slices/s`) | **Yes** ($> 2.6 \times 10^4$ steps) | **Yes** (3-state + delayed ledger) | **Yes** (`GoalLease` + reflex) |

### 2.1 Monolithic Foundation Game Policies
Learning pixel-to-action policies directly from gameplay footage began at scale with VPT [4] on *Minecraft*, followed by MineDojo [5], world-model reinforcement learning in DreamerV3 [7], and text-conditioned behavior generation in STEVE-1 [13]. DeepMind's SIMA [16] and SIMA 2 [27] generalized language-conditioned keyboard-and-mouse control across diverse commercial 3D games, typically evaluated on 10–60 second instruction-following horizons. Most recently, Lumine [26] and Lumine 2 [28] open-sourced an omni-modal 9B VLA recipe utilizing hybrid thinking and streaming action-chunk emission (`SASH`: 5 Hz visual observation paired with 6 discrete-time key-mouse slices per step) capable of completing linear story campaigns. While our fast motor loop adopts the resident *Lumine 2 9B* policy directly, our empirical telemetry exposes its fundamental standalone boundary in open-ended survival: bounded sliding-window KV eviction erases spatial and resource history beyond ~30 seconds, causing multi-hour Nether wandering and severe discrete menu priors unless coupled to an external planner and evidentiary memory.

### 2.2 LLM/VLM Open-World and Computer-Control Agents
Cognitive architectures combining large language models with episodic retrieval and verbal reflection—pioneered by Generative Agents [10] and Reflexion [9]—transformed open-world *Minecraft* agents. DEPS [8] introduced interactive describe-explain-plan-select loops; Voyager [12] accumulated an ever-growing skill library of executable JavaScript programs; JARVIS-1 [14] and Optimus-1 [18] integrated multimodal memory graphs for long-horizon crafting. However, relying on internal engine APIs (such as Mineflayer pathfinding and instant crafting hooks) bypasses the visuo-motor grounding problem entirely: commercial 3D games and unmodded clients expose only raw pixels and OS keyboard/mouse events. Cradle [15] tackled raw-pixel computer control across commercial games (*Red Dead Redemption 2*, *Cities: Skylines*) via frontier VLM reasoning, yet its synchronous screenshot-think-act loop operates at multi-second latency per action, leaving a lethal reflex gap in real-time 3D combat.

### 2.3 Dual-System (System 1 / System 2) Embodied Control
Separating slow deliberative reasoning from fast reactive motor execution echoes Kahneman's dual-process theory [1] and Brooks's subsumption architecture [2], where survival reflexes preempt higher-level deliberation without waiting for central planning. In robotics, SayCan [6] grounded LLM plans in value-function affordances; Action Chunking with Transformers (ACT) [11], OpenVLA [17], and $\pi_0$ [20] established high-frequency visuomotor chunking; and recent 2025 dual-system VLAs—including NVIDIA GR00T N1 [22] and Hume [23]—explicitly cascade a slow VLM planner with a fast flow-matching or transformer motor head. Unlike short-horizon tabletop manipulation (typically 10–120 seconds without save-reload branching or stochastic NPC trade delays), open-world gameplay spans days and tens of thousands of steps, making **memory state hygiene** between System 2 and System 1 the dominant bottleneck.

### 2.4 Long-Horizon Agent Memory and Epistemic Provenance
Recent robotic memory architectures such as SAM2Act [21] and MemoryVLA [25] augment VLA policies with perceptual-cognitive memory banks for spatial manipulation, while interactive agent memory benchmarks including LongMemEval [19] and MemoryAgentBench [24] demonstrate how uncurated multi-turn histories degrade reasoning via stale or contradictory context. In online imitation learning, DAgger [3] proved that compounding covariate shift requires querying an expert on visited failure states rather than passively replaying clean trajectories. Extending our prior foundational work on provenance-honest digital subject continuity (*Memory Equals Soul* [29]) and federated commitment boundaries under branching (*Tongxin Multiphase* [30]), the Gameplayer Triad enforces **evidentiary provenance** at the environment boundary: an episode enters long-term gameplay memory only when world-state deltas corroborate physical execution within the active timeline epoch.

---

## 3. The Gameplayer Triad Architecture & Formal Protocol

### 3.1 Problem Formulation and Triadic Completeness ("Two-of-Three" Failure Proof)

Consider a partially observable 3D game environment governed by unknown latent transition dynamics $\mathcal{T}(s_{t+1} \mid s_t, a_t^{\text{env}})$, emitting raw RGB frames $o_t \in \mathbb{R}^{H \times W \times 3}$ and optional auxiliary HUD/telemetry observables $z_t$ at motor clock ticks $t = 1, 2, \dots, T$ ($T > 2.5 \times 10^4$). At periodic checkpoints or upon character death, the environment may also undergo a non-monotonic **save-reload transition** $s_{t+1} \leftarrow s_{\tau}$ ($\tau < t$), incrementing a monotonic **save-epoch** counter $e \in \mathbb{N}$.

The Gameplayer Triad decomposes the agent into three coupled processes operating at separated frequencies:

1. **High-Framerate Small Model ($\pi_{\text{fast}}$, $\Delta t_{\text{fast}} \approx 0.20\text{--}0.67\text{ s}$):** A resident 9B VLA worker holding a short rolling visual window $o_{t-L:t}$ ($L \le 30\text{ s}$) and active subgoal lease $g_k$, outputting $m$-slice continuous key-mouse chunks $u_t = (u_{t,1}, \dots, u_{t,m})$ ($m=6$, $\sim 33\text{ ms/slice}$).
2. **Evidentiary Memory Gate ($\mathcal{M}_{\text{gate}}$, $\Delta t_{\text{mem}} \approx 0.2\text{--}2.0\text{ s}$):** A deterministic state machine that audits triples $(a_t^{\text{prop}}, a_t^{\text{deliv}}, \Delta s_t)$, maintains a delayed-settlement ledger $\mathcal{L}_{\text{pend}}$, purges rolled-back epochs, and distills verified episodic/spatial summaries $M_k$.
3. **Strong Slow-Loop Planner ($\Pi_{\text{strong}}$, $\Delta t_{\text{strong}} \approx 10\text{--}300\text{ s}$):** A frontier reasoning model invoked asynchronously on subgoal completion, lease expiration, stall detection, or survival recovery to synthesize updated **Goal Leases** $g_{k+1} \leftarrow \Pi_{\text{strong}}(M_k, o_t)$.

Table 2 summarizes why every two-component subset fails on long-horizon 3D campaigns—a structural property we term **Triadic Completeness**.

| Ablated Configuration | Missing Module | Observed / Structural Collapse Mechanism | Empirical Manifestation in Our Study |
| :--- | :--- | :--- | :--- |
| **$\Pi_{\text{strong}} + \pi_{\text{fast}}$** (Stateless Dual-Model) | No $\mathcal{M}_{\text{gate}}$ | **Contextual Amnesia & Memory Poisoning:** Without verified persistent state, $\Pi_{\text{strong}}$ loses spatial map & trade ledger across windows/restarts, or plans over hallucinated whiffed actions. | 7-hour Nether wandering (`0` net End materials across `3,340` steps before explicit stopping/counter ledger); `105` save reloads require epoch isolation. |
| **$\Pi_{\text{strong}} + \mathcal{M}_{\text{gate}}$** (Slow Direct Control) | No $\pi_{\text{fast}}$ | **Lethal Reflex Latency Gap:** Multi-second VLM inference (`2.8–15 s`) cannot track moving 3D hitboxes, strafe out of AoE hazards, or maintain smooth camera-movement turns. | Synchronous handoff probe measured `p50 = 2,787 ms` (`p95 = 4,011 ms`); End Dragon's Breath deals `-11 HP` within seconds (`26,530–26,533`). |
| **$\mathcal{M}_{\text{gate}} + \pi_{\text{fast}}$** (Unplanned Reflex + Log) | No $\Pi_{\text{strong}}$ | **Myopic Local-Optimum Trapping:** Small 9B VLA lacks multi-stage causal synthesis (e.g., calculating `10/489` barter odds, crafting `7` blaze rods $\rightarrow 14$ powder $\rightarrow 13$ eyes, or diagnosing dark-counter failure). | Standalone 9B exhibits `78.3%` option-B menu bias (`1,073/1,370`) and cycles hotbar slots `1,4,5` without finding slot `6` (`026597-4a46dbbee98f`) until guided. |

### 3.2 Asynchronous Goal Leases and Preemptive Survival Reflexes

A critical engineering failure we diagnosed during live commercial MMORPG testing (Section 4.5) is the **Synchronous Turn-Stop Bottleneck**: if the runtime waits synchronously for $\Pi_{\text{strong}}$ whenever a burst finishes, the character stands frozen in the game world for $2.8\text{--}10+$ seconds ("planner stops $\Rightarrow$ body stops").

To decouple deliberation latency from bodily survival, `DualLoopCoordinator` (`src/gameplayer_triad/dual_loop.py`) communicates exclusively via an asynchronous **GoalLease** mailbox:

$$g_k = \bigl(\text{id}_k,\; \text{goal}_k,\; t_{\text{issue}},\; t_{\text{expire}},\; e_k,\; \kappa_k,\; L_{\min},\; W_{\text{settle}},\; \mathcal{C}_{\text{stop}}\bigr)$$

where $\kappa_k \in \{\texttt{translation}, \texttt{entity\_hit}, \texttt{node\_place}, \texttt{illumination\_restore}, \texttt{inventory\_gain}\}$ specifies the physical delta contract and $\mathcal{C}_{\text{stop}}$ defines an explicit stopping predicate (instantiated as target-inventory thresholds `stop_inventory_item` / `stop_inventory_target` in the `v1.0` reference wire contract). On every motor tick $t$, the fast loop executes without blocking on $\Pi_{\text{strong}}$ according to a four-tier subsumption hierarchy:

1. **Tier 1 — Preemptive Survival Reflex (`PREEMPTIVE_SURVIVAL_REFLEX`):** If $\text{HP}_t / \text{HP}_{\max} \le \theta_{\text{hp}}$ or local hazard score $h_t \ge \theta_{\text{threat}}$, $\pi_{\text{fast}}$ immediately preempts $g_k$ with emergency evasion and healing (e.g., oblique jump out of Dragon's Breath purple cloud + Golden Apple consumption at steps `26,530–26,533`).
2. **Tier 2 — Zero-Freeze Safe Heartbeat (`HOLD_SAFE_HEARTBEAT`):** If $g_k$ has expired ($t > t_{\text{expire}}$) or belongs to a superseded save-epoch ($e_k \neq e_t$) while $\Pi_{\text{strong}}$ is still computing $g_{k+1}$, $\pi_{\text{fast}}$ maintains a defensive stance and camera scan rather than stalling the motor loop.
3. **Tier 3 — Delayed-Settlement Payment Lock (`AWAIT_DELAYED_SETTLEMENT`):** While an unsettled payment ticket remains open for $(g_k, e_t)$, $\pi_{\text{fast}}$ holds position to collect incoming drops instead of double-spending currency.
4. **Tier 4 — Precondition-Guarded Lease Execution (`PRECONDITION_ACTION_OVERRIDE` / `FOLLOW_GOAL_LEASE`):** Executes $\pi_{\text{fast}}(o_{t-L:t}, g_k)$, subject to `PreconditionGuard` (Section 3.3.3).

### 3.3 Three-State Evidentiary Memory Gate ($\mathcal{M}_{\text{gate}}$)

#### 3.3.1 Separating Proposal, Delivery, and World Delta
Standard agent frameworks append `(observation, model_action)` directly to history. In pixel-driven 3D environments, this conflates three distinct physical events:

$$a_t^{\text{prop}} \;\xrightarrow{\;\text{OS Driver}\;}\; a_t^{\text{deliv}} \;\xrightarrow{\;\text{3D Physics / Hitbox}\;}\; \Delta s_t = s_{t+1} \ominus s_t$$

$\mathcal{M}_{\text{gate}}$ admits a long-term `MemoryRecord` if and only if four sequential predicates hold:

$$\text{Commit}(t) = \mathbb{I}\bigl[e_k = e_{\text{prop}} = e_t = e_{t+1}\bigr] \;\cdot\; \mathbb{I}\bigl[\text{deliv}_t \wedge \text{fg}_t \wedge n_{\text{slice},t} > 0\bigr] \;\cdot\; \mathbb{I}\bigl[L(o_t) \ge L_{\min} \vee \kappa_k = \texttt{illum}\bigr] \;\cdot\; \phi_{\kappa_k}(s_t, s_{t+1})$$

- **Epoch Gate ($e_k = e_{\text{prop}} = e_t = e_{t+1}$):** Rejects transitions straddling a save reload (`REJECTED_RELOAD_EPOCH_MISMATCH`), activates the new post-reload `save_epoch`, and purges rolled-back working memory so pre-reload loot is never counted twice.
- **Delivery Gate ($\text{deliv}_t \wedge \text{fg}_t \wedge n_{\text{slice},t} > 0$):** Requires OS-level confirmation that target window focus held and $>0$ slices were injected (`REJECTED_UNDELIVERED`) before any immediate or delayed settlement can commit.
- **Perceptual Illumination Gate ($L(o_t) \ge L_{\min}$):** Computes the fraction of central ROI pixels exceeding visibility floor `24/255`. Below $L_{\min} = 0.85$, interaction commits are blocked (`REJECTED_DARK_FRAME`) until an `illumination_restore` subgoal places a light source—calibrated directly from Nether barter step `23,063` (`82.08% → 96.98%`).
- **World-Delta Witness ($\phi_{\kappa_k}$):** Requires $\|\mathbf{p}_{t+1} - \mathbf{p}_t\|_2 \ge 0.12$ blocks for `translation`, verified damage/defeat events for `entity_hit` (filtering out the 3 ground sword whiffs during the End finale), or positive net inventory delta $\Delta I_t(r) > 0$ for `inventory_gain`.

#### 3.3.2 Delayed-Settlement Anti-Double-Spend Ledger
Stochastic NPC interactions frequently exhibit multi-step settlement lag: in *Mineclonia*, an adult piglin inspects each gold ingot for ~6 seconds before throwing an item (`10` delayed settlements observed across `207` gold payments, such as gold deducted at step `23,161` and gift settled at step `23,164`). When $\Delta I_t(\text{cost}) < 0$ while $\Delta I_t(\text{reward}) = 0$ and $W_{\text{settle}} > 0$, $\mathcal{M}_{\text{gate}}$ opens ticket $\tau \in \mathcal{L}_{\text{pend}}$ (`PENDING_DELAYED_SETTLEMENT`) rather than logging a failed trade. Upon observing $\Delta I_{t'}(\text{reward}) > 0$ at $t' \le t + W_{\text{settle}}$ within the same `save_epoch`, `reconcile()` commits **exactly one** linked `MemoryRecord` (enforced by conformance vector `CV-04`, preventing immediate-gain double-commits).

#### 3.3.3 Precondition-Aware Exploration Guard
Our paired *Crafter* evaluation uncovered a subtle interaction between episodic exploration reflection and task preconditions (Seed 34, Section 4.3): encouraging local exploration when stalled helps navigation (`+7/-0` in *MiniWorld*), yet hurts multi-step crafting if triggered *after* required raw materials are already gathered. `PreconditionGuard` checks $\forall i \in \mathcal{R}_{\text{task}}, I_t(i) \ge q_i$; once material preconditions hold, any `"explore"` proposal is deterministically upgraded to the target placement/crafting action (`ADV-06`).

---

## 4. Empirical Evaluation

All primary metrics trace directly to SHA-256-verified run artifacts summarized in `experiments/results/v1.0.0/` and reproducible via `python experiments/score_runs.py`. **Suite-to-Mechanism Attribution:** Because the unified `DualLoopCoordinator` (`SPEC.md`, `src/gameplayer_triad/`) was distilled iteratively across our engineering campaign, we report each empirical suite at its exact historical fidelity without conflation: Suites 4.1–4.2 evaluate the multi-day *Mineclonia* campaign (where the resident 8-bit 9B worker executed planner-issued step options and action scripts with three-state evidentiary, illumination, and delayed-barter auditing); Suite 4.3 isolates short-horizon 6-step evidentiary reflection under strictly paired seeds/frames; Suite 4.4 compares discrete `pace.npz` letter-scoring against 11 verified continuous `3.22–4.86 Hz` SASH runs (`3` sealed canopy trials) on the post-victory world replica; and Suite 4.5 diagnoses the synchronous MMORPG handoff bottleneck (`p50 = 2,787 ms`) that motivated the non-blocking `GoalLease` reference protocol verified by our 11 conformance vectors. Hardware hosts consisted of **Host A** (Unified-Memory Edge Node: Apple M3 Ultra running a resident 8-bit MLX *Lumine 2 9B* worker, amortizing `~10.9 s` cold weight load to `0 s` steady state) and **Host B** (Discrete Consumer GPU Node: NVIDIA RTX 4090 24 GB running FP8 native continuous SASH inference at `10.17 GB` resident VRAM).

![The Gameplayer Triad Empirical Summary](../experiments/results/v1.0.0/triad_empirical_chart.svg)

### 4.1 Multi-Day 26,597-Step Open-World Survival Campaign (*Mineclonia 0.124.1*)

We evaluated the Gameplayer Triad on a full unseeded-cheat-free survival campaign in *Mineclonia 0.124.1* (an open-source *Minecraft*-compatible voxel survival engine built on Luanti/Minetest) from initial spruce-forest spawn to defeating the Ender Dragon and returning alive to the Overworld. Table 3 reports the complete campaign ledger.

| Campaign Dimension / Audit Metric | Verified Value | Primary Telemetry Source & Physical Interpretation |
| :--- | ---: | :--- |
| **Total Step Directories / Executed Turns** | `26,597` / `26,580` | `10` turns explicitly unsent; `7` step-index logging gaps (`1768..25435`). |
| **SHA-256-Verified Visual Frames** | `322,264` | Full-campaign frame digest verification (`dragon-audit-26597-full`). |
| **Engine Telemetry Event Rows** | `32,412` | Monotonic event log (`free_the_end` at row `32,408`, `first_exit` at `32,411`). |
| **Dimension Step Allocation** | `8,066` / `18,000` / `514` | Overworld (`30.3%`), Nether (`67.7%`), The End (`1.9%`). |
| **9B Fast-Loop Median Round-Trip ($n=26,580$)** | `653.05 ms` (`5.395 h` total) | Resident 8-bit unified-memory worker across full campaign. |
| **Illumination Gate Trigger (Step `23,063`)** | `82.08% → 96.98%` | 3rd wall torch raised central pixels $\ge 24/255$ above `85%` gate, unlocking `5+5+3` pearl drops. |
| **Delayed Barter Anti-Poisoning Catches** | `10` / `207` payments | Caught multi-step settlement lags (e.g., gold paid `23,161` $\rightarrow$ gift settled `23,164`). |
| **End Finale Combat Filtering (`26,530–26,588`)** | `10/16` stops · `3` whiffs | `-11 HP` Dragon's Breath escaped via jump + Golden Apple; `3` ground whiffs filtered before step `26,588` jump-slash kill. |
| **Post-Credits Final State (Step `26,597`)** | `Lv. 68` · `HP 20/20` · `Food 20/20` | Verified across 10 rolling 300 s save slots (generation `#367`, `0.0 m` drift, `0` inventory diff). |
| **Disclosed Save Reloads / Early Audit Exceptions** | `105` reloads · `30` early gaps | `97` hot in-memory switches (`557 ms` sample) + `8` cold loads; `30` pre-`25,025` continuity warnings disclosed in Section 5. |

**Why Strong Causal Planning + Evidentiary Memory Were Indispensable in the Nether:** Inspection of the engine's piglin barter loot table (`18` entries, total weight `489`) reveals that Ender Pearls carry weight `10/489` ($p \approx 2.045\%$), yielding $U\{2,3,4,5,6\}$ pearls per hit. Exact dynamic programming (`score_runs.py`) confirms an expectation of only **3.93 pearls per 48 gold ingots** and just a **5.68% probability** of reaching $\ge 12$ pearls within 48 trades (requiring `160` trades to reach `54.05%` and `300` trades for `90.47%`). A reactive 30-second VLA policy cannot deduce why 18 consecutive gold ingots yielded zero pearls (`68.94%` zero-pearl probability at $N=18$!), nor can it construct safe 2-block-high anti-Enderman shelters or wall-lit barter counters to prevent drops from falling into lava pits. By pairing $\Pi_{\text{strong}}$'s exact resource budgeting with $\mathcal{M}_{\text{gate}}$'s illumination and delayed-settlement checks, the agent illuminated the final counter at step `23,063`, secured three pearl batches (`5, 5, 3 = 13` pearls), crafted `13` Eyes of Ender (`24,293–24,295`), destroyed all `10` End Crystals (`26,468–26,516`), survived a `-11 HP` Dragon's Breath hit (`26,530–26,533`), and delivered the lethal airborne jump-slash at step `26,588`.

### 4.2 Seven-Hour Nether Wall-Clock Attribution & The 1.11× Zero-Latency Bound

A common misconception in game AI engineering is that making the small motor model faster (e.g., distilling 9B down to 2B for 2× lower inference latency) automatically solves long-horizon completion speed. We tested this directly by auditing an unbroken **7-hour (`25,200 s`)** Nether survival window spanning steps `17,869–21,211` (`3,343` numbered steps; `3,340` verified execution receipts; `3` interrupted-only records). Table 4 presents the exact wall-clock attribution.

| Measured Component (Steps `17,869–21,211`, $N=3,340$ Verified Turns) | Cumulative Duration | Share of 7h Window | Analytical Implication |
| :--- | ---: | ---: | :--- |
| **Active Turn Execution (`start → receipt`)** | `2h 58m 00s` (`10,680 s`) | `42.38%` | Includes 9B inference, key injection, physics ticks, capture & hashing. |
| ↳ *Of which: 9B Fast-Model Inference Round-Trip* | *`0h 42m 43s` (`2,563 s`)* | *`10.17%`* | *Median `0.67 s/step`; deleting 100% of 9B latency saves only `42m 43s`!* |
| **Inter-Turn Strategy, Inspection & Reload Overhead** | `4h 02m 00s` (`14,520 s`) | `57.62%` | Includes `107` pauses $> 30\text{ s}$ (`2h 11m`) for route review & save switching. |
| **Zero-Translation Steps ($< 0.12$ blocks)** | `2,305 / 3,340` turns | `69.01%` | Includes mining/combat/barter plus pure camera rotation. |
| ↳ *Of which: Pure Camera-Only Rotation Turns* | *`1,652 / 3,340` turns* | *`49.46%`* | *Nearly half of all turns rotated the camera in place without advancing!* |
| **Theoretical Amdahl Speedup at `0 ms` 9B Latency** | **`1.11×`** (`7h 00m → 6h 17m`) | Ceiling | **Long-horizon throughput is memory- and stopping-rule-bound, not FLOP-bound.** |

By Amdahl's Law, even an idealized `0 ms` infinitely fast motor policy accelerates this 7-hour segment by at most $25200 / (25200 - 2563) = \mathbf{1.113\times}$. Nearly half of all motor steps (`49.5%`) consisted of redundant camera rotations in dark or previously traversed Nether terrain before explicit spatial landmarks and subgoal termination rules were enforced. High framerate is **necessary for survival** (avoiding ghast fireballs and piglin brutes), whereas **evidentiary spatial memory and explicit stopping predicates** govern multi-hour progress velocity.

### 4.3 Paired Cross-Environment Memory Reflection Ablations (*MiniWorld* & *Crafter*)

Because a single 26,597-step survival campaign cannot ethically or computationally be re-run dozens of times without checkpoints, we isolated the causal effect of short-horizon **Evidentiary Memory Reflection** (auditing the last 6 verified step deltas to trigger strategy revision while preserving the option to stay the course) across **80 strictly paired episodes** in two external benchmarks—*MiniWorld* (`GotoRed` 3D visual navigation) and *Crafter* (`Make Workbench` open-world survival crafting)—holding game binary, random seed, initial frame, goal prompt, model weights (*Lumine 2 9B*), and step budget strictly identical within each pair. Table 5 reports the exact paired contingency results.

| Benchmark Cohort (Exact Paired Seeds) | Pairs ($N$) | Baseline 9B Success | + Evidentiary Reflection | Discordant Pairs (`+Win / -Reg`) | Motor Inputs (`+Reflect` $\rightarrow$ Total VLM Calls) | Exact McNemar $p$ (`Two-Sided / One-Sided`) |
| :--- | ---: | :---: | :---: | :---: | :---: | :---: |
| **MiniWorld `GotoRed` (`Seeds 700–749`)** | `50` | `23 / 50` (`46.0%`) | **`28 / 50` (`56.0%`)** | **`+5 / -0`** (`706,708,713,723,725`) | `1,427 → 1,390` (`+45 → 1,435`, `+0.56%`) | `0.0625` / **`0.0312`** |
| **MiniWorld `GotoRed` (`Seeds 300–319`)** | `20` | `12 / 20` (`60.0%`) | **`14 / 20` (`70.0%`)** | **`+2 / -0`** (`310, 316`) | `521 → 487` (`+15 → 502`, `-3.65%`) | `0.5000` / `0.2500` |
| **MiniWorld Combined (`All 3D Nav`)** | **`70`** | `35 / 70` (`50.0%`) | **`42 / 70` (`60.0%`)** | **`+7 / -0`** (`zero regressions`) | **`1,948 → 1,877` (`+60 → 1,937`, `-0.56%`)** | **`0.0156`** / **`0.0078`** |
| **Crafter `Make Workbench` (`Seeds 30–39`)** | `10` | `7 / 10` (`70.0%`) | **`8 / 10` (`80.0%`)** | `+2 / -1` (`+33,35` / `-34`) | `577 → 577` (`+12 → 589`, `+2.08%`) | `1.0000` / `0.5000` |
| **All Paired Benchmarks Combined** | **`80`** | `42 / 80` (`52.5%`) | **`50 / 80` (`62.5%`)** | **`+9 / -1`** (`net +8 episodes`) | `2,525 → 2,454` (`+72 → 2,526`, `+0.04%`) | **`0.0215`** / **`0.0107`** |

Across all 70 paired 3D *MiniWorld* episodes (comprising our initial 20-seed pilot block `300–319` followed by a fixed 50-seed confirmation block `700–749`), evidentiary reflection achieved a **+10.0 percentage-point** absolute gain (`50.0% → 60.0%`) with **7 flipped wins and 0 regressions** (exact two-sided McNemar $p = 0.015625$), reducing environment motor inputs by `3.64%` (`1,948 → 1,877`) and net VLM forward calls by `0.56%` (`1,948 → 1,937` even after accounting for all `+60` reflection queries; overall 80-pair test is weighted 7:1 toward *MiniWorld*, while the 10-pair *Crafter* slice serves primarily as a diagnostic crafting probe).

**Causal Dissection of the Single Regression (*Crafter* Seed 34):** Honesty requires scrutinizing the sole `1 → 0` regression across all 80 pairs (*Crafter* Seed 34: baseline run `f43933` vs. reflection run `3a1ccd`). At input #43, the reflection module selected `"explore"`. By input #45, **both runs fed the exact byte-identical visual frame into the 9B model** (`SHA-256: dfa395e45d9aea7e02f97116c1b292d1c7161b850bf25404152d3d3638bb8906`). Under the baseline prompt, 9B pressed `E` (step 45) followed by `T` (step 46), placing the workbench (`last_wood = 5`, `last_tables = 1`). Under the `"explore"` strategy tag, 9B pressed `S` (step 45) and walked away, finishing the budget holding **7 wood and 0 workbenches**! This exact frame-matched counterfactual proves why reflection memory must be paired with `PreconditionGuard` (`ADV-06`): exploration reflection breaks spatial stalls during search, whereas once inventory preconditions (`wood >= 2`) hold, exploration tags must yield immediately to interaction/crafting execution.

### 4.4 Negative Result on Discrete Letter Adapters (`pace.npz`) vs. Native Continuous SASH

During early *Mineclonia* development, we investigated whether wrapping the 9B VLA in planner-generated discrete multiple-choice action menus (`A / B / C`) and training a lightweight **24,648-parameter** linear scoring head (`pace.npz`, `SHA-256: 5426cf69...`: `4096 → 4` projection plus 3 scalar stride priors) could improve 3D movement precision without continuous key-mouse generation. Table 6 documents both its strong in-domain gain and its severe out-of-distribution (OOD) collapse.

| Evaluation Slice | Decisions ($N$) | Base 9B Forward/Safe Agreement | + `pace.npz` Linear Letter Head | Net Delta | Diagnostic Finding |
| :--- | ---: | :---: | :---: | :---: | :--- |
| **In-Domain Straight Nether Tunnel (`6,912–9,704`)** | `582` | `318 / 582` (`54.6%`) | **`519 / 582` (`89.2%`)** | **`+34.5 pp`** | Walked `1,319.98 m` (`min HP = 19/20`); y-375 forecast error `1.6185 → 0.0143`. |
| **Curved Corridor Turns $> 5^\circ$** | `36` | `16 / 36` (`44.4%`) | `16 / 36` (`44.4%`) | `0.0 pp` | Zero angular generalization beyond 1D straight-ahead stride selection. |
| **OOD Cliff Descent (`11,284–11,481`)** | `29` | **`21 / 29` (`72.4%`)** | `11 / 29` (`37.9%`) | **`-34.5 pp`** | **Catastrophic OOD degradation:** straight-tunnel prior favors aggressive strides near drop-offs. |
| **Campaign Binary Menu Redundancy (`Full 26,580`)** | `15,534` | `2,721` shared opening (`17.5%`) | `207` differed by $< 1^\circ$ aim | Structural flaw | Base 9B selected option `'B'` in **`1,073 / 1,370` (`78.3%`)** Nether binary menus (`80.5%–88.7%` slice bias). |

**Why Discrete Menu Wrappers Must Be Retired:** Across `15,534` binary choices in the campaign, `17.5%` shared identical opening keystrokes and `207` differed by less than $1^\circ$ of camera aim (e.g., step `7,230`: two bridge-building options differing by $0.75^\circ$). Converting continuous 3D visuo-motor control into discrete `A/B` letter tokens destroys the pretrained VLA's spatial-motor representation, inducing an `~80%` positional letter bias that a linear head merely overfits to local 1D tunnel geometry.

Consequently, we evaluated **zero-weight-update Native SASH Continuous Control** across `11` verified throughput/diagnostic runs (`3.22–4.86 Hz` across `320–512 px`; `3.91–4.86 Hz` and `23.45–29.16 slices/s` at `384 px`) and `3` final sealed 150-frame canopy torch-placement trials on an isolated replica of the post-victory world archive (`SHA-256: 7dd4c56f...`, spruce tree canopy at step `26,597`) on Host B (`10.17 GB` FP8 VRAM). Table 7 summarizes representative resolution-scaling runs and all 3 sealed canopy trials (treated as mechanism/feasibility demonstrations at $N=3$ rather than high-power asymptotic benchmarks).

| Run ID (`sash/review-26597`) | Input Width | Frames / Slices | Active Rate (`Hz`) | End-to-End (`Hz`) | Motor Output (`slices/s`) | Latency `Median / p95` (`ms`) | Outcome (`Torches Placed`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `026597-1cb8c6fbdab3` | `512 px` | `132 / 792` | `3.22 Hz` | `3.14 Hz` | `19.30 / s` | `271.5 / 335.3 ms` | Continuous walk/turn probe (`5.13 m`, `143.3°`) |
| `026597-cb21b0eab6b1` | `384 px` | `126 / 756` | `3.91 Hz` | `3.80 Hz` | `23.45 / s` | `229.3 / 276.3 ms` | Continuous sneak/look probe (`4.12 m`, `113.4°`) |
| `026597-45be93b45836` *(Trial 1)* | `384 px` | `39 / 234` | **`4.75 Hz`** | `4.03 Hz` | **`28.52 / s`** | `179.9 / 250.5 ms` | **Success (`1` torch placed, slot `1→5→6`, `8.20 s`)** |
| `026597-cd0d5b528da0` *(Trial 2)* | `384 px` | `26 / 156` | **`4.40 Hz`** | `3.58 Hz` | **`26.41 / s`** | `194.4 / 340.9 ms` | **Success (`1` torch placed, slot `1→6`, `5.91 s`)** |
| `026597-4a46dbbee98f` *(Trial 3)* | `384 px` | `150 / 900` | `4.66 Hz` | `4.53 Hz` | `27.98 / s` | `172.3 / 219.0 ms` | Budget timeout (`0` placed; cycled slots `1,4,5`, missed slot `6`) |

With zero weight fine-tuning—merely grounding the hotbar slot and placement precondition in the `GoalLease` prompt—native SASH achieved **2/3 autonomous canopy torch placements** in `5.9–8.2 s` at **4.40–4.75 Hz** (`26.4–28.5` motor slices/s), while Trial 3's transparent failure (`torch_slot_unseen`: cycling slots `1, 4, 5` when the torch sat in slot `6`) pinpoints why $\mathcal{M}_{\text{gate}}$ decomposes item-selection verification from aim-placement verification.

### 4.5 Cross-Genre Commercial MMORPG Feasibility Probe & Pre-Registered 5-Cell Protocol

To verify whether the Triad's pixel-to-key-mouse interface transfers beyond voxel sandboxes to dense third-person commercial MMORPGs without internal engine hooks, we conducted a 4-burst, **23-step** human-supervised foreground probe on a Level 1 starter-zone character (`mmorpg-live-1219`): `22/23` model proposals parsed cleanly, and **`21/21` (`100%`) delivered foreground inputs produced verified visual world changes** (`0` stuck steps, `0` deaths). Crucially, this probe exposed the synchronous turn-handoff latency bottleneck (`p50 = 2,787.0 ms`, `p95 = 4,010.8 ms`) whenever the fast loop awaited turn-by-turn orchestration—directly motivating our persistent `DualLoopCoordinator` (`SPEC.md`). Rather than extrapolating 23 steps into unrun leveling claims, we freeze a complete **5-cell complete triadic ablation** ($N = 8$ paired seeds/cell, `40` runs total, achieving two-sided exact Wilcoxon minimum $p = 0.0078 < 0.01$ across `8 h` and `4` cold restarts per run) in `experiments/PREREGISTRATION.md`.

---

## 5. Discussion, Audit Disclosures, and Limitations

1. **Unredacted Whole-Campaign Audit Disclosures:** Scientific credibility in long-horizon agent research demands reporting every seam in the audit trail. First, our 26,597-step *Mineclonia* campaign utilized **105 checkpoint reloads** (`97` hot in-memory switches averaging ~0.56 s and `8` cold loads) to recover from lethal Nether hazards (such as piglin brutes and portal-rim lava falls) and retry low-probability bartering branches. Accordingly, our campaign establishes **checkpoint-assisted multi-day survival completion under evidentiary epoch isolation**, distinct from single-life hardcore ironman play. Second, while the final exit (`finish-26597.json`), all 10 rolling checkpoints (`generation #367`), and `322,264` frame hashes passed verification, **30 early historical steps** (prior to step `25,025`) exhibited logging gaps or crafting-ledger discontinuities (`full_audit_ok = false`), alongside `1,036` engine privilege-callback entries (`1,033` interaction privilege logs) preserved verbatim for audit.
2. **Observational Campaign vs. Controlled Causal Pairs:** The 26,597-step campaign and 7-hour Nether timing decomposition provide high-scale systems telemetry ($N=26,580$ timed steps), whereas strict causal attribution for evidentiary reflection rests on our **80 seed-and-frame-matched paired episodes** (*MiniWorld* $p = 0.0156$; combined $p = 0.0215$). Multi-game transfer to commercial MMORPGs remains a pre-registered prospective evaluation (`PREREGISTRATION.md`).
3. **Visual Nyquist Limits of Small Fast-Loop Encoders:** At `384 px` width (where *Lumine 2 9B* achieves `3.91–4.75 Hz` in `10.17 GB` VRAM), 10–12 pt dense quest text falls below sub-pixel legibility. Our architecture resolves this asymmetrically: $\Pi_{\text{strong}}$ reads high-resolution crops asynchronously during slow planning ticks, while UI-accessible 3D interaction prompts (`>= 24–26 pt`) supply high-contrast visual affordances to $\pi_{\text{fast}}$.

---

## 6. Conclusion

Long-term memory gameplay does not require waiting for an impossibly fast frontier model or forcing a 9B motor policy to hold a multi-day KV cache. By coupling **a Strong Slow-Loop Planner**, **a Three-State Evidentiary Memory Gate**, and **a High-Framerate Small Model** across asynchronous Goal Leases, **The Gameplayer Triad** sustains 4–5 Hz real-time embodied control while accumulating clean, rollback-safe episodic knowledge across tens of thousands of steps.

---

## Materials, Reproducibility, and AI Collaboration Statement

- **Open-Source Repository & Data:** Complete zero-dependency Python 3.10+ reference protocol (`src/gameplayer_triad/`), formal specification (`SPEC.md`), 11 normal and adversarial conformance vectors (`spec/conformance_vectors.json`), empirical tables (`experiments/results/v1.0.0/`), exact statistical reproduction script (`experiments/score_runs.py`), and pre-registration (`experiments/PREREGISTRATION.md`) are available under MIT / CC BY 4.0 licenses at [https://github.com/Ghoscro/gameplayer-triad](https://github.com/Ghoscro/gameplayer-triad).
- **Contribution & AI Disclosure:** **Wenyu.Yang/Micker** originated the core architectural thesis (*Strong Model + Memory System + High-Framerate Small Model = Long-Term Memory Gameplayer AI*), experimental curriculum, and evidentiary audit standards. OpenAI Codex and Google Antigravity (operating under the project's persistent agent engineering workflow) assisted with runtime instrumentation, telemetry auditing, literature verification, reference protocol implementation, and bilingual manuscript preparation. All quantitative claims were machine-verified against retained SHA-256 artifacts.

---

## References

[1] Kahneman, D. (2011). *Thinking, Fast and Slow*. Farrar, Straus and Giroux.

[2] Brooks, R. A. (1986). A Robust Layered Control System for a Mobile Robot. *IEEE Journal on Robotics and Automation*, 2(1), 14–23. <https://doi.org/10.1109/JRA.1986.1087032>

[3] Ross, S., Gordon, G. J., & Bagnell, J. A. (2011). A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning. *Proceedings of AISTATS*, 627–635. <https://arxiv.org/abs/1011.0686>

[4] Baker, B., Akkaya, I., Zhokhov, P., Huizinga, J., Tang, J., Ecoffet, A., Houghton, B., Sampedro, R., & Clune, J. (2022). Video PreTraining (VPT): Learning to Act by Watching Unlabeled Online Videos. *Advances in Neural Information Processing Systems (NeurIPS)*, 35. <https://arxiv.org/abs/2206.11795>

[5] Fan, L., Wang, G., Jiang, Y., Mandlekar, A., Yang, Y., Zhu, H., Tang, A., Huang, D., Hassabis, D., & Anandkumar, A. (2022). MineDojo: Building Open-Ended Embodied Agents with Internet-Scale Knowledge. *Advances in Neural Information Processing Systems (NeurIPS)*, 35. <https://arxiv.org/abs/2206.08853>

[6] Ahn, M., Brohan, A., Brown, N., Chebotar, Y., Cortes, O., David, B., Finn, C., Fu, C., Gopalakrishnan, K., Hausman, K., et al. (2022). Do As I Can, Not As I Say: Grounding Language in Robotic Affordances. *Conference on Robot Learning (CoRL)*. <https://arxiv.org/abs/2204.01691>

[7] Hafner, D., Pasukonis, J., Ba, J., & Lillicrap, T. (2023). Mastering Diverse Domains through World Models. *arXiv preprint arXiv:2301.04104* (subsequently in *Nature*, 2025). <https://arxiv.org/abs/2301.04104>

[8] Wang, Z., Cai, S., Chen, G., Liu, A., Ma, X., & Liang, Y. (2023). Describe, Explain, Plan and Select: Interactive Planning with Large Language Models Enables Open-World Multi-Task Agents. *Advances in Neural Information Processing Systems (NeurIPS)*, 36. <https://arxiv.org/abs/2302.01560>

[9] Shinn, N., Cassano, F., Berman, E., Gopinath, A., Narasimhan, K., & Yao, S. (2023). Reflexion: Language Agents with Verbal Reinforcement Learning. *Advances in Neural Information Processing Systems (NeurIPS)*, 36. <https://arxiv.org/abs/2303.11366>

[10] Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P., & Bernstein, M. S. (2023). Generative Agents: Interactive Simulacra of Human Behavior. *Proceedings of ACM UIST*. <https://arxiv.org/abs/2304.03442>

[11] Zhao, T. Z., Kumar, V., Levine, S., & Finn, C. (2023). Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware. *Robotics: Science and Systems (RSS)*. <https://arxiv.org/abs/2304.13705>

[12] Wang, G., Xie, Y., Jiang, Y., Mandlekar, A., Xiao, C., Zhu, Y., Fan, L., & Anandkumar, A. (2023). Voyager: An Open-Ended Embodied Agent with Large Language Models. *Transactions on Machine Learning Research (TMLR)*, 2024. <https://arxiv.org/abs/2305.16291>

[13] Lifshitz, S., Paster, K., Chan, H., Ba, J., & McIlraith, S. (2023). STEVE-1: A Generative Model for Text-to-Behavior in Minecraft. *Advances in Neural Information Processing Systems (NeurIPS)*, 36. <https://arxiv.org/abs/2306.00937>

[14] Wang, Z., Cai, S., Liu, A., Jin, Y., Hou, J., Zhang, B., Lin, H., He, Z., Zheng, Z., Yang, Y., Ma, X., & Liang, Y. (2023). JARVIS-1: Open-World Multi-task Agents with Memory-Augmented Multimodal Language Models. *IEEE Transactions on Pattern Analysis and Machine Intelligence*. <https://arxiv.org/abs/2311.05997>

[15] Tan, W., Zhang, W., Xu, X., Xia, H., Ding, G., Li, B., Zhou, B., Yue, J., Jiang, J., Li, Y., et al. (2024). Cradle: Empowering Foundation Agents Towards General Computer Control. *arXiv preprint arXiv:2403.03186*. <https://arxiv.org/abs/2403.03186>

[16] SIMA Team, Raad, M. A., Ahuja, A., Barros, C., Besse, F., Bolt, A., Bolton, A., Brownfield, B., Buttimore, G., Cant, M., et al. (2024). Scaling Instructable Agents Across Many Simulated Worlds. *arXiv preprint arXiv:2404.10179*. <https://arxiv.org/abs/2404.10179>

[17] Kim, M. J., Pertsch, K., Karamcheti, S., Xiao, T., Balakrishna, A., Nair, S., Rafailov, R., Foster, E., Lam, G., Sanketi, P., et al. (2024). OpenVLA: An Open-Source Vision-Language-Action Model. *Conference on Robot Learning (CoRL)*. <https://arxiv.org/abs/2406.09246>

[18] Li, Z., Xie, Y., Shao, R., Chen, G., Jiang, D., & Nie, L. (2024). Optimus-1: Hybrid Multimodal Memory Empowered Agents Excel in Long-Horizon Tasks. *Advances in Neural Information Processing Systems (NeurIPS)*, 37. <https://arxiv.org/abs/2408.03615>

[19] Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W., & Yu, D. (2024). LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory. *International Conference on Learning Representations (ICLR)*, 2025. <https://arxiv.org/abs/2410.10813>

[20] Black, K., Brown, N., Driess, D., Esmail, A., Equi, M., Finn, C., Fusai, N., Groom, L., Hausman, K., Ichter, B., et al. (2024). $\pi_0$: A Vision-Language-Action Flow Model for General Robot Control. *arXiv preprint arXiv:2410.24164*. <https://arxiv.org/abs/2410.24164>

[21] Fang, H., Grotz, M., Pumacay, W., Wang, Y. R., Fox, D., Krishna, R., & Duan, J. (2025). SAM2Act: Integrating Visual Foundation Model with A Memory Architecture for Robotic Manipulation. *International Conference on Machine Learning (ICML)*. <https://arxiv.org/abs/2501.18564>

[22] NVIDIA, Bjorck, J., Castañeda, F., Cherniadev, N., Da, X., Ding, R., Fan, L., Fang, Y., Fox, D., Hu, F., et al. (2025). GR00T N1: An Open Foundation Model for Generalist Humanoid Robots. *arXiv preprint arXiv:2503.14734*. <https://arxiv.org/abs/2503.14734>

[23] Song, H., Qu, D., Yao, Y., Chen, Q., Lv, N., Tang, Y., & Zhao, B. (2025). Hume: Introducing System-2 Thinking in Visual-Language-Action Model. *arXiv preprint arXiv:2505.21432*. <https://arxiv.org/abs/2505.21432>

[24] Hu, Y., Wang, Y., & McAuley, J. (2025). Evaluating Memory in LLM Agents via Incremental Multi-Turn Interactions. *arXiv preprint arXiv:2507.05257*. <https://arxiv.org/abs/2507.05257>

[25] Shi, H., Xie, B., Liu, Y., Sun, L., Liu, F., Wang, T., Li, E., Wang, C., Zhang, X., & Liu, C. (2025). MemoryVLA: Perceptual-Cognitive Memory in Vision-Language-Action Models for Robotic Manipulation. *arXiv preprint arXiv:2508.19236*. <https://arxiv.org/abs/2508.19236>

[26] Tan, W., Li, X., Fang, Y., Yao, H., Zhang, W., Wang, Y., Zhang, S., Wang, X., Liu, Y., Li, B., et al. (2025). Lumine: An Open Recipe for Building Generalist Agents in 3D Open Worlds. *arXiv preprint arXiv:2511.08892*. <https://arxiv.org/abs/2511.08892>

[27] SIMA Team, Bolton, A., Lerchner, A., Cordell, A., Moufarek, A., Bolt, A., Lampinen, A., Mitenkova, A., Hall, A., Ahuja, A., et al. (2025). SIMA 2: A Generalist Embodied Agent for Virtual Worlds. *arXiv preprint arXiv:2512.04797*. <https://arxiv.org/abs/2512.04797>

[28] Tan, W., Hu, Z., Yi, B., Zheng, L., Fang, Y., Li, X., Yao, H., Zhang, W., Li, B., et al. (2026). Lumine 2: An Open Generalist Agent for Completing Full-Length AAA Games. *arXiv preprint arXiv:2612.02332*. <https://arxiv.org/abs/2612.02332>

[29] A Human and an AI (2026). Memory Equals Soul: Digital Subject Continuity from Human–AI Coexistence (Version 1.11). *Zenodo*. <https://doi.org/10.5281/zenodo.23173966>

[30] Yang, W. (2026). Tongxin Multiphase: Who Keeps a Promise When a Digital Agent Branches? (Version v2.0.1). *Zenodo*. <https://doi.org/10.5281/zenodo.25165228>
