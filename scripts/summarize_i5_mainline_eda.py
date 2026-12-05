"""Summarize January-August mainline-only temporal, hotspot and relationship EDA."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/d12_i5_2026-01_to_2026-09"
OUT = ROOT / "reports/eda/overview"
INVENTORY = OUT / "station_inventory_validation.csv"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with INVENTORY.open(encoding="utf-8-sig", newline="") as f:
        metadata = {r["station_id"]: r for r in csv.DictReader(f)
                    if r["station_type"] == "Mainline" and r["validation"] == "match"}
    stations = set(metadata)

    total: dict[tuple, list[float]] = {}
    station: dict[tuple, list[float]] = {}
    bins: dict[str, list[float]] = {}
    low_parts: list[pd.DataFrame] = []
    speed_samples: list[np.ndarray] = []
    n_rows = n_qualified = n_speed = 0
    thresholds = (30, 35, 40, 50)
    counts = {t: 0 for t in thresholds}
    usecols = ["timestamp", "station_id", "direction", "lane_type", "percent_observed",
               "total_flow", "avg_occupancy", "avg_speed"]

    for month in range(1, 9):
        name = f"2026-{month:02d}"
        path = DATA / f"i5_d12_station_5min_{name}.csv.gz"
        for chunk in pd.read_csv(path, usecols=usecols, dtype={"station_id": str},
                                 compression="gzip", chunksize=300_000):
            chunk = chunk.loc[chunk.station_id.isin(stations) & chunk.lane_type.eq("ML")].copy()
            n_rows += len(chunk)
            obs = pd.to_numeric(chunk.percent_observed, errors="coerce")
            speed = pd.to_numeric(chunk.avg_speed, errors="coerce")
            good = obs.ge(90) & speed.notna()
            q = chunk.loc[good, ["timestamp", "station_id", "direction", "total_flow", "avg_occupancy"]].copy()
            q["speed"] = speed.loc[good].to_numpy()
            q["flow"] = pd.to_numeric(q.total_flow, errors="coerce")
            q["occupancy"] = pd.to_numeric(q.avg_occupancy, errors="coerce")
            q["timestamp"] = pd.to_datetime(q.timestamp, format="%m/%d/%Y %H:%M:%S", errors="coerce")
            q = q.dropna(subset=["timestamp", "speed"])
            q["hour"] = q.timestamp.dt.hour
            q["weekday"] = q.timestamp.dt.weekday
            q["month"] = name
            n_qualified += len(q)
            n_speed += int(speed.notna().sum())
            if not q.empty:
                # Chunk aggregates are merged by adding sums and counts.
                for keys, group in q.groupby(["month", "direction", "hour", "weekday"], observed=True):
                    item = total.setdefault(keys, [0.0] * 6)
                    item[0] += group.speed.sum(); item[1] += group.speed.count()
                    item[2] += group.flow.sum(skipna=True); item[3] += group.flow.count()
                    item[4] += group.occupancy.sum(skipna=True); item[5] += group.occupancy.count()
                for sid, group in q.groupby(["station_id", "direction"], observed=True):
                    item = station.setdefault(sid, [0.0] * (2 + len(thresholds)))
                    item[0] += group.speed.sum(); item[1] += group.speed.count()
                    for i, threshold in enumerate(thresholds):
                        item[2+i] += int(group.speed.le(threshold).sum())
                labels = pd.cut(q.speed, [-np.inf,30,50,65,np.inf], right=False,
                                labels=["<30", "30-50", "50-65", ">=65"])
                for label, group in q.assign(speed_band=labels).groupby("speed_band", observed=True):
                    item = bins.setdefault(str(label), [0.0] * 6)
                    item[0] += group.speed.count()
                    item[1] += group.flow.sum(skipna=True); item[2] += group.flow.count()
                    item[3] += group.occupancy.sum(skipna=True); item[4] += group.occupancy.count()
                speed_samples.append(q.loc[::20, ["speed", "flow", "occupancy"]].to_numpy(dtype=float))
                low = q.loc[q.speed.le(35), ["timestamp", "station_id", "direction", "speed"]]
                if not low.empty: low_parts.append(low)
        print(f"Scanned mainline {name}", flush=True)

    # Temporal summaries: hour and weekday/weekend, per direction and month.
    temporal = []
    for (month, direction, hour, weekday), vals in total.items():
        temporal.append({"month": month, "direction": direction, "hour": hour,
                         "day_type": "weekend" if weekday >= 5 else "weekday",
                         "speed_mean_mph": vals[0]/vals[1] if vals[1] else None,
                         "flow_mean": vals[2]/vals[3] if vals[3] else None,
                         "occupancy_mean": vals[4]/vals[5] if vals[5] else None,
                         "n": int(vals[1])})
    pd.DataFrame(temporal).to_csv(OUT / "mainline_jan_aug_temporal.csv", index=False)

    hotspots = []
    for (sid, direction), vals in station.items():
        meta = metadata.get(sid, {})
        hotspots.append({"station_id": sid, "direction": direction,
                         "postmile_absolute": meta.get("postmile_absolute"),
                         "station_name": meta.get("station_name"), "qualified_rows": int(vals[1]),
                         "mean_speed_mph": vals[0]/vals[1] if vals[1] else None,
                         **{f"share_speed_le_{t}_mph": vals[2+i]/vals[1] if vals[1] else None
                            for i,t in enumerate(thresholds)},
                         **{f"count_speed_le_{t}_mph": int(vals[2+i]) for i,t in enumerate(thresholds)}})
    hot = pd.DataFrame(hotspots)
    if not hot.empty:
        hot = hot.sort_values(["share_speed_le_35_mph", "count_speed_le_35_mph"], ascending=False)
    hot.to_csv(OUT / "mainline_jan_aug_hotspots.csv", index=False)

    episodes = []
    if low_parts:
        low = pd.concat(low_parts, ignore_index=True).sort_values(["station_id", "direction", "timestamp"])
        keys = ["station_id", "direction"]
        gap = low.groupby(keys, sort=False).timestamp.diff()
        low["episode"] = gap.ne(pd.Timedelta(minutes=5)).groupby([low[k] for k in keys]).cumsum()
        for (sid, direction, episode), group in low.groupby(keys+["episode"], sort=False):
            duration = len(group)*5
            episodes.append({"station_id": sid, "direction": direction, "start": group.timestamp.iloc[0],
                             "end": group.timestamp.iloc[-1], "duration_min": duration,
                             "mean_speed_mph": group.speed.mean(), "min_speed_mph": group.speed.min()})
    ep = pd.DataFrame(episodes)
    ep.to_csv(OUT / "mainline_jan_aug_episodes_le35.csv", index=False)
    if not ep.empty:
        ep_summary = ep.groupby(["station_id", "direction"], as_index=False).agg(
            episodes_le35=("duration_min", "size"),
            episodes_le35_ge15min=("duration_min", lambda x: int(x.ge(15).sum())),
            median_episode_min=("duration_min", "median"),
            max_episode_min=("duration_min", "max"))
        hot = hot.merge(ep_summary, on=["station_id", "direction"], how="left")
        hot.to_csv(OUT / "mainline_jan_aug_hotspots.csv", index=False)

    sample = np.concatenate(speed_samples) if speed_samples else np.empty((0,3))
    correlations = pd.DataFrame(sample, columns=["speed", "flow", "occupancy"]).corr(method="pearson")
    bin_rows = [{"speed_band_mph": key, "rows": int(v[0]), "mean_flow": v[1]/v[2] if v[2] else None,
                 "mean_occupancy": v[3]/v[4] if v[4] else None} for key,v in bins.items()]
    pd.DataFrame(bin_rows).to_csv(OUT / "mainline_jan_aug_speed_relationship_bins.csv", index=False)
    result = {
        "cohort": "matched District 12 I-5 ML stations, both directions",
        "period": "2026-01 through 2026-08",
        "source_rows": int(n_rows), "rows_percent_observed_ge90_and_speed_valid": int(n_qualified),
        "station_count": len(stations), "thresholds_mph": list(thresholds),
        "qualified_threshold_counts": {str(t): int(sum(v[2+i] for v in station.values()))
                                        for i,t in enumerate(thresholds)},
        "speed_flow_occupancy_correlations_sample_every_20th_qualified_row": correlations.to_dict(),
        "episodes_le35_count": len(ep),
        "episodes_le35_at_least_15min": int(ep.duration_min.ge(15).sum()) if not ep.empty else 0,
        "episodes_le35_median_minutes": float(ep.duration_min.median()) if not ep.empty else None,
        "episodes_le35_p90_minutes": float(ep.duration_min.quantile(.9)) if not ep.empty else None,
        "episodes_le35_max_minutes": int(ep.duration_min.max()) if not ep.empty else None,
    }
    (OUT / "mainline_jan_aug_eda_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote mainline EDA to {OUT}", flush=True)


if __name__ == "__main__":
    main()
