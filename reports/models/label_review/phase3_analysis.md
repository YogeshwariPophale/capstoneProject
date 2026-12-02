# Phase 3: reproducible results and conclusions

Generated from saved classifier results, the prediction sample, and processed PeMS monthly files by `scripts/review_i5_congestion_labels.py`. Headline metrics use the full eligible July–August holdout. Direction/hour/station slices use the deterministic 150,000-row prediction sample.

## Scope and target

Inventory-matched District 12 I-5 mainline stations in both directions. Train: January–May; validation: June; test: July–August. Eligible windows require at least 90% observed and exact five-minute continuity. Inputs use observations at t and earlier; target is speed-derived state at t+15.

The speed-only proxy uses severe-first precedence: Severe <24.8548 mph; Moderate 24.8548–39.7678 mph; Slight >39.7678–49.7097 mph; Free >49.7097 mph. It does not reproduce the reference paper's density-plus-speed labels.

## Full test comparison

| Model | Accuracy | Balanced accuracy | Macro-F1 | Weighted-F1 |
|---|---:|---:|---:|---:|
| Persistence | 0.9722 | 0.7145 | 0.7147 | 0.9722 |
| Logistic regression | 0.9460 | 0.7678 | 0.6734 | 0.9569 |
| Random forest | 0.9708 | 0.7611 | 0.7273 | 0.9721 |
| Gradient boosting | 0.9464 | 0.7974 | 0.6858 | 0.9574 |

On this holdout, Random forest has the highest macro-F1 (0.7273); Gradient boosting has the highest balanced accuracy (0.7974). These rankings apply to this cohort, period, and operational target.

![Full-holdout macro-F1 and balanced accuracy](classifier_macro_comparison.png)

## Class recall

| Actual class | Best observed recall | Model | Test support |
|---|---:|---|---:|
| Free | 0.9908 | Persistence | 1,753,539 |
| Slight | 0.6545 | Gradient boosting | 33,526 |
| Moderate | 0.7493 | Random forest | 45,353 |
| Severe | 0.8530 | Gradient boosting | 10,887 |

![Full-holdout recall by class and model](classifier_class_recall.png)

Free labels account for 1,753,539/1,843,305 test rows (95.1%). Accuracy and weighted-F1 are therefore dominated by Free-state performance. Macro-F1, balanced accuracy, per-class recall, and confusion matrices provide complementary evidence; no model leads every class.

## Error slices

The chart below shows non-free class errors from the saved deterministic 150,000-row test sample. CSV summaries include counts with error rates by direction, hour, and station. Full-holdout headline and class-recall metrics above use the all-row results JSON.

![Sampled non-free error rates](sample_nonfree_error_rates.png)

## Density-label sensitivity

The corrected schema uses eight repeating lane groups, each with samples, flow, average occupancy, average speed, and observed status. The candidate density is the mean over lanes with positive samples of lane flow × 12 divided by lane speed in km/h. Flow and sample totals are checked against the corresponding lane sums. This applies the official PeMS 5-minute field definitions ([Caltrans specification](https://pems.dot.ca.gov/?dnode=pass)); it remains a project-level station proxy because the paper's bands overlap and the paper does not specify aggregation across lanes for this cohort.

![Speed-only proxy label counts](label_candidate_counts.png)

The full matched-mainline scan checked 15,563,640 rows. Station samples exactly matched the lane-sample sum on 15,563,640 rows; station total flow matched the sum of lane flows within 0.1 on 15,563,640 rows. The corrected candidate density was calculable for 12,531,020 rows. Among rows meeting the 90% observed rule, the candidate severe-first counts were Free 8,487,311, Slight 13,800, Moderate 24,185, Severe 8,500, Missing 0. These are row-level counts, not eligible t+15 windows.

![Candidate density-plus-speed label counts](pems_density_validated_schema_counts.png)


## Conclusions

1. In the evaluated comparison, random forest leads macro-F1 (0.7273) and gradient boosting leads balanced accuracy (0.7974).
2. Strong class imbalance makes accuracy incomplete; report per-class results and choose models based on the intended metric and class costs.
3. The source lane schema and station flow/sample totals now pass full-cohort consistency checks. A separate per-lane density candidate is available for sensitivity analysis, while the overlapping state bands still require a documented local precedence and station aggregation policy before use as a distinct classifier target.
4. Regression is a separate task: full-holdout gradient-boosting MAE is 1.601 mph versus persistence at 1.747 mph (8.4% lower); regression and classification scores cannot be compared directly.

## Reproduction

```powershell
python scripts/review_i5_congestion_labels.py data/processed/d12_i5_2026-01_to_2026-09 `
  --predictions reports/models/congestion_classifiers/i5_d12_congestion_15m_test_predictions_sample.csv
```

This reads saved model results and does not retrain models. Outputs are written under `reports/models/label_review/`.
