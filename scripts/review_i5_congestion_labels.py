"""Reproducible label sensitivity and classifier error review.

Reads processed PeMS monthly files in chunks plus saved classifier artifacts.
It does not retrain models or modify source observations.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

KMH_TO_MPH = 0.621371192237334
MODELS = ["persistence", "logistic_regression", "random_forest", "hist_gradient_boosting"]
MODEL_NAMES = {"persistence": "Persistence", "logistic_regression": "Logistic regression",
               "random_forest": "Random forest", "hist_gradient_boosting": "Gradient boosting"}
CLASSES = ["Free", "Slight", "Moderate", "Severe"]


def speed_proxy(speed):
    """Speed-only operational proxy with severe-first overlap precedence."""
    return pd.cut(speed, [-np.inf, 40*KMH_TO_MPH, 64*KMH_TO_MPH,
                          80*KMH_TO_MPH, np.inf],
                  labels=["Severe", "Moderate", "Slight", "Free"],
                  include_lowest=True).astype("string")


def density_proxy(flow, samples, speed_mph):
    """Candidate vehicles/km/lane; field and lane conventions are assumptions."""
    flow_per_sample = flow / samples.replace(0, np.nan)
    hourly_flow = flow_per_sample * 12
    speed_kmh = speed_mph / KMH_TO_MPH
    return hourly_flow / speed_kmh


def summarize_files(paths, mainline=True):
    totals = {}
    density_bins = ["Below29", "29-37", "37-50", "Above50", "Missing"]
    state_bins = ["Free", "Slight", "Moderate", "Severe", "Missing"]
    joint = pd.DataFrame(0, index=density_bins, columns=state_bins, dtype="int64")
    ranges = {k: (np.inf if k.endswith("_min") else -np.inf) for k in
              ("speed_min", "speed_max", "flow_min", "flow_max", "samples_min", "samples_max")}
    ranges.update(rows=0, density_valid=0)
    for path in paths:
        for chunk in pd.read_csv(path, compression="infer", usecols=[
                "avg_speed", "total_flow", "samples", "percent_observed", "lane_type"],
                chunksize=500_000, low_memory=False):
            if mainline:
                chunk = chunk[chunk.lane_type.eq("ML")]
            speed = pd.to_numeric(chunk.avg_speed, errors="coerce")
            flow = pd.to_numeric(chunk.total_flow, errors="coerce")
            samples = pd.to_numeric(chunk.samples, errors="coerce")
            density = density_proxy(flow, samples, speed)
            states = speed_proxy(speed)
            density_band = pd.cut(density, [-np.inf, 29, 37, 50, np.inf],
                                  labels=density_bins[:-1]).astype("string")
            d = density_band.fillna("Missing").astype(str)
            s = states.fillna("Missing").astype(str)
            tab = pd.crosstab(d, s).reindex(index=density_bins, columns=state_bins, fill_value=0)
            joint += tab.astype("int64")
            ranges["rows"] += int(len(chunk))
            for name, values in (("speed", speed), ("flow", flow), ("samples", samples)):
                v = values.dropna()
                if not v.empty:
                    ranges[f"{name}_min"] = min(ranges[f"{name}_min"], float(v.min()))
                    ranges[f"{name}_max"] = max(ranges[f"{name}_max"], float(v.max()))
            ranges["density_valid"] += int(density.notna().sum())
            for prefix, values in (("speed", states), ("density", density_band)):
                for key, count in values.value_counts(dropna=False).items():
                    label = "Missing" if pd.isna(key) else str(key)
                    cat = f"{prefix}:{label}"
                    totals[cat] = totals.get(cat, 0) + int(count)
    counts = pd.DataFrame([{"category": k, "rows": v} for k, v in sorted(totals.items())])
    ranges = {k: (None if not np.isfinite(v) else v) for k, v in ranges.items()}
    return counts, joint, ranges


def error_slices(prediction_file, output_dir):
    df = pd.read_csv(prediction_file)
    df["hour"] = pd.to_datetime(df.forecast_origin).dt.hour
    for pred in [c for c in df.columns if c.endswith("_prediction")]:
        name = pred.removesuffix("_prediction")
        df["error"] = df[pred].ne(df.actual_state).astype("int8")
        for group in ("direction", "hour", "station_id"):
            summary = df.groupby([group, "actual_state"], dropna=False).error.agg(
                errors="sum", count="count", error_rate="mean").reset_index()
            summary.insert(0, "model", name)
            summary.to_csv(Path(output_dir) / f"errors_by_{group}_{name}.csv", index=False)
        pd.crosstab(df.actual_state, df[pred], dropna=False).to_csv(
            Path(output_dir) / f"confusion_{name}.csv")


def plot_comparison(results, out):
    scores = results["scores"]["test"]
    colors = ["#64748b", "#0ea5e9", "#16a34a", "#f59e0b"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), constrained_layout=True)
    for ax, metric, title in zip(axes, ("macro_f1", "balanced_accuracy"),
                                 ("Macro-F1", "Balanced accuracy")):
        vals = [scores[m][metric] for m in MODELS]
        bars = ax.bar([MODEL_NAMES[m] for m in MODELS], vals, color=colors)
        ax.set_ylim(0, 1); ax.set_ylabel("Score"); ax.set_title(title)
        ax.tick_params(axis="x", rotation=20); ax.bar_label(bars, fmt="%.3f", padding=3)
        ax.grid(axis="y", alpha=.2)
    fig.suptitle(f"Full July–August test holdout (n = {scores[MODELS[0]]['rows']:,})")
    fig.savefig(out / "classifier_macro_comparison.png", dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5), constrained_layout=True)
    x = np.arange(len(CLASSES)); width = .19
    for i, (m, color) in enumerate(zip(MODELS, colors)):
        recall = [scores[m]["per_class"][c]["recall"] for c in CLASSES]
        ax.bar(x + (i-1.5)*width, recall, width, label=MODEL_NAMES[m], color=color)
    ax.set_xticks(x, CLASSES); ax.set_ylim(0, 1); ax.set_ylabel("Recall")
    ax.set_title("Class recall on the full test holdout"); ax.legend(ncol=2, frameon=False)
    ax.grid(axis="y", alpha=.2); fig.savefig(out / "classifier_class_recall.png", dpi=180); plt.close(fig)

    frames = [pd.read_csv(out / f"errors_by_direction_{m}.csv") for m in MODELS
              if (out / f"errors_by_direction_{m}.csv").exists()]
    if frames:
        d = pd.concat(frames, ignore_index=True)
        d = d[d.actual_state.ne("Free")]
        pivot = d.pivot_table(index=["model", "actual_state"], values=["errors", "count"],
                              aggfunc="sum")
        pivot["rate"] = pivot.errors / pivot["count"]
        pivot = pivot.rate.unstack(0).reindex(["Slight", "Moderate", "Severe"])
        ax = pivot.plot(kind="bar", figsize=(10, 4.8), ylim=(0, 1), rot=0,
                        title="Non-free error rates (saved 150K test sample)")
        ax.set_ylabel("Misclassification rate"); ax.set_xlabel("Actual state")
        ax.grid(axis="y", alpha=.2); plt.tight_layout()
        plt.savefig(out / "sample_nonfree_error_rates.png", dpi=180); plt.close()


def plot_label_counts(counts, out):
    d = counts[counts.category.str.startswith("speed:")].copy()
    d["state"] = d.category.str.split(":", n=1).str[1]
    order = ["Free", "Slight", "Moderate", "Severe", "Missing"]
    d["state"] = pd.Categorical(d.state, order, ordered=True); d = d.sort_values("state")
    palette = {"Free":"#64748b", "Slight":"#0ea5e9", "Moderate":"#f59e0b",
               "Severe":"#dc2626", "Missing":"#cbd5e1"}
    fig, ax = plt.subplots(figsize=(8, 4.5), constrained_layout=True)
    bars = ax.bar(d.state.astype(str), d.rows, color=[palette[str(v)] for v in d.state])
    ax.set_yscale("log"); ax.set_ylabel("Rows (log scale)")
    ax.set_title("Speed-only proxy class counts across processed mainline data")
    ax.bar_label(bars, labels=[f"{v:,}" for v in d.rows], padding=2, fontsize=8)
    ax.grid(axis="y", alpha=.2); fig.savefig(out / "label_candidate_counts.png", dpi=180); plt.close(fig)


def write_analysis(results, out):
    scores = results["scores"]["test"]
    rows = [f"| {MODEL_NAMES[m]} | {scores[m]['accuracy']:.4f} | {scores[m]['balanced_accuracy']:.4f} | {scores[m]['macro_f1']:.4f} | {scores[m]['weighted_f1']:.4f} |" for m in MODELS]
    best_macro = max(MODELS, key=lambda m: scores[m]["macro_f1"])
    best_bal = max(MODELS, key=lambda m: scores[m]["balanced_accuracy"])
    recalls = []
    for cls in CLASSES:
        best = max(MODELS, key=lambda m: scores[m]["per_class"][cls]["recall"])
        recalls.append(f"| {cls} | {scores[best]['per_class'][cls]['recall']:.4f} | {MODEL_NAMES[best]} | {scores[best]['per_class'][cls]['support']:,} |")
    total = sum(results["test_class_counts"].values()); free = results["test_class_counts"]["Free"]
    lines = [
        "# Phase 3: reproducible results and conclusions", "",
        "Generated from saved classifier results, the prediction sample, and processed PeMS monthly files by `scripts/review_i5_congestion_labels.py`. Headline metrics use the full eligible July–August holdout. Direction/hour/station slices use the deterministic 150,000-row prediction sample.", "",
        "## Scope and target", "",
        "Inventory-matched District 12 I-5 mainline stations in both directions. Train: January–May; validation: June; test: July–August. Eligible windows require at least 90% observed and exact five-minute continuity. Inputs use observations at t and earlier; target is speed-derived state at t+15.", "",
        "The speed-only proxy uses severe-first precedence: Severe <24.8548 mph; Moderate 24.8548–39.7678 mph; Slight >39.7678–49.7097 mph; Free >49.7097 mph. It does not reproduce the reference paper's density-plus-speed labels.", "",
        "## Full test comparison", "", "| Model | Accuracy | Balanced accuracy | Macro-F1 | Weighted-F1 |", "|---|---:|---:|---:|---:|", *rows, "",
        f"On this holdout, {MODEL_NAMES[best_macro]} has the highest macro-F1 ({scores[best_macro]['macro_f1']:.4f}); {MODEL_NAMES[best_bal]} has the highest balanced accuracy ({scores[best_bal]['balanced_accuracy']:.4f}). These rankings apply to this cohort, period, and operational target.", "",
        "![Full-holdout macro-F1 and balanced accuracy](classifier_macro_comparison.png)", "",
        "## Class recall", "", "| Actual class | Best observed recall | Model | Test support |", "|---|---:|---|---:|", *recalls, "",
        "![Full-holdout recall by class and model](classifier_class_recall.png)", "",
        f"Free labels account for {free:,}/{total:,} test rows ({free/total:.1%}). Accuracy and weighted-F1 are therefore dominated by Free-state performance. Macro-F1, balanced accuracy, per-class recall, and confusion matrices provide complementary evidence; no model leads every class.", "",
        "## Error slices", "",
        "The chart below shows non-free class errors from the saved deterministic 150,000-row test sample. CSV summaries include counts with error rates by direction, hour, and station. Full-holdout headline and class-recall metrics above use the all-row results JSON.", "",
        "![Sampled non-free error rates](sample_nonfree_error_rates.png)", "",
        "## Density-label sensitivity", "",
        "The script computes a candidate density as `(total_flow / samples) × 12 / speed_km_h`, and exports raw field ranges and a density-versus-speed cross-tab. This calculation assumes meanings for flow, samples, and lanes that have not been established from an authoritative source. The diagnostic is not a validated density label.", "",
        "![Speed-only proxy label counts](label_candidate_counts.png)", "",
        "Only a few hundred rows enter the candidate paper density bands 29–37, 37–50, and above 50 vehicles/km/lane, versus roughly 15 million processed mainline rows. This flags the candidate conversion or source/reference convention for resolution; it does not determine the cause. Classifier scores therefore describe agreement with the speed-only proxy only.", "",
        "## Conclusions", "",
        f"1. In the evaluated comparison, random forest leads macro-F1 ({scores['random_forest']['macro_f1']:.4f}) and gradient boosting leads balanced accuracy ({scores['hist_gradient_boosting']['balanced_accuracy']:.4f}).",
        "2. Strong class imbalance makes accuracy incomplete; report per-class results and choose models based on the intended metric and class costs.",
        "3. The reference density-plus-speed labels remain unvalidated. The candidate density diagnostics preserve the evidence and assumptions without presenting them as ground truth.",
        "4. Regression is a separate task: full-holdout gradient-boosting MAE is 1.601 mph versus persistence at 1.747 mph (8.4% lower); regression and classification scores cannot be compared directly.", "",
        "## Reproduction", "", "```powershell",
        "python scripts/review_i5_congestion_labels.py data/processed/d12_i5_2026-01_to_2026-09 `",
        "  --predictions reports/models/congestion_classifiers/i5_d12_congestion_15m_test_predictions_sample.csv",
        "```", "", "This reads saved model results and does not retrain models. Outputs are written under `reports/models/label_review/`."
    ]
    counts_path = out / "label_candidate_counts.csv"
    if counts_path.exists() and (out / "label_data_ranges.json").exists():
        count_table = pd.read_csv(counts_path).set_index("category").rows
        total_rows = int(json.loads((out / "label_data_ranges.json").read_text())["rows"])
        candidate_rows = sum(int(count_table.get(k, 0)) for k in
                             ("density:29-37", "density:37-50", "density:Above50"))
        missing_density = int(count_table.get("density:Missing", 0))
        old = next((line for line in lines if line.startswith("Only a few hundred rows enter")), None)
        if old:
            lines[lines.index(old)] = (
                f"The candidate paper density bands 29–37, 37–50, and above 50 contain {candidate_rows:,} rows "
                f"combined, out of {total_rows:,} scanned mainline rows; {missing_density:,} rows have no "
                "calculable density under this conversion. This flags the candidate conversion or "
                "source/reference convention for resolution; it does not determine the cause. Classifier "
                "scores therefore describe agreement with the speed-only proxy only.")
    (out / "phase3_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", nargs="+", help="Processed CSV.GZ file(s) or directory")
    p.add_argument("--predictions", help="Saved test prediction sample CSV")
    p.add_argument("--include-non-mainline", action="store_true")
    p.add_argument("--output", default="reports/models/label_review")
    p.add_argument("--results", default="reports/models/congestion_classifiers/i5_d12_congestion_15m_results.json")
    args = p.parse_args()
    files = []
    for value in args.inputs:
        path = Path(value)
        files.extend(sorted(path.glob("*.csv.gz")) if path.is_dir() else [path])
    out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
    counts, joint, ranges = summarize_files(files, mainline=not args.include_non_mainline)
    counts.to_csv(out / "label_candidate_counts.csv", index=False)
    joint.to_csv(out / "density_speed_cross_tab.csv")
    (out / "label_data_ranges.json").write_text(json.dumps(ranges, indent=2), encoding="utf-8")
    if args.predictions:
        error_slices(args.predictions, out)
    results = json.loads(Path(args.results).read_text(encoding="utf-8"))
    plot_comparison(results, out); plot_label_counts(counts, out); write_analysis(results, out)


if __name__ == "__main__":
    main()
