"""Binary 15-minute I-5 congestion classifiers (the proposal's original target).

The proposal asked: "will this road section be congested 15 minutes ahead?"
This script answers that directly with a binary label:

    Congested     = station average speed at t+15 <= THRESHOLD mph (default 35)
    Not congested = station average speed at t+15 >  THRESHOLD mph

It is self-contained and mirrors train_i5_d12_congestion_classifiers.py so the
results are comparable with the four-class proxy run:
  * same District 12 inventory-matched mainline (ML) cohort,
  * same 17 features, 90% observed rule and exact five-minute continuity check,
  * same chronological split (train Jan-May, validation June, test Jul-Aug),
  * same seed and sampling order, so the 300,000-row training sample contains
    the same station-time windows as the four-class run (only labels differ),
  * validation and test are scored on EVERY eligible window.

Models: persistence (current speed <= threshold carried forward), Logistic
Regression, Random Forest, HistGradientBoosting. Each learned model is reported
at the default 0.5 probability cut-off and, unless --no-tune is given, at a cut-off
chosen ONLY on the validation split to maximise Congested-class F1
("<model>_valtuned"). The test split is never used for any choice.

Usage (from the project root):

    python train_i5_d12_congestion_binary.py                      # <= 35 mph
    python train_i5_d12_congestion_binary.py --threshold-mph 30   # sensitivity
    python train_i5_d12_congestion_binary.py --threshold-mph 40   # sensitivity

Each threshold writes to its own folder, so runs do not overwrite each other.
Peak memory is roughly 0.5 GB (validation and test windows are held in memory so
the data are scanned once).
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SCRIPT_PATH = Path(__file__).resolve()
DEFAULT_ROOT = (SCRIPT_PATH.parent if (SCRIPT_PATH.parent / "data").is_dir()
                else SCRIPT_PATH.parents[1])
DATA_SUBDIR = "data/processed/d12_i5_2026-01_to_2026-09"
INVENTORY_SUBPATH = "reports/eda/overview/station_inventory_validation.csv"
MONTHS = tuple(f"2026-{m:02d}" for m in range(1, 9))
TRAIN_END = datetime(2026, 6, 1)
VALID_END = datetime(2026, 7, 1)
TEST_END = datetime(2026, 9, 1)
QUALITY_MIN = 90.0
SEED = 42
TRAIN_CAP = 300_000
TEST_SAMPLE_CAP = 150_000
CHUNK_ROWS = 500_000
PREDICT_BATCH = 250_000
STATES = ("NotCongested", "Congested")
FEATURES = [
    "speed_now_mph", "speed_lag_5m_mph", "speed_lag_10m_mph", "speed_lag_15m_mph",
    "flow_now_5m", "flow_lag_5m", "occupancy_now", "occupancy_lag_5m",
    "absolute_postmile", "is_southbound", "hour_sin", "hour_cos",
    "weekday_sin", "weekday_cos", "is_weekend", "month_sin", "month_cos",
]
SOUTH_COL = FEATURES.index("is_southbound")
EPOCH = pd.Timestamp("1970-01-01")


class TrainReservoir:
    """Uniform deterministic reservoir (same logic as the four-class script)."""

    def __init__(self, cap: int, n_features: int, rng: random.Random):
        self.cap, self.rng = cap, rng
        self.n_seen = 0
        self.n_kept = 0
        self.x = np.empty((cap, n_features), dtype=np.float32)
        self.y = np.empty(cap, dtype=np.int8)
        self.keys = np.empty(cap, dtype=np.float64)

    def add_batch(self, features, target):
        n = len(target)
        if not n:
            return
        self.n_seen += n
        keys = np.asarray([self.rng.random() for _ in range(n)], dtype=np.float64)
        if n > self.cap:
            selected = np.argpartition(keys, -self.cap)[-self.cap:]
            keys, features, target = keys[selected], features[selected], target[selected]
        all_keys = np.concatenate((self.keys[:self.n_kept], keys))
        all_x = np.concatenate((self.x[:self.n_kept], features), axis=0)
        all_y = np.concatenate((self.y[:self.n_kept], target))
        keep = min(self.cap, len(all_keys))
        chosen = np.argpartition(all_keys, -keep)[-keep:]
        self.n_kept = keep
        self.keys[:keep] = all_keys[chosen]
        self.x[:keep] = all_x[chosen]
        self.y[:keep] = all_y[chosen]


def load_mainline_metadata(inventory: Path):
    metadata = {}
    with inventory.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["station_type"] == "Mainline" and row["validation"] == "match":
                metadata[row["station_id"]] = row
    if not metadata:
        raise RuntimeError(f"No matched mainline metadata found in {inventory}")
    return metadata


def congested(speed_mph, threshold_mph: float) -> np.ndarray:
    """1 = congested (speed <= threshold), 0 = not congested."""
    return (np.asarray(speed_mph, dtype=np.float64) <= threshold_mph).astype(np.int8)


def iter_examples(data_dir: Path, station_meta, postmiles, station_codes, threshold_mph):
    """Yield eligible windows per split: x, y, persistence, origin seconds, station code."""
    mainline_ids = set(station_meta)
    usecols = ["timestamp", "station_id", "direction", "lane_type", "percent_observed",
               "total_flow", "avg_occupancy", "avg_speed"]
    dtypes = {"timestamp": str, "station_id": str, "direction": str, "lane_type": str,
              "percent_observed": "float32", "total_flow": "float32",
              "avg_occupancy": "float32", "avg_speed": "float32"}
    delta = pd.Timedelta(minutes=5)
    for month in MONTHS:
        path = data_dir / f"i5_d12_station_5min_{month}.csv.gz"
        if not path.exists():
            continue
        print(f"Scanning {month}...", flush=True)
        carry = None
        chunk_number = 0
        for chunk in pd.read_csv(path, usecols=usecols, dtype=dtypes,
                                 chunksize=CHUNK_ROWS, compression="gzip", low_memory=False):
            chunk_number += 1
            print(f"  {month} chunk {chunk_number}", flush=True)
            selected = chunk.loc[chunk["station_id"].isin(mainline_ids)
                                 & chunk["lane_type"].eq("ML")].copy()
            if selected.empty:
                continue
            selected["timestamp"] = pd.to_datetime(
                selected["timestamp"], format="%m/%d/%Y %H:%M:%S", errors="coerce")
            selected = selected.loc[selected["timestamp"].notna()]
            if selected.empty:
                continue
            combined = pd.concat(([carry] if carry is not None else []) + [selected],
                                 ignore_index=True)
            groups = combined.groupby("station_id", sort=False, observed=True)
            lagged = {f"{col}_{lag}": groups[col].shift(lag)
                      for col in ("timestamp", "percent_observed", "total_flow",
                                  "avg_occupancy", "avg_speed")
                      for lag in range(1, 7)}
            continuous = pd.Series(True, index=combined.index)
            for lag in range(1, 7):
                continuous &= (combined["timestamp"] - lagged[f"timestamp_{lag}"]).eq(delta * lag)
            origin = lagged["timestamp_3"]
            target_time = combined["timestamp"]
            eligible = continuous.copy()
            for lag in (3, 4, 5, 6):
                eligible &= lagged[f"percent_observed_{lag}"].ge(QUALITY_MIN)
                eligible &= lagged[f"avg_speed_{lag}"].notna()
            eligible &= combined["percent_observed"].ge(QUALITY_MIN)
            eligible &= combined["avg_speed"].notna()
            eligible &= lagged["total_flow_3"].notna() & lagged["total_flow_4"].notna()
            eligible &= lagged["avg_occupancy_3"].notna() & lagged["avg_occupancy_4"].notna()

            hour = origin.dt.hour + origin.dt.minute / 60.0
            dow = origin.dt.weekday
            month_angle = 2.0 * np.pi * (origin.dt.month - 1) / 12.0
            features = pd.DataFrame({
                "speed_now_mph": lagged["avg_speed_3"],
                "speed_lag_5m_mph": lagged["avg_speed_4"],
                "speed_lag_10m_mph": lagged["avg_speed_5"],
                "speed_lag_15m_mph": lagged["avg_speed_6"],
                "flow_now_5m": lagged["total_flow_3"],
                "flow_lag_5m": lagged["total_flow_4"],
                "occupancy_now": lagged["avg_occupancy_3"],
                "occupancy_lag_5m": lagged["avg_occupancy_4"],
                "absolute_postmile": combined["station_id"].map(postmiles),
                "is_southbound": combined["direction"].eq("S").astype("float32"),
                "hour_sin": np.sin(2.0 * np.pi * hour / 24.0),
                "hour_cos": np.cos(2.0 * np.pi * hour / 24.0),
                "weekday_sin": np.sin(2.0 * np.pi * dow / 7.0),
                "weekday_cos": np.cos(2.0 * np.pi * dow / 7.0),
                "is_weekend": dow.ge(5).astype("float32"),
                "month_sin": np.sin(month_angle),
                "month_cos": np.cos(month_angle),
            }, index=combined.index)[FEATURES]

            split_masks = {
                "train": eligible & origin.lt(TRAIN_END) & target_time.lt(TRAIN_END),
                "validation": eligible & origin.ge(TRAIN_END) & target_time.lt(VALID_END),
                "test": eligible & origin.ge(VALID_END) & target_time.lt(TEST_END),
            }
            for split, mask in split_masks.items():
                if not mask.any():
                    continue
                subset = features.loc[mask]
                finite = np.isfinite(subset.to_numpy(dtype=np.float32)).all(axis=1)
                if not finite.any():
                    continue
                positions = subset.index.to_numpy()[finite]
                x = subset.iloc[np.flatnonzero(finite)].to_numpy(dtype=np.float32)
                y = congested(combined.loc[positions, "avg_speed"].to_numpy(dtype=np.float32),
                              threshold_mph)
                current = lagged["avg_speed_3"].loc[positions].to_numpy(dtype=np.float32)
                persistence = congested(current, threshold_mph)
                seconds = ((origin.loc[positions] - EPOCH) // pd.Timedelta(seconds=1)
                           ).to_numpy(dtype=np.int64)
                codes = combined.loc[positions, "station_id"].map(station_codes
                                                                  ).to_numpy(dtype=np.int32)
                yield split, x, y, persistence, seconds, codes
            carry = combined.groupby("station_id", sort=False, group_keys=False,
                                     observed=True).tail(6).copy()


def make_models():
    return {
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(C=1.0, class_weight="balanced", max_iter=300,
                               solver="lbfgs", random_state=SEED)),
        "random_forest": RandomForestClassifier(
            n_estimators=200, min_samples_leaf=5, max_features="sqrt",
            class_weight="balanced_subsample", n_jobs=-1, random_state=SEED),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            learning_rate=0.08, max_iter=100, max_leaf_nodes=31, max_bins=127,
            l2_regularization=1.0, early_stopping=False, random_state=SEED),
    }


def predict_scores(model, x: np.ndarray) -> np.ndarray:
    """P(congested), computed in batches to bound memory."""
    out = np.empty(len(x), dtype=np.float32)
    for start in range(0, len(x), PREDICT_BATCH):
        out[start:start + PREDICT_BATCH] = model.predict_proba(
            x[start:start + PREDICT_BATCH])[:, 1]
    return out


def confusion_counts(y, pred):
    y, pred = y.astype(bool), pred.astype(bool)
    return (int((~y & ~pred).sum()), int((~y & pred).sum()),
            int((y & ~pred).sum()), int((y & pred).sum()))  # tn, fp, fn, tp


def metrics_from_counts(tn, fp, fn, tp):
    n = tn + fp + fn + tp

    def ratio(a, b):
        return a / b if b else 0.0

    precision, recall = ratio(tp, tp + fp), ratio(tp, tp + fn)
    specificity, neg_precision = ratio(tn, tn + fp), ratio(tn, tn + fn)
    f1 = ratio(2 * precision * recall, precision + recall)
    neg_f1 = ratio(2 * neg_precision * specificity, neg_precision + specificity)
    return {"rows": n, "accuracy": ratio(tp + tn, n),
            "balanced_accuracy": (recall + specificity) / 2,
            "precision": precision, "recall": recall, "f1": f1,
            "macro_f1": (f1 + neg_f1) / 2, "specificity": specificity,
            "tn": tn, "fp": fp, "fn": fn, "tp": tp, "congested_support": tp + fn}


def full_metrics(y, pred, score=None):
    result = metrics_from_counts(*confusion_counts(y, pred))
    if score is not None and 0 < int(y.sum()) < len(y):
        result["roc_auc"] = float(roc_auc_score(y, score))
        result["average_precision"] = float(average_precision_score(y, score))
    return result


def best_f1_cutoff(y, score) -> float:
    """Probability cut-off that maximises Congested-class F1 (validation only)."""
    precision, recall, cutoffs = precision_recall_curve(y, score)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    return float(cutoffs[int(np.argmax(f1))])


def parse_args():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--threshold-mph", type=float, default=35.0,
                   help="congested if t+15 speed <= this value (default 35)")
    p.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="project root")
    p.add_argument("--out-dir", type=Path, default=None,
                   help="output folder (default reports/models/congestion_binary_le<thr>mph)")
    p.add_argument("--no-tune", action="store_true",
                   help="skip the validation-tuned cut-off variants")
    return p.parse_args()


def main():
    args = parse_args()
    thr = args.threshold_mph
    root = args.root.resolve()
    data_dir = root / DATA_SUBDIR
    out = args.out_dir or root / f"reports/models/congestion_binary_le{thr:g}mph"
    out.mkdir(parents=True, exist_ok=True)

    station_meta = load_mainline_metadata(root / INVENTORY_SUBPATH)
    postmiles = {sid: float(row["postmile_absolute"]) for sid, row in station_meta.items()}
    station_ids = sorted(station_meta)
    station_codes = {sid: i for i, sid in enumerate(station_ids)}

    # Single scan. Training windows are reservoir-sampled; validation/test windows are
    # kept in memory. All training windows are generated before any validation/test
    # window (chronological months), so skipping random draws for the later splits
    # does not change which training windows the shared seed selects.
    reservoir = TrainReservoir(TRAIN_CAP, len(FEATURES), random.Random(SEED))
    held = {"validation": [], "test": []}
    for split, x, y, persistence, seconds, codes in iter_examples(
            data_dir, station_meta, postmiles, station_codes, thr):
        if split == "train":
            reservoir.add_batch(x, y)
        else:
            held[split].append((x, y, persistence, seconds, codes))
    data = {}
    for split, parts in held.items():
        if not parts:
            raise RuntimeError(f"No eligible {split} windows found in {data_dir}")
        data[split] = {k: np.concatenate([p[i] for p in parts])
                       for i, k in enumerate(("x", "y", "persistence", "seconds", "codes"))}
    print(f"train: eligible={reservoir.n_seen:,}; sampled={reservoir.n_kept:,}")
    for split in data:
        print(f"{split}: eligible={len(data[split]['y']):,}; "
              f"congested={int(data[split]['y'].sum()):,}")
    if reservoir.n_kept < 1000 or len(data["test"]["y"]) < 1000:
        raise RuntimeError("Insufficient eligible observations to train and evaluate.")

    x_train, y_train = reservoir.x[:reservoir.n_kept], reservoir.y[:reservoir.n_kept]
    train_counts = Counter(int(v) for v in y_train)
    if len(train_counts) != 2:
        raise RuntimeError(f"Training sample lacks one class: {train_counts}")
    class_weights = np.asarray([1.0 / train_counts[i] for i in range(2)], dtype=np.float64)
    class_weights /= class_weights.mean()

    models = make_models()
    for name, model in models.items():
        print(f"Training {name} ...", flush=True)
        if name == "hist_gradient_boosting":
            model.fit(x_train, y_train, sample_weight=class_weights[y_train])
        else:
            model.fit(x_train, y_train)
        joblib.dump({
            "model": model, "features": FEATURES, "classes": STATES,
            "target": f"congested (speed <= {thr:g} mph) at t+15m",
            "threshold_mph": thr, "quality_min_percent_observed": QUALITY_MIN, "seed": SEED,
        }, out / f"i5_d12_{name}_binary_le{thr:g}mph_15m.joblib", compress=3)

    # Scores and predictions for every eligible validation/test window.
    scores = {s: {n: predict_scores(m, data[s]["x"]) for n, m in models.items()}
              for s in data}
    cutoffs = {}
    if not args.no_tune:
        cutoffs = {n: best_f1_cutoff(data["validation"]["y"], scores["validation"][n])
                   for n in models}
    predictions = {}
    for split in data:
        predictions[split] = {"persistence": data[split]["persistence"]}
        for n in models:
            predictions[split][n] = (scores[split][n] > 0.5).astype(np.int8)
            if n in cutoffs:
                predictions[split][f"{n}_valtuned"] = (
                    scores[split][n] >= cutoffs[n]).astype(np.int8)

    def score_for(split, name):
        return scores[split].get(name.removesuffix("_valtuned"))

    metric_rows, confusion_rows, results_scores = [], [], {}
    for split in ("validation", "test"):
        results_scores[split] = {}
        y = data[split]["y"]
        for name, pred in predictions[split].items():
            m = full_metrics(y, pred, score_for(split, name))
            results_scores[split][name] = m
            metric_rows.append({"split": split, "model": name, **m})
            for i, actual in enumerate(STATES):
                for j, predicted in enumerate(STATES):
                    count = [[m["tn"], m["fp"]], [m["fn"], m["tp"]]][i][j]
                    confusion_rows.append({"split": split, "model": name,
                                           "actual_state": actual,
                                           "predicted_state": predicted, "count": count})

    # Test-set strata: direction and forecast-origin hour.
    test = data["test"]
    direction = np.where(test["x"][:, SOUTH_COL] > 0.5, "S", "N")
    hour = ((test["seconds"] % 86400) // 3600).astype(int)
    strata_rows = []
    for name, pred in predictions["test"].items():
        for kind, values, labels in (("direction", direction, ("N", "S")),
                                     ("origin_hour", hour, range(24))):
            for label in labels:
                mask = values == label
                if not mask.any():
                    continue
                m = metrics_from_counts(*confusion_counts(test["y"][mask], pred[mask]))
                strata_rows.append({"kind": kind, "value": label, "model": name,
                                    "rows": m["rows"], "congested_support": m["congested_support"],
                                    "precision": m["precision"], "recall": m["recall"],
                                    "f1": m["f1"], "tn": m["tn"], "fp": m["fp"],
                                    "fn": m["fn"], "tp": m["tp"]})

    # Deterministic 150,000-row test prediction sample (for illustrative plots).
    n_test = len(test["y"])
    pick = np.sort(np.random.default_rng(SEED + 1).choice(
        n_test, size=min(TEST_SAMPLE_CAP, n_test), replace=False))
    sample = pd.DataFrame({
        "forecast_origin": pd.to_datetime(test["seconds"][pick], unit="s"
                                          ).strftime("%Y-%m-%d %H:%M:%S"),
        "station_id": [station_ids[c] for c in test["codes"][pick]],
        "direction": direction[pick],
        "actual_state": [STATES[v] for v in test["y"][pick]],
    })
    for name, pred in predictions["test"].items():
        sample[f"{name}_prediction"] = [STATES[v] for v in pred[pick]]
    sample.to_csv(out / f"i5_d12_binary_le{thr:g}mph_test_predictions_sample.csv", index=False)

    prefix = f"i5_d12_binary_le{thr:g}mph_15m"
    metric_fields = ["split", "model", "rows", "accuracy", "balanced_accuracy", "precision",
                     "recall", "f1", "macro_f1", "specificity", "roc_auc",
                     "average_precision", "tn", "fp", "fn", "tp", "congested_support"]
    with (out / f"{prefix}_metrics.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=metric_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metric_rows)
    with (out / f"{prefix}_confusion_matrices.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["split", "model", "actual_state",
                                               "predicted_state", "count"])
        writer.writeheader()
        writer.writerows(confusion_rows)
    pd.DataFrame(strata_rows).to_csv(out / f"{prefix}_test_by_direction_and_hour.csv",
                                     index=False)

    results = {
        "target": f"congested = station average speed <= {thr:g} mph at t+15 minutes",
        "threshold_mph": thr,
        "label_note": ("The Caltrans severe-congestion convention is commonly stated as speed "
                       "below 35 mph; this run uses <= so the boundary value counts as "
                       "congested. Districts set their own definitions."),
        "scope": "District 12 I-5 inventory-matched mainline stations, both directions",
        "quality_rule": "% observed >= 90 for all required speed rows and the target; "
                        "exact five-minute continuity required",
        "features": FEATURES,
        "split": {"train": "Jan-May 2026", "validation": "June 2026", "test": "July-Aug 2026"},
        "train_eligible": reservoir.n_seen, "train_sampled": reservoir.n_kept,
        "training_class_counts": {STATES[k]: int(v) for k, v in sorted(train_counts.items())},
        "validation_eligible": int(len(data["validation"]["y"])),
        "test_eligible": int(n_test),
        "validation_class_counts": {STATES[i]: int((data["validation"]["y"] == i).sum())
                                    for i in range(2)},
        "test_class_counts": {STATES[i]: int((test["y"] == i).sum()) for i in range(2)},
        "valtuned_cutoffs": cutoffs,
        "tuning_note": ("*_valtuned rows use a probability cut-off chosen on the validation "
                        "split only (maximising Congested-class F1); plain model rows use 0.5. "
                        "Hyperparameters were fixed in advance."),
        "seed": SEED,
        "scores": results_scores,
    }
    (out / f"{prefix}_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    lines = [
        f"# District 12 I-5 binary congestion classifiers (<= {thr:g} mph at t+15)", "",
        f"**Run date:** {datetime.now().date().isoformat()}", "",
        f"**Target:** Congested if station average speed 15 minutes ahead is <= {thr:g} mph.", "",
        "**Scope:** Inventory-matched District 12 I-5 mainline stations, both directions.", "",
        "## Setup", "",
        "- Same cohort, 17 features, 90% observed rule, exact five-minute continuity and "
        "chronological split as the speed-regression and four-class runs.",
        "- Train Jan-May (300,000-row sample, same seed and sampling order as the four-class "
        "run), validate June, test July-Aug. Validation and test use every eligible window.",
        "- Learned models use balanced / inverse-frequency class weights; persistence predicts "
        "that the current state continues.",
        "- `*_valtuned` rows use a probability cut-off picked on validation only.", "",
        "## Results (Congested class unless stated)", "",
        "| Split | Model | Rows | Precision | Recall | F1 | Macro-F1 | Bal. acc. | ROC-AUC | Avg. precision |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in metric_rows:
        auc = f"{r['roc_auc']:.4f}" if "roc_auc" in r else ""
        ap = f"{r['average_precision']:.4f}" if "average_precision" in r else ""
        lines.append(f"| {r['split']} | {r['model']} | {r['rows']:,} | {r['precision']:.4f} | "
                     f"{r['recall']:.4f} | {r['f1']:.4f} | {r['macro_f1']:.4f} | "
                     f"{r['balanced_accuracy']:.4f} | {auc} | {ap} |")
    lines += ["", "## Files", "",
              f"- `{prefix}_metrics.csv`, `{prefix}_confusion_matrices.csv`, "
              f"`{prefix}_results.json`",
              f"- `{prefix}_test_by_direction_and_hour.csv` (test metrics by direction and "
              "forecast-origin hour)",
              f"- `i5_d12_binary_le{thr:g}mph_test_predictions_sample.csv` (deterministic "
              "150,000-row sample)",
              "- one `.joblib` per learned model"]
    (out / f"{prefix}_model_card.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\nTest metrics (Congested class):")
    for name, m in results_scores["test"].items():
        print(f"  {name:32s} P={m['precision']:.4f} R={m['recall']:.4f} F1={m['f1']:.4f} "
              f"AUC={m.get('roc_auc', float('nan')):.4f}")
    print(f"\nOutputs written to {out}")


if __name__ == "__main__":
    main()
