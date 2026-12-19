"""Reproduces every statistical claim, exact McNemar p-value, binomial pearl distribution,
reflection query accounting, and Amdahl latency bound reported in the Gameplayer Triad paper.

Zero third-party dependencies (Python 3.10+ standard library only).
"""

from __future__ import annotations

import csv
import json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "experiments" / "results" / "v1.0.0"


def exact_mcnemar_two_sided(b_wins: int, c_regressions: int) -> float:
    """Exact two-sided binomial McNemar p-value on discordant pairs."""
    n = b_wins + c_regressions
    if n == 0:
        return 1.0
    k = min(b_wins, c_regressions)
    tail = sum(comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def exact_mcnemar_one_sided(b_wins: int, c_regressions: int) -> float:
    """Exact one-sided directional binomial McNemar p-value (P[X >= b_wins])."""
    n = b_wins + c_regressions
    if n == 0:
        return 1.0
    return sum(comb(n, i) for i in range(b_wins, n + 1)) / (2 ** n)


def piglin_pearl_dp(trades: int, target_pearls: int) -> float:
    """Exact dynamic-programming distribution for Mineclonia piglin pearl drops:
    P(no drop) = 479/489; P(+q pearls) = 2/489 for q in {2, 3, 4, 5, 6}.
    """
    p_miss = 479.0 / 489.0
    p_each = 2.0 / 489.0
    dist = {0: 1.0}
    for _ in range(trades):
        nxt: dict[int, float] = {}
        for cur, prob in dist.items():
            c_miss = min(target_pearls, cur)
            nxt[c_miss] = nxt.get(c_miss, 0.0) + prob * p_miss
            for q in (2, 3, 4, 5, 6):
                c_hit = min(target_pearls, cur + q)
                nxt[c_hit] = nxt.get(c_hit, 0.0) + prob * p_each
        dist = nxt
    return dist.get(target_pearls, 0.0)


def main() -> None:
    csv_path = RESULTS_DIR / "paired_memory_ablation.csv"
    json_path = RESULTS_DIR / "campaign_telemetry_summary.json"

    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    telemetry = json.loads(json_path.read_text(encoding="utf-8"))

    print("=== 1. Paired Cross-Environment Memory Reflection Ablation ===")
    mw_pairs = mw_base = mw_triad = mw_gain = mw_reg = mw_in_base = mw_in_triad = mw_extra = 0
    total_pairs = total_base = total_triad = total_gain = total_reg = total_in_base = total_in_triad = total_extra = 0

    for r in rows:
        pairs = int(r["pairs"])
        b_succ = int(r["baseline_successes"])
        t_succ = int(r["triad_successes"])
        gain = int(r["gained_count"])
        reg = int(r["regressed_count"])
        in_b = int(r["baseline_play_inputs"])
        in_t = int(r["triad_play_inputs"])
        extra = int(r["extra_strategy_choices"])
        assert t_succ - b_succ == gain - reg, f"Accounting mismatch in {r['cohort_id']}"

        p2 = exact_mcnemar_two_sided(gain, reg)
        p1 = exact_mcnemar_one_sided(gain, reg)
        print(
            f"  {r['cohort_id']:<12} ({r['environment']:<9} n={pairs:>2}): "
            f"{b_succ:>2}/{pairs} ({100*b_succ/pairs:5.1f}%) -> {t_succ:>2}/{pairs} ({100*t_succ/pairs:5.1f}%) | "
            f"+{gain}/-{reg} | motor {in_b}->{in_t} (+{extra} reflect) | McNemar p_two={p2:.4f}, p_one={p1:.4f}"
        )

        total_pairs += pairs
        total_base += b_succ
        total_triad += t_succ
        total_gain += gain
        total_reg += reg
        total_in_base += in_b
        total_in_triad += in_t
        total_extra += extra
        if r["environment"] == "MiniWorld":
            mw_pairs += pairs
            mw_base += b_succ
            mw_triad += t_succ
            mw_gain += gain
            mw_reg += reg
            mw_in_base += in_b
            mw_in_triad += in_t
            mw_extra += extra

    mw_p2 = exact_mcnemar_two_sided(mw_gain, mw_reg)
    all_p2 = exact_mcnemar_two_sided(total_gain, total_reg)
    assert mw_pairs == 70 and mw_base == 35 and mw_triad == 42 and mw_gain == 7 and mw_reg == 0
    assert mw_extra == 60 and total_extra == 72
    assert abs(mw_p2 - 0.015625) < 1e-9
    mw_vlm_calls = mw_in_triad + mw_extra
    total_vlm_calls = total_in_triad + total_extra
    print(
        f"  MiniWorld Combined (n={mw_pairs}): {mw_base}/{mw_pairs} (50.0%) -> {mw_triad}/{mw_pairs} (60.0%) | "
        f"+{mw_gain}/-{mw_reg} | exact two-sided McNemar p = {mw_p2:.6f} | "
        f"motor inputs {mw_in_base} -> {mw_in_triad} ({100*(mw_in_triad-mw_in_base)/mw_in_base:+.2f}%), "
        f"total VLM calls {mw_in_base} -> {mw_vlm_calls} ({100*(mw_vlm_calls-mw_in_base)/mw_in_base:+.2f}%)"
    )
    print(
        f"  All Paired Tasks   (n={total_pairs}): {total_base}/{total_pairs} ({100*total_base/total_pairs:.1f}%) -> "
        f"{total_triad}/{total_pairs} ({100*total_triad/total_pairs:.1f}%) | "
        f"+{total_gain}/-{total_reg} | exact two-sided McNemar p = {all_p2:.6f} | "
        f"motor inputs {total_in_base} -> {total_in_triad} ({100*(total_in_triad-total_in_base)/total_in_base:+.2f}%), "
        f"total VLM calls {total_in_base} -> {total_vlm_calls} ({100*(total_vlm_calls-total_in_base)/total_in_base:+.2f}%)"
    )

    print("\n=== 2. Seven-Hour Nether Wall-Clock & Amdahl Zero-Latency Bound ===")
    w = telemetry["nether_7h_bottleneck_window"]
    total_s = w["total_window_seconds"]
    model_s = w["weak_model_roundtrip_seconds"]
    zero_lat_s = total_s - model_s
    speedup_cap = total_s / zero_lat_s
    cam_ratio = w["pure_camera_rotation_steps"] / w["verified_complete_receipts"]
    b_bias = w["option_b_selections"] / w["binary_choices_in_window"]
    assert round(speedup_cap, 2) == 1.11
    assert round(100 * cam_ratio, 1) == 49.5
    print(
        f"  Total window: {total_s}s (7h00m), 9B round-trip: {model_s}s (42m43s, {100*model_s/total_s:.2f}%) -> "
        f"0ms inference ceiling = {speedup_cap:.2f}x ({zero_lat_s/3600:.2f}h)"
    )
    print(
        f"  Camera-only turns: {w['pure_camera_rotation_steps']}/{w['verified_complete_receipts']} ({100*cam_ratio:.1f}%) | "
        f"Binary option-B bias: {w['option_b_selections']}/{w['binary_choices_in_window']} ({100*b_bias:.1f}%)"
    )

    print("\n=== 3. Exact Piglin Pearl Barter Distribution (10/489 drop rate, 2..6 pearls) ===")
    expected_per_48 = 48.0 * (10.0 / 489.0) * 4.0
    p0_at_18 = (479.0 / 489.0) ** 18
    p12_at_48 = piglin_pearl_dp(48, 12)
    p12_at_160 = piglin_pearl_dp(160, 12)
    p12_at_300 = piglin_pearl_dp(300, 12)
    assert round(expected_per_48, 2) == 3.93
    assert round(100 * p0_at_18, 2) == 68.94
    assert round(100 * p12_at_48, 2) == 5.68
    assert round(100 * p12_at_160, 2) == 54.05
    assert round(100 * p12_at_300, 2) == 90.47
    print(
        f"  Mean pearls/48 = {expected_per_48:.2f} | P(0 pearls | 18) = {100*p0_at_18:.2f}% | "
        f"P(>=12 | 48) = {100*p12_at_48:.2f}% | P(>=12 | 160) = {100*p12_at_160:.2f}% | "
        f"P(>=12 | 300) = {100*p12_at_300:.2f}%"
    )

    print("\n=== 4. Linear Letter Head (pace.npz) & Native SASH Summary ===")
    ab = telemetry["linear_adapter_ablation_pace_npz"]
    tun = ab["in_domain_tunnel_6912_9704"]
    cliff = ab["ood_failures"]["cliff_descent_11284_11481"]
    in_base = 100 * tun["base_forward_agreement"] / tun["active_choices"]
    in_ad = 100 * tun["adapted_forward_agreement"] / tun["active_choices"]
    cl_base = 100 * cliff["base_correct"] / cliff["n"]
    cl_ad = 100 * cliff["adapted_correct"] / cliff["n"]
    sash = telemetry["native_sash_continuous_control"]
    assert len(sash["all_verified_runs"]) == 11 and len(sash["sealed_torch_canopy_trials"]) == 3
    print(
        f"  In-domain tunnel (n={tun['active_choices']}): {tun['base_forward_agreement']}/{tun['active_choices']} "
        f"({in_base:.1f}%) -> {tun['adapted_forward_agreement']}/{tun['active_choices']} ({in_ad:.1f}%, +{in_ad-in_base:.1f} pp)"
    )
    print(
        f"  OOD cliff steps  (n={cliff['n']}):  {cliff['base_correct']}/{cliff['n']} "
        f"({cl_base:.1f}%) -> {cliff['adapted_correct']}/{cliff['n']} ({cl_ad:.1f}%, {cl_ad-cl_base:+.1f} pp)"
    )
    print(
        f"  Verified SASH runs: {len(sash['all_verified_runs'])} probes (384px: 3.91-4.86 Hz) + "
        f"{len(sash['sealed_torch_canopy_trials'])} sealed canopy trials (4.40-4.75 Hz, 2/3 placed)"
    )

    print("\nALL REPRODUCIBILITY ASSERTIONS PASSED.")


if __name__ == "__main__":
    main()
