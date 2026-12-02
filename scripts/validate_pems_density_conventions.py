#!/usr/bin/env python3
"""Validate PeMS 5-minute lane schema and produce a density sensitivity audit.

The official 5-minute schema has station fields followed by eight groups of
five lane fields: samples, flow, average occupancy, average speed, observed.
This audit checks the station totals against those lane fields and computes a
candidate mean lane density as lane flow (vehicles/5 min) * 12 / lane speed
(km/h). It does not claim that the paper's overlapping bands are uniquely
defined or that this is a replication of the paper's target.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

KMH_PER_MPH = 1 / 0.621371192237334
LANES = range(1, 9)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("processed_dir", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("reports/models/label_review"))
    ap.add_argument("--chunksize", type=int, default=100_000)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(args.processed_dir.glob("i5_d12_station_5min_*.csv.gz"))
    if not files:
        raise SystemExit(f"No monthly files under {args.processed_dir}")

    lane_cols = {field: [f"lane_{n}_{field}" for n in LANES]
                 for field in ("samples", "flow", "avg_speed", "observed")}
    usecols = ["timestamp", "station_id", "lane_type", "samples", "total_flow",
               "avg_speed", "percent_observed", *sum(lane_cols.values(), [])]
    rows = 0
    exact_sample_rows = 0
    flow_rows = 0
    obs_value_counts: dict[str, int] = {}
    sample_diff_sum = sample_diff_max = 0.0
    flow_diff_sum = flow_diff_max = 0.0
    sample_mismatch_rows = flow_mismatch_rows = 0
    density_valid = 0
    density_slight = density_moderate = density_severe = density_free = density_missing = 0
    speed_counts = {k: 0 for k in ("Free", "Slight", "Moderate", "Severe", "Missing")}
    joint_counts = {(d, s): 0 for d in ("<29", "29-37", "37-50", ">50", "Missing")
                    for s in ("Free", "Slight", "Moderate", "Severe", "Missing")}
    density_sum = density_count = 0.0

    for file in files:
        before_file = rows
        for df in pd.read_csv(file, usecols=usecols, chunksize=args.chunksize,
                              low_memory=False):
            df = df[df.lane_type.eq("ML")].copy()
            if df.empty:
                continue
            rows += len(df)
            samples = df[lane_cols["samples"]].apply(pd.to_numeric, errors="coerce")
            flow = df[lane_cols["flow"]].apply(pd.to_numeric, errors="coerce")
            speed = df[lane_cols["avg_speed"]].apply(pd.to_numeric, errors="coerce")
            observed = df[lane_cols["observed"]].apply(pd.to_numeric, errors="coerce")
            samples.columns = flow.columns = speed.columns = observed.columns = range(8)
            station_samples = pd.to_numeric(df.samples, errors="coerce")
            station_flow = pd.to_numeric(df.total_flow, errors="coerce")
            sum_samples = samples.sum(axis=1, min_count=1)
            sum_flow = flow.sum(axis=1, min_count=1)
            sample_diff = (sum_samples - station_samples).abs()
            flow_diff = (sum_flow - station_flow).abs()
            sample_diff_sum += float(sample_diff.sum())
            sample_diff_max = max(sample_diff_max, float(sample_diff.max()))
            sample_mismatch_rows += int(sample_diff.fillna(np.inf).ne(0).sum())
            flow_diff_sum += float(flow_diff.sum())
            flow_diff_max = max(flow_diff_max, float(flow_diff.max()))
            flow_mismatch_rows += int((flow_diff > 0.1).sum())
            exact_sample_rows += int(sample_diff.fillna(np.inf).eq(0).sum())
            flow_rows += int(np.isclose(sum_flow, station_flow, atol=0.1, rtol=0,
                                        equal_nan=False).sum())
            observed_values = observed.to_numpy().ravel()
            observed_values = observed_values[~pd.isna(observed_values)]
            vals, counts = np.unique(observed_values, return_counts=True)
            for val, count in zip(vals, counts):
                key = str(int(val) if float(val).is_integer() else val)
                obs_value_counts[key] = obs_value_counts.get(key, 0) + int(count)

            # The five-field groups are independently labeled by the corrected
            # parser. Average lane-level density across lanes with valid samples.
            lane_density = (flow * 12) / (speed * KMH_PER_MPH)
            eligible_lane = samples.gt(0) & flow.notna() & speed.gt(0)
            lane_density = lane_density.where(eligible_lane)
            density = lane_density.mean(axis=1)
            density_valid += int(density.notna().sum())
            density_sum += float(density.sum())
            density_count += int(density.notna().sum())
            v = pd.to_numeric(df.avg_speed, errors="coerce")
            q = pd.to_numeric(df.percent_observed, errors="coerce")
            # Paper's thresholds overlap. Apply explicit precedence only to make
            # counts reproducible; retain the raw density/speed cross-tab too.
            speed_state = pd.cut(v, [-np.inf, 40*0.621371192237334,
                                     64*0.621371192237334, 80*0.621371192237334,
                                     np.inf], labels=["Severe", "Moderate", "Slight", "Free"])
            dstate = pd.cut(density, [-np.inf, 29, 37, 50, np.inf],
                            labels=["<29", "29-37", "37-50", ">50"])
            candidate = pd.Series("Free", index=df.index, dtype="string")
            candidate = candidate.mask(density.gt(50) & v.lt(40*0.621371192237334), "Severe")
            candidate = candidate.mask(candidate.eq("Free") & density.ge(37) & density.le(50)
                                       & v.ge(24*0.621371192237334) & v.le(64*0.621371192237334), "Moderate")
            candidate = candidate.mask(candidate.eq("Free") & density.ge(29) & density.le(37)
                                       & v.ge(48*0.621371192237334) & v.le(80*0.621371192237334), "Slight")
            candidate = candidate.mask(density.isna() | v.isna(), "Missing")
            density_band = dstate.astype("string").fillna("Missing")
            sband = speed_state.astype("string").fillna("Missing")
            for (db, sb), count in pd.DataFrame({"d": density_band, "s": sband}).value_counts().items():
                joint_counts[(str(db), str(sb))] += int(count)
            for k, count in candidate[q.ge(90)].value_counts(dropna=False).items():
                if pd.notna(k):
                    if k == "Free": density_free += int(count)
                    elif k == "Slight": density_slight += int(count)
                    elif k == "Moderate": density_moderate += int(count)
                    elif k == "Severe": density_severe += int(count)
                    elif k == "Missing": density_missing += int(count)
            for k, count in speed_state[q.ge(90)].value_counts(dropna=False).items():
                key = "Missing" if pd.isna(k) else str(k)
                speed_counts[key] += int(count)
        print(f"scanned {file.name}: {rows-before_file:,} mainline rows", flush=True)

    summary = {
        "source_files": [p.name for p in files],
        "mainline_rows_scanned": rows,
        "lane_schema": "8 groups: samples, flow, avg_occupancy, avg_speed, observed",
        "station_sample_total_matches_lane_sum": exact_sample_rows,
        "station_total_flow_matches_lane_flow_sum_at_0_1_tolerance": flow_rows,
        "sample_total_abs_difference_mean": sample_diff_sum/rows if rows else None,
        "sample_total_abs_difference_max": sample_diff_max,
        "sample_total_mismatch_rows": sample_mismatch_rows,
        "flow_total_abs_difference_mean": flow_diff_sum/rows if rows else None,
        "flow_total_abs_difference_max": flow_diff_max,
        "flow_total_mismatch_rows_at_0_1_tolerance": flow_mismatch_rows,
        "lane_observed_value_counts": obs_value_counts,
        "candidate_density_valid_rows": density_valid,
        "candidate_density_valid_pct": 100*density_valid/rows if rows else None,
        "candidate_density_mean_veh_km_lane": density_sum/density_count if density_count else None,
        "candidate_density_method": "mean across lanes with samples>0 of lane_flow_veh_per_5min*12/lane_speed_kmh",
        "candidate_density_class_counts_quality90plus": {
            "Free": density_free, "Slight": density_slight,
            "Moderate": density_moderate, "Severe": density_severe,
            "Missing": density_missing,
        },
        "speed_only_class_counts_quality90plus": speed_counts,
        "limitations": [
            "Paper density/speed intervals overlap; severe-first precedence is explicit local policy.",
            "The density target is a station proxy formed by averaging available per-lane densities; it is not a paper replication.",
            "Counts are row-level descriptive counts, not t+15 classifier evaluation metrics.",
        ],
    }
    (args.out_dir / "pems_schema_density_validation.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    tab = pd.DataFrame([{"density_band": d, "speed_band": s, "rows": n}
                        for (d, s), n in joint_counts.items()])
    tab.to_csv(args.out_dir / "pems_density_speed_cross_tab.csv", index=False)
    pd.DataFrame([
        {"target": "Paper-convention candidate, quality >=90%", "class": k, "rows": n}
        for k, n in summary["candidate_density_class_counts_quality90plus"].items()
    ] + [
        {"target": "Speed-only proxy, quality >=90%", "class": k, "rows": n}
        for k, n in speed_counts.items()
    ]).to_csv(args.out_dir / "pems_density_vs_speed_proxy_counts.csv", index=False)
    counts = summary["candidate_density_class_counts_quality90plus"]
    density_missing_quality = counts["Missing"]
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    names = ["Free", "Slight", "Moderate", "Severe", "Missing"]
    values = [counts[n] for n in names[:4]] + [density_missing_quality]
    bars = ax.bar(names, values, color=["#64748b", "#0ea5e9", "#f59e0b", "#dc2626", "#cbd5e1"])
    ax.set_yscale("log"); ax.set_ylabel("Rows (log scale)")
    ax.set_title("Candidate density-plus-speed labels, rows with ≥90% observed")
    ax.bar_label(bars, labels=[f"{v:,}" for v in values], padding=3, fontsize=9)
    ax.grid(axis="y", alpha=.2)
    fig.savefig(args.out_dir / "pems_density_validated_schema_counts.png", dpi=180)
    plt.close(fig)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
