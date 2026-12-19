# Research and Publication Status / 研究与发布状态 (`RESEARCH_STATUS.md`)

**Version:** `v1.0.0`, `2026-12-20`. Preprint & Open-Source Reference Protocol; **not peer reviewed** / 预印本与开源参考协议，**未经同行评议**。

## Evidence Stratification / 证据分层

1. **Completed Long-Horizon Systems Campaign (`L1` — Audited Observational Telemetry):**
   - *Mineclonia 0.124.1* survival campaign across `26,597` step directories (`26,580` executed turns, `322,264` SHA-256-verified frames, `32,412` engine event rows) culminating in Ender Dragon defeat (step `26,588`) and Overworld return at Level 68 (`HP 20/20`, step `26,597`), plus the 7-hour (`3,340`-step) Nether wall-clock attribution (`1.11×` zero-latency bound), `11` verified Native SASH continuous key-mouse throughput/diagnostic runs (`3.22–4.86 Hz` across `320–512 px`; `3.91–4.86 Hz` at `384 px`), and `3` final sealed 150-frame canopy torch trials (`4.40–4.75 Hz`, `2/3` placed).
   - **Audit Boundaries:** Includes `105` disclosed checkpoint reloads (`97` hot / `8` cold) and `30` early continuity audit exceptions prior to step `25,025` (`full_audit_ok = false`), plus `1,036` privilege-callback entries (`1,033` interaction privilege logs) retained for inspection. Represents checkpoint-assisted survival completion under epoch isolation, distinct from single-life ironman play.
2. **Completed Controlled Causal Ablations (`L2` — Paired & OOD Counterfactuals):**
   - `80` seed-and-initial-frame-paired episodes across *MiniWorld* (`n=70`, `50.0% → 60.0%`, `+7/-0`, exact two-sided McNemar $p = 0.0156$, `-3.64%` motor inputs and `-0.56%` total VLM calls including `+60` reflection queries) and *Crafter* (`n=10`, `70.0% → 80.0%`, `+2/-1` with byte-identical step-45 frame diagnosis of Seed 34).
   - `24,648`-parameter linear letter head (`pace.npz`) positive-vs.-negative ablation (`54.6% → 89.2%`, `+34.5 pp` in straight tunnels vs. `72.4% → 37.9%`, `-34.5 pp` OOD cliff collapse and `78.3%` option-B bias across `1,370` Nether binary choices).
3. **Completed Cross-Genre Feasibility Probe (`L1-Probe`) & Reference Synthesis (`L0/Spec`):**
   - `4`-burst, `23`-step human-supervised foreground commercial MMORPG starter-zone probe (`mmorpg-live-1219`: `21/21` delivered inputs verified visually; diagnosed synchronous handoff `p50 = 2,787 ms`). The unified non-blocking `DualLoopCoordinator` (`src/gameplayer_triad/`) synthesizes the architectural lessons of Suites 1–4 and is verified against all 11 normal and adversarial conformance vectors (`spec/conformance_vectors.json`).
4. **Pre-Registered Unexecuted Prospective Benchmark (`L3` — Unexecuted):**
   - The 5-cell ($N=8$ paired seeds/cell, `40` runs, `8 h` across `4` cold restarts) longitudinal MMORPG benchmark in `experiments/PREREGISTRATION.md` is **pre-registered and unexecuted**. Zero synthetic or projected results are claimed.

## Privacy, Desensitization, and Authorship Disclosure / 隐私脱敏与贡献说明

- No credentials, private host paths, private LAN addresses, raw session logs, or multi-hundred-gigabyte raw video archives are included in this public release; aggregate SHA-256 digests and deterministic reproduction tables are published in `experiments/results/v1.0.0/`.
- **Author Byline:** **Wenyu.Yang/Micker** originated the architectural thesis, experimental design, and audit standards; OpenAI Codex and Google Antigravity assisted with engineering instrumentation, statistical verification, formal protocol implementation, and bilingual manuscript preparation. Dual-licensed under **MIT** (code) and **CC BY 4.0** (papers, specs, datasets, figures).
