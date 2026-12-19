# The Gameplayer Triad · 长程游戏智能体三元架构

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25432074.svg)](https://doi.org/10.5281/zenodo.25432074)
[![CI](https://github.com/Ghoscro/gameplayer-triad/actions/workflows/ci.yml/badge.svg)](https://github.com/Ghoscro/gameplayer-triad/actions/workflows/ci.yml)
[![Interactive Reader](https://img.shields.io/badge/Interactive%20Reader-GitHub%20Pages-0f766e)](https://ghoscro.github.io/gameplayer-triad/)
[![Empirical Telemetry](https://img.shields.io/badge/Campaign-26%2C597%20Steps%20%C2%B7%2080%20Paired%20Ablations-0f4c81)](experiments/results/v1.0.0/EMPIRICAL_REPORT.md)
[![License](https://img.shields.io/badge/License-MIT%20%2F%20CC%20BY%204.0-475569)](LICENSE)

### Strong Planner + Evidentiary Memory System + High-Framerate Small Model = Long-Term Memory Gameplayer AI
### 强模型 + 证据门控记忆系统 + 高帧率弱模型 = 具有长期记忆的 Gameplayer AI

**Wenyu.Yang/Micker**　｜　Bilingual Preprint, Formal Spec, Zero-Dependency Reference Protocol & Audited Empirical Telemetry **`v1.0.0`**

| 📄 Bilingual Academic Preprints (PDF & MD) | 🧪 Interactive Gate Simulator & Reader | 📊 Reproducible Telemetry & Code Walkthroughs |
| :--- | :--- | :--- |
| [**English PDF (`Gameplayer-Triad-en.pdf`)**](paper/Gameplayer-Triad-en.pdf) · [Source](paper/Gameplayer-Triad-en.md)<br>[**中文论文 PDF (`Gameplayer-Triad-zh.pdf`)**](paper/Gameplayer-Triad-zh.pdf) · [源码](paper/Gameplayer-Triad-zh.md) | [**Open Live Interactive Site (`GitHub Pages`)**](https://ghoscro.github.io/gameplayer-triad/)<br>Test the 3-State Evidentiary Memory Gate live against whiffed attacks, dark frames, delayed barters & save reloads. | [**Empirical Report (`v1.0.0`)**](experiments/results/v1.0.0/EMPIRICAL_REPORT.md)<br>[**中文代码实录**](articles/case-study-zh.md) · [**English Walkthrough**](articles/case-study-en.md) |

---

## Core Findings (Audited & Reproducible in 0.2 Seconds)

![The Gameplayer Triad Empirical Results](experiments/results/v1.0.0/triad_empirical_chart.svg)

| Empirical Suite | Scope & Scale | Primary Result | Verification |
| :--- | :--- | :--- | :--- |
| **1. Open-World Survival Campaign** (*Mineclonia 0.124.1*) | `26,597` step dirs (`26,580` turns) · `322,264` SHA-256 frames · `32,412` events | Defeated Ender Dragon (airborne jump-slash at step `26,588`), returned alive at **Lv. 68 (`HP 20/20`)**; caught `10/207` delayed barters & gated dark counter (`82.08% → 96.98%` luminance). | [`campaign_telemetry_summary.json`](experiments/results/v1.0.0/campaign_telemetry_summary.json) |
| **2. 7-Hour Nether Latency Attribution** | Steps `17,869–21,211` (`3,340` verified turns, `25,200 s`) | 9B inference took only **`42m 43s` (`10.17%`)**; even **`0 ms` weak-model latency caps speedup at `1.11×`**, whereas `49.5%` turns were camera-only wandering (`< 0.12` blocks). | `python experiments/score_runs.py` |
| **3. Paired Cross-Game Memory Ablation** (*MiniWorld* & *Crafter*) | `80` exact seed-and-frame-matched pairs (`n=70` *MiniWorld*, `n=10` *Crafter*) | *MiniWorld*: **`35/70 (50.0%) → 42/70 (60.0%)`** (`+7` wins / `0` regressions, exact McNemar **`p = 0.0156`**, `-3.64%` motor inputs, `-0.56%` net VLM calls incl. `+60` reflections); All `80` pairs: **`52.5% → 62.5%` (`p = 0.0215`)**. | [`paired_memory_ablation.csv`](experiments/results/v1.0.0/paired_memory_ablation.csv) |
| **4. Linear Menu Head Negative Result vs. Continuous SASH** | `24,648`-param `pace.npz` (`n=582` tunnel, `n=29` OOD cliff) + `11` verified SASH probes & `3` sealed trials | `pace.npz` rises `54.6% → 89.2%` (`+34.5 pp`) in straight tunnels yet **collapses `72.4% → 37.9%` (`-34.5 pp`) on OOD 3D cliffs** (`78.3%` option-B menu bias); continuous SASH achieves **`3.91–4.86 Hz` (`23.5–29.2 slices/s`)** across `384 px` probes (`4.40–4.75 Hz`, `2/3` placed in sealed trials). | [`SPEC.md`](SPEC.md) · [`THREAT_MODEL.md`](THREAT_MODEL.md) |

---

## 30-Second Quickstart / 30 秒本地跑通单测、对抗门禁与统计复算

Zero third-party runtime dependencies (Python 3.10+ standard library only; verified by [`SBOM.json`](SBOM.json)) and zero network calls:

```bash
git clone https://github.com/Ghoscro/gameplayer-triad.git
cd gameplayer-triad

# 1. Run unit tests + all 11 normal & adversarial anti-poisoning conformance vectors
python -m unittest discover -s tests -v

# 2. Reproduce every McNemar p-value, piglin DP distribution, and 1.11x Amdahl bound
python experiments/score_runs.py

# 3. Verify zero-dependency CycloneDX 1.5 SBOM integrity
python scripts/generate_sbom.py --check

# 4. Run side-by-side protocol demos (Naive Action-Log Memory vs. Evidentiary Memory Gate)
python examples/run_all_demos.py
```

---

## Repository Navigation / 仓库导航

| Category | Path | Description |
| :--- | :--- | :--- |
| **Bilingual Preprints** | [`paper/Gameplayer-Triad-en.pdf`](paper/Gameplayer-Triad-en.pdf) · [`paper/Gameplayer-Triad-zh.pdf`](paper/Gameplayer-Triad-zh.pdf) | Typeset English & Chinese preprints + Markdown sources + BibTeX / RIS citations |
| **Engineering Case Studies** | [`articles/case-study-zh.md`](articles/case-study-zh.md) · [`articles/case-study-en.md`](articles/case-study-en.md) | Developer walkthroughs (*Why Game AI Amnesia Is Not a FLOP Bottleneck*) |
| **Formal Spec & Threat Model** | [`SPEC.md`](SPEC.md) · [`spec/conformance_vectors.json`](spec/conformance_vectors.json) · [`THREAT_MODEL.md`](THREAT_MODEL.md) | Asynchronous `GoalLease` state machine, 3-state evidentiary split, normal (`CV-01..05`) & adversarial (`ADV-01..06`) vectors |
| **Reference Protocol Engine** | [`src/gameplayer_triad/`](src/gameplayer_triad/) · [`tests/`](tests/) · [`examples/`](examples/) | Pure Python `EvidentiaryMemoryGate`, `DelayedSettlementLedger`, `DualLoopCoordinator`, `PreconditionGuard` |
| **Empirical Telemetry & Pre-Reg** | [`experiments/results/v1.0.0/`](experiments/results/v1.0.0/) · [`experiments/PREREGISTRATION.md`](experiments/PREREGISTRATION.md) | Paired ablation CSV, 26,597-step telemetry JSON, SVG chart, and pre-registered 5-cell ($N=8$/cell) MMORPG protocol |
| **Status & Audit Boundaries** | [`RESEARCH_STATUS.md`](RESEARCH_STATUS.md) · [`SECURITY.md`](SECURITY.md) | Explicit `L1/L2/L3` evidence stratification, unredacted 105-reload / 30-gap disclosure, and fair-play policy |

---

## Honest Boundaries & Audit Disclosures / 诚实边界与审计披露

1. **Checkpoint-assisted survival vs. single-life hardcore:** The 26,597-step *Mineclonia* campaign utilized `105` checkpoint reloads (`97` hot in-memory switches, `8` cold loads) and retained `30` early historical step continuity warnings prior to step `25,025` alongside `1,036` engine privilege-callback review rows. All numbers are disclosed unredacted in [`RESEARCH_STATUS.md`](RESEARCH_STATUS.md).
2. **Pre-registered MMORPG longitudinal benchmark remains unexecuted:** Beyond the `23`-step (`4`-burst, `21/21` verified visual delta) foreground feasibility probe that diagnosed synchronous handoff latency (`p50 = 2,787 ms`), the 5-cell ($N=8$ paired seeds/cell, `40` runs) Lv1–Lv10 longitudinal MMORPG benchmark in [`experiments/PREREGISTRATION.md`](experiments/PREREGISTRATION.md) is frozen prior to execution with zero synthetic numbers.
3. **AI collaboration disclosure:** Originated by **Wenyu.Yang/Micker**; OpenAI Codex and Google Antigravity assisted with runtime instrumentation, literature verification, statistical auditing, formal specification, and bilingual manuscript preparation.

---

## Cite This Work / 引用方式

```bibtex
@misc{Yang2026GameplayerTriad,
  author       = {Yang, Wenyu},
  title        = {{The Gameplayer Triad}: Long-Term Memory Gameplay via Strong Planners, Evidentiary Memory, and High-Framerate Small Models},
  year         = {2026},
  month        = dec,
  publisher    = {Zenodo},
  version      = {v1.0.0},
  doi          = {10.5281/zenodo.25432074},
  url          = {https://doi.org/10.5281/zenodo.25432074}
}
```
