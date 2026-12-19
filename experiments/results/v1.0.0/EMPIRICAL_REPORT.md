# Empirical Report (`v1.0.0`) — Audited Telemetry & Paired Ablation Ledger

All statistics below are verified deterministically by `python experiments/score_runs.py` from `paired_memory_ablation.csv` and `campaign_telemetry_summary.json`.

![Empirical Chart](triad_empirical_chart.svg)

## 1. Paired Cross-Environment Memory Reflection (`N = 80` Exact Seed/Frame Pairs)

| Cohort | Game & Task | Pairs | Baseline 9B | + Triad Reflection | `+Win / -Reg` | Exact 2-Sided McNemar $p$ |
| :--- | :--- | ---: | :---: | :---: | :---: | :---: |
| `MW-700-749` | *MiniWorld* `GotoRed` (`700–749`) | `50` | `23/50 (46.0%)` | **`28/50 (56.0%)`** | `+5 / -0` | `0.0625` (`p_one = 0.0312`) |
| `MW-300-319` | *MiniWorld* `GotoRed` (`300–319`) | `20` | `12/20 (60.0%)` | **`14/20 (70.0%)`** | `+2 / -0` | `0.5000` (`p_one = 0.2500`) |
| **MiniWorld Combined** | **All 3D Navigation** | **`70`** | `35/70 (50.0%)` | **`42/70 (60.0%)`** | **`+7 / -0`** | **`0.015625`** |
| `CR-030-039` | *Crafter* `MakeWorkbench` (`30–39`) | `10` | `7/10 (70.0%)` | **`8/10 (80.0%)`** | `+2 / -1` (`Seed 34`) | `1.0000` |
| **All Paired Tasks** | **Combined** | **`80`** | `42/80 (52.5%)` | **`50/80 (62.5%)`** | **`+9 / -1`** | **`0.021484`** |

## 2. 26,597-Step *Mineclonia 0.124.1* Campaign & 7-Hour Nether Bottleneck Summary

- **Full Survival Campaign:** `26,597` step directories (`26,580` executed turns: `8,066` Overworld, `18,000` Nether, `514` The End), `322,264` SHA-256-verified frames, `32,412` engine event rows, `653.05 ms` median resident 8-bit 9B round-trip (`5.395 h` total inference), Ender Dragon slain via airborne jump-slash at step `26,588`, returned alive at Level `68` (`HP 20/20`, `Food 20/20`) at step `26,597`.
- **7-Hour Nether Attribution (`steps 17,869–21,211`, `3,340` verified turns):** 9B inference consumed `2,563 s` (`42m 43s` = `10.17%`), bounding hypothetical `0 ms` weak-model speedup to **`1.11×`**, whereas pure camera-only rotations (`< 0.12` blocks) accounted for `1,652 / 3,340` turns (**`49.5%`**).
- **Unredacted Audit Disclosures:** `105` checkpoint reloads (`97` hot / `8` cold), `30` early historical step audit exceptions prior to step `25,025`, and `1,036` engine privilege-callback review entries.
