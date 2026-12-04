# District 12 I-5 binary congestion classifiers (<= 35 mph at t+15)

**Run date:** 2026-12-03

**Target:** Congested if station average speed 15 minutes ahead is <= 35 mph.

**Scope:** Inventory-matched District 12 I-5 mainline stations, both directions.

## Setup

- Same cohort, 17 features, 90% observed rule, exact five-minute continuity and chronological split as the speed-regression and four-class runs.
- Train Jan-May (300,000-row sample, same seed and sampling order as the four-class run), validate June, test July-Aug. Validation and test use every eligible window.
- Learned models use balanced / inverse-frequency class weights; persistence predicts that the current state continues.
- `*_valtuned` rows use a probability cut-off picked on validation only.

## Results (Congested class unless stated)

| Split | Model | Rows | Precision | Recall | F1 | Macro-F1 | Bal. acc. | ROC-AUC | Avg. precision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| validation | persistence | 901,020 | 0.7646 | 0.7642 | 0.7644 | 0.8798 | 0.8797 |  |  |
| validation | logistic_regression | 901,020 | 0.3959 | 0.9534 | 0.5595 | 0.7719 | 0.9618 | 0.9903 | 0.7863 |
| validation | logistic_regression_valtuned | 901,020 | 0.6974 | 0.7933 | 0.7423 | 0.8683 | 0.8931 | 0.9903 | 0.7863 |
| validation | random_forest | 901,020 | 0.6849 | 0.8717 | 0.7671 | 0.8808 | 0.9317 | 0.9904 | 0.8483 |
| validation | random_forest_valtuned | 901,020 | 0.7552 | 0.8107 | 0.7820 | 0.8887 | 0.9026 | 0.9904 | 0.8483 |
| validation | hist_gradient_boosting | 901,020 | 0.4598 | 0.9652 | 0.6229 | 0.8053 | 0.9709 | 0.9926 | 0.8409 |
| validation | hist_gradient_boosting_valtuned | 901,020 | 0.7684 | 0.7923 | 0.7802 | 0.8878 | 0.8937 | 0.9926 | 0.8409 |
| test | persistence | 1,843,305 | 0.7565 | 0.7560 | 0.7563 | 0.8756 | 0.8755 |  |  |
| test | logistic_regression | 1,843,305 | 0.4189 | 0.9528 | 0.5820 | 0.7839 | 0.9629 | 0.9909 | 0.7800 |
| test | logistic_regression_valtuned | 1,843,305 | 0.7316 | 0.7108 | 0.7210 | 0.8577 | 0.8527 | 0.9909 | 0.7800 |
| test | random_forest | 1,843,305 | 0.6801 | 0.8699 | 0.7634 | 0.8789 | 0.9308 | 0.9916 | 0.8480 |
| test | random_forest_valtuned | 1,843,305 | 0.7468 | 0.8031 | 0.7739 | 0.8846 | 0.8987 | 0.9916 | 0.8480 |
| test | hist_gradient_boosting | 1,843,305 | 0.4597 | 0.9670 | 0.6232 | 0.8055 | 0.9718 | 0.9934 | 0.8373 |
| test | hist_gradient_boosting_valtuned | 1,843,305 | 0.7606 | 0.7829 | 0.7716 | 0.8834 | 0.8889 | 0.9934 | 0.8373 |

## Files

- `i5_d12_binary_le35mph_15m_metrics.csv`, `i5_d12_binary_le35mph_15m_confusion_matrices.csv`, `i5_d12_binary_le35mph_15m_results.json`
- `i5_d12_binary_le35mph_15m_test_by_direction_and_hour.csv` (test metrics by direction and forecast-origin hour)
- `i5_d12_binary_le35mph_test_predictions_sample.csv` (deterministic 150,000-row sample)
- one `.joblib` per learned model
