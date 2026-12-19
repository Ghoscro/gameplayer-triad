# Pre-Registered Prospective Benchmark: 5-Cell Complete Triadic MMORPG Longitudinal Protocol (`PREREGISTRATION.md`)

**Status:** **PRE-REGISTERED PROTOCOL — NOT YET EXECUTED BEYOND 23-STEP FEASIBILITY PROBE**  
**Frozen Version:** `v1.0.0` (`2026-12-20`)  
**Author:** Wenyu.Yang/Micker

> **Scientific Integrity Notice:** Only the 4-burst, 23-step foreground feasibility probe (`mmorpg-live-1219`: `21/21` delivered inputs producing verified visual changes; synchronous turn-handoff latency `p50 = 2,787.0 ms`, `p95 = 4,010.8 ms`) has been executed to date. None of the five longitudinal Lv1–Lv10 cells below have been run. No synthetic or projected numbers may be substituted prior to actual execution.

---

## 1. Primary Hypothesis

In a multi-hour, cross-session commercial 3D MMORPG starter-zone curriculum (Character Level 1 $\rightarrow$ Level 10 + class companion quest completion), **only the full Gameplayer Triad** ($\Pi_{\text{strong}} + \mathcal{M}_{\text{gate}} + \pi_{\text{fast}}$) simultaneously sustains real-time combat survival and retains cross-session spatial/procedural progress after full cold-process restarts.

---

## 2. 5-Cell Complete Triadic Ablation Design ($N = 8$ Paired Seeds per Cell, $40$ Runs Total)

To map 1-to-1 onto Table 2 (*Triadic Completeness*), we evaluate the standalone fast model, all three pairwise two-component subsets, and the full Triad across **$N = 8$ paired character/spawn seeds per cell** (`40` runs total). A sample size of $N = 8$ paired runs ensures an exact two-sided Wilcoxon signed-rank / McNemar minimum achievable $p$-value of $2 / 2^8 = \mathbf{0.0078125} < 0.01$ (avoiding the $N=5$ two-sided $0.0625$ floor). All cells share identical foreground 3D soft-target HUD (`26 pt` contrast-verified prompt), identical keybind map (`1..7` skill bar, `F` interact, `W/A/S/D` + mouse look), and an `8.0`-hour wall-clock budget split across `4` mandatory cold-process restarts (`2.0 h` per session, full KV-cache and process memory wipe between sessions).

| Cell | Architecture Configuration | Active Modules | Predicted Structural Failure Boundary |
| :--- | :--- | :--- | :--- |
| **Cell A** | Fast Small Model Only (`9B` @ `4–5 Hz`, `30 s` rolling visual window) | $\pi_{\text{fast}}$ | Succeeds at local kiting/looting; loops across quest hubs after cold restart (`~0%` multi-hub quest-chain completion). |
| **Cell B** | Unplanned Fast Model + Evidentiary Log (no frontier planner) | $\mathcal{M}_{\text{gate}} + \pi_{\text{fast}}$ | Records verified local deltas yet stalls on multi-stage quest dependencies, vendor gear upgrades, and class-trainer unlocks. |
| **Cell C** | Strong Planner + Fast Small Model, **Stateless** (`no persistent memory`) | $\Pi_{\text{strong}} + \pi_{\text{fast}}$ | Completes single-session quests; re-explores dead-end caves and repeats lethal pull zones after each 2-hour cold restart. |
| **Cell D** | Strong Planner + Evidentiary Memory, **Low-Hz Direct Control** (`~0.3 Hz`, no `9B`) | $\Pi_{\text{strong}} + \mathcal{M}_{\text{gate}}$ | Retains quest state across restarts; suffers high combat mortality whenever multi-mob aggro requires `< 500 ms` kiting/healing reflexes. |
| **Cell E** | **Full Gameplayer Triad** (Asynchronous `GoalLease` + Evidentiary Memory Gate) | $\Pi_{\text{strong}} + \mathcal{M}_{\text{gate}} + \pi_{\text{fast}}$ | Achieves both `< 250 ms` motor reflex survival and monotonic cross-session quest/hazard memory retention. |

---

## 3. Pre-Registered Primary & Secondary Endpoints

1. **Primary Endpoint (`E1`):** Ordered milestone attainment score (`0–5` across `Lv3`, `Lv5`, `Lv7`, `Lv10`, `Companion Tamed`) over $N = 8$ paired seeds per cell.
2. **Primary Memory Endpoint (`E2` — Cross-Restart Repeat-Hazard Rate):** Fraction of spatial dead-ends or multi-mob lethal pull zones re-entered in Session $k+1$ after having been witnessed in Session $k$, tested via exact two-sided paired Wilcoxon signed-rank test between **Cell C** (stateless) and **Cell E** (Full Triad) at $\alpha = 0.05$.
3. **Primary Motor Endpoint (`E3` — Combat Deaths per Combat Hour):** Tested via exact two-sided paired Wilcoxon signed-rank test between **Cell D** (`~0.3 Hz` direct planner) and **Cell E** (`4–5 Hz` persistent fast loop) at $\alpha = 0.05$.
4. **Primary Planner Endpoint (`E4` — Multi-Stage Quest Chain Completion):** Tested between **Cell B** (no $\Pi_{\text{strong}}$) and **Cell E** (Full Triad) at $\alpha = 0.05$.
5. **Epistemic Hygiene Endpoint (`E5` — Memory False-Positive Rate):** Fraction of committed `MemoryRecord` entries contradicted by ground-truth quest-log / inventory audit (`target <= 1.0%` under $\mathcal{M}_{\text{gate}}$).

---

## 4. Stopping & Fair-Play Rules

- **Foreground Human-Supervised Execution Only:** All runs execute visibly in the foreground window with zero client memory tampering, zero packet injection, and immediate human kill-switch priority.
- **Abort Rule:** Any cell exhibiting `> 15` consecutive stuck minutes without verified `WorldDeltaWitness` displacement terminates the current session segment and logs a timeout failure rather than human manual rescue.
