# Speaker Notes

**Planned talk length:** 17:15 at a steady pace with brief pauses on the result figures. The narration is designed for the required 10–20 minute recording window.

Open the PowerPoint Notes pane or Presenter View to use the same notes from inside the deck.

## Slide 1 — I-5 Traffic Congestion Analysis and Short-Term Prediction
**Target time:** 0:40

Hello, I’m Yogeshwari Pophale. My project studies five-minute PeMS observations from I-5 in Caltrans District 12, in both travel directions. I evaluated two related but separate tasks: forecasting average speed 15 minutes ahead, and predicting a four-class state derived from speed. The first task has a continuous target; the second uses an explicitly exploratory speed-only proxy. I’ll walk through the data, the evaluation design, the results, and what the evidence does and does not support.

**Sources:** Final Project Report.docx, Introduction and Dataset; reports/models/checkpoints.md

## Slide 2 — Motivation and study questions
**Target time:** 0:55

The motivation was to evaluate short-horizon prediction on a clearly defined, reproducible detector cohort. The first question focuses on continuous speed: can the model improve on the simple assumption that speed stays where it is now? The second asks a different question about traffic-state prediction. Because the reference paper uses both speed and density and its density conventions could not be verified from the available fields, I treated the state classifier as a speed-only proxy. I kept the two tasks separate because regression error in miles per hour and classification scores answer different questions. Chronological splits are important here: the test period occurs after training and validation, which resembles forecasting future observations more closely than a random row split.

**Sources:** Final Project Report.docx, Introduction and Methodology; reports/models/i5_d12_speed_forecast_model_card.md; reports/models/congestion_classifiers/i5_d12_congestion_15m_model_card.md

## Slide 3 — Related work and project scope
**Target time:** 0:55

The related work is the 2016 paper by Lopez-Garcia and colleagues on short-term traffic congestion forecasting. It studied a nine-kilometer Sacramento I-5 section using September 2013 PeMS observations at five-minute intervals. It defined point and section targets, used traffic states based on speed and density, and examined five-, fifteen-, and thirty-minute horizons with a hierarchical fuzzy-rule method optimized by a Genetic Algorithm and Cross-Entropy hybrid. My project differs in year, corridor cohort, target coverage, model family, and label treatment. I use the paper to motivate the problem and document the state definitions, but I do not claim to reproduce the paper or compare model superiority directly.

**Sources:** data/metadata/paper_method_notes.md; Final Project Report.docx, Prior Work; Lopez-Garcia et al. (2016), DOI: 10.1109/TITS.2015.2491365

## Slide 4 — Dataset scope and filtering
**Target time:** 1:00

The source was Caltrans PeMS Station 5-Minute data for District 12, freeway 5, northbound and southbound, from January through September 2026. The project processed 175,057,116 district-source rows and retained 48,382,620 I-5 rows across 715 station IDs. Nine monthly compressed files total about 1.51 gigabytes. The local archive has 235 of the 273 calendar dates requested; the 38 missing dates are documented as gaps in the local collection, not as proof that PeMS lacked data. For exploration, all retained lane types were kept. For the main models, the cohort was narrowed to inventory-matched mainline stations. The observed station inventories matched 362 northbound and 353 southbound IDs, which gives the modeling cohort an explicit route-inventory basis.

**Sources:** data/metadata/acquisition_log.md; data/processed/d12_i5_2026-01_to_2026-09/manifest.json; reports/eda/overview/station_inventory_validation.csv; Final Project Report.docx, Dataset

## Slide 5 — Coverage and data quality
**Target time:** 0:55

The monthly quality scan found zero duplicate station, timestamp, and lane-type keys in every month. It also showed that September coverage was substantially worse: mean observed-data quality was 15.7 percent, and 85.6 percent of September rows fell below the project’s 90 percent observed-data threshold. That is why September was excluded from model evaluation. From January through August, monthly mean quality ranged from 65.1 to 79.3 percent, so those months should not be described as complete. The 90 percent rule is applied at the modeling-window level, together with exact five-minute continuity. This quality check limits how incomplete records can enter the models, but it does not remove every measurement uncertainty.

**Sources:** reports/eda/report_figures/02_monthly_data_quality.png; reports/eda/report_figures/temporal_rollup_quality_ge90.csv; Final Project Report.docx, Monthly coverage and quality results

## Slide 6 — Exploratory speed and occupancy patterns
**Target time:** 0:55

Before restricting to mainline stations, the exploratory analysis described the all-lane data by month, direction, hour, weekday, station, and observed-data quality. This figure compares hourly speed profiles across months. In the recorded August diagnostic, the lowest displayed hourly average speed was 58.63 miles per hour at 5 p.m. Average occupancy in that same all-lane scan rose from 0.0187 at midnight to 0.0800 at 5 p.m. These are descriptive summaries; they do not establish a causal explanation for the pattern. The month-by-month comparison needs to be read alongside the quality chart, because data coverage varies and September is particularly weak.

**Sources:** reports/eda/report_figures/05_all_months_hourly_speed_profiles.png; reports/eda/processed_2026-08/temporal_patterns.csv; reports/eda/processed_2026-08/traffic_relationships.csv

## Slide 7 — Speed forecast design and time split
**Target time:** 1:05

The forecast target is station average speed in miles per hour fifteen minutes after the prediction origin. The seventeen inputs use current and lagged speeds, current and recent flow and occupancy, postmile, direction, and time features. A window needs at least 90 percent observed data on required speed records and exact five-minute continuity, so a gap cannot silently be treated as the next interval. The split follows time: January through May supplied 5,608,018 eligible examples, with a deterministic 300,000 sampled for model fitting. June supplied 901,020 eligible validation windows, with 75,000 sampled for validation metrics. July and August were reserved as a full test set of 1,843,305 examples. September was not evaluated due to quality.

**Sources:** reports/models/i5_d12_speed_forecast_model_card.md; reports/eda/report_figures/13_chronological_split.png; reports/models/evaluation/evaluation_report.md

## Slide 8 — Speed forecast results
**Target time:** 1:10

This table separates validation from the final test. On the June validation sample of seventy-five thousand windows, persistence had an MAE of 1.822 miles per hour, while HistGradientBoosting had 1.682. On the complete July–August holdout, persistence had MAE 1.747, RMSE 3.198, and R-squared 0.840. HistGradientBoosting had MAE 1.601, RMSE 2.858, and R-squared 0.872. The test MAE reduction is 8.4 percent relative to persistence. Because all eligible holdout windows were scored, these headline test metrics are not sample estimates. The improvement is meaningful for this defined cohort and split, but the next slide shows why the aggregate does not mean the model performs better in every traffic condition.

**Sources:** reports/models/evaluation/evaluation_report.md; reports/models/i5_d12_speed_forecast_model_card.md; Final Project Report.docx, Speed regression

## Slide 9 — Forecast errors depend on speed and transition size
**Target time:** 1:10

The error review makes the aggregate improvement more specific. For targets below thirty miles per hour, HistGradientBoosting MAE was 6.473 miles per hour, worse than persistence at 5.020, across 20,707 windows. For targets between thirty and fifty miles per hour, the methods were nearly tied: 6.122 versus 6.140. When the target speed changed by more than fifteen miles per hour, the model’s MAE was 16.888 compared with 21.102 for persistence, across 17,244 windows. That is an improvement over the baseline, but a large absolute error remains. The figure’s target-speed bands are diagnostic strata for model error. They are not the congestion state definitions used in the separate classifier.

**Sources:** reports/models/evaluation/figures/mae_by_speed_and_transition.png; reports/models/i5_d12_forecast_error_subgroups.csv; reports/models/i5_d12_forecast_error_review.md

## Slide 10 — Holdout patterns and reviewed misses
**Target time:** 1:10

Other full-test slices also varied. The lowest hourly MAE was 1.174 miles per hour at 2 a.m.; the highest was 2.060 at 5 p.m. Northbound MAE was 1.540 across 895,730 windows, and southbound was 1.659 across 947,575. Weekday MAE was 1.736 across 1,214,698 windows, versus 1.340 on weekends across 628,607 windows. The error review also examined the largest misses. The top one hundred absolute errors all exceeded twenty miles per hour, with a median absolute error of 43.28. One reviewed southbound example at station 1204886 changed from 14.9 to 82.4 miles per hour in fifteen minutes, although both rows reported 100 percent observed. The available evidence could not determine whether that was a real recovery or a detector or aggregation issue, so I do not assign a cause.

**Sources:** reports/models/evaluation/figures/mae_by_hour.png; reports/models/i5_d12_forecast_error_subgroups.csv; reports/models/i5_d12_forecast_largest_errors.csv; reports/models/i5_d12_forecast_error_review.md

## Slide 11 — Classification target: a speed-only proxy
**Target time:** 1:05

For the separate classification task, the future speed at t plus fifteen was converted to one of four classes. The speed cutoffs were converted from the reference paper’s printed ranges, which overlap, so the implementation applies severe-first precedence: severe below 24.854848 miles per hour; moderate from 24.854848 to 39.767756; slight above 39.767756 through 49.709695; and free above 49.709695. The test set had 1,753,539 free rows, 33,526 slight, 45,353 moderate, and 10,887 severe, for 1,843,305 total. Free states make up 95.1 percent. This is a speed-only operational proxy. It does not reproduce the paper’s density-plus-speed state labeling, which remains unvalidated.

**Sources:** reports/models/congestion_classifiers/i5_d12_congestion_15m_model_card.md; reports/models/label_review/phase3_analysis.md; data/metadata/paper_method_notes.md

## Slide 12 — Classifier comparison on the full holdout
**Target time:** 1:10

The classifier comparison uses identical cohort filters, features, chronological splits, and all-row test scoring. Persistence carries the current state forward. Logistic Regression uses standardized inputs with balanced class weights and C equal to one. Random Forest uses 200 trees, minimum leaf size five, square-root feature sampling, and balanced subsampling. HistGradientBoosting uses 100 iterations and 31 leaves with inverse-frequency sample weights. Random Forest had the best macro-F1 at 0.7273. HistGradientBoosting had the best balanced accuracy at 0.7974. Persistence had the highest overall accuracy at 0.9722, but free labels dominate the holdout. Weighted F1 is also high for that reason. The rankings depend on which metric matters; there is no universal winner in this evaluation.

**Sources:** reports/models/congestion_classifiers/i5_d12_congestion_15m_metrics.csv; reports/models/congestion_classifiers/i5_d12_congestion_15m_model_card.md; reports/models/label_review/phase3_analysis.md

## Slide 13 — Per-class recall shows the model trade-offs
**Target time:** 1:00

The class-recall chart shows why accuracy alone would hide important differences. Persistence had the strongest recall for free at 0.9908. HistGradientBoosting had the best observed slight recall at 0.6545 and severe recall at 0.8530. Random Forest had the strongest moderate recall at 0.7493. Supports are very unequal: the free class has 1,753,539 examples, compared with 33,526 slight, 45,353 moderate, and 10,887 severe. Macro-F1, balanced accuracy, class recall, and confusion matrices give complementary views. The classifier report’s headline comparisons and class recalls use full-holdout outputs. Direction, hour, and station error slices are based on a deterministic 150,000-row sample and are labeled as sample-based.

**Sources:** reports/models/label_review/classifier_class_recall.png; reports/models/label_review/phase3_analysis.md; reports/models/label_review/errors_by_direction_*.csv; reports/models/label_review/errors_by_hour_*.csv; reports/models/label_review/errors_by_station_id_*.csv

## Slide 14 — Density sensitivity after schema validation
**Target time:** 1:05

A full-cohort check confirmed the 52-column layout consists of 12 station fields and eight five-field lane groups: samples, flow, occupancy, speed, and observed status. Station sample counts exactly matched summed lane samples on all 15,563,640 mainline rows, and station Total Flow matched summed lane flows within 0.1 on all rows. Using lane flow times twelve divided by lane speed in kilometers per hour, averaged over lanes with positive samples and valid measurements, density was calculable on 12,531,020 rows, or 80.5 percent. For rows at least 90 percent observed, the documented severe-first candidate rules gave 8,487,311 Free, 13,800 Slight, 24,185 Moderate, and 8,500 Severe rows. Those are descriptive row counts, not eligible fifteen-minute examples or classifier results. The paper's ranges overlap and do not specify this project's station aggregation rule, so a distinct density classifier still needs an explicit local target policy. Current classifier scores remain attached to the speed-only proxy.

**Sources:** reports/models/label_review/pems_schema_density_validation.json; reports/models/label_review/pems_density_speed_cross_tab.csv; scripts/validate_pems_density_conventions.py; Caltrans PeMS 5-minute field specifications: https://pems.dot.ca.gov/?dnode=pass; data/metadata/paper_method_notes.md

## Slide 15 — Project milestones and reflection
**Target time:** 1:10

The work progressed through three phases. First, I acquired and filtered the data, validated station inventories, and described coverage and traffic patterns before narrowing the modeling cohort. Second, I set up a continuous fifteen-minute speed target, compared it with persistence, and reviewed the full holdout and error subgroups. Third, I implemented a clearly named speed-only state proxy, compared four classifiers, and examined minority-class recall and the density-field sensitivity. One practical challenge recorded in the acquisition history was a sequential processing attempt that stopped after sixteen days. I optimized the repeatable processing for parallel day handling and streamed compressed output. My main reflection is that the data and label conventions are part of the modeling method: the full-holdout error review showed an aggregate gain, but it also revealed worse error below thirty miles per hour. I learned to keep the speed proxy separate from the reference paper’s unverified density-based method.

**Sources:** data/metadata/acquisition_log.md; reports/models/checkpoints.md; reports/models/i5_d12_forecast_error_review.md; reports/models/label_review/phase3_analysis.md

## Slide 16 — Conclusions and next validation step
**Target time:** 1:05

My conclusions are limited to the documented District 12 I-5 matched-mainline cohort, the observed usable months, the 90 percent quality rule, the chronological split, and the fifteen-minute horizon. For continuous speed prediction, HistGradientBoosting improved full-holdout MAE by 8.4 percent compared with persistence, but the low-speed analysis showed a clear weakness below thirty miles per hour. For the speed-only proxy, Random Forest led macro-F1 and HistGradientBoosting led balanced accuracy, with no model leading every class. The PeMS lane schema and station flow/sample totals now pass exact full-cohort consistency checks. The corrected density diagnostic is separate from proxy classifier scores. A density classifier would first need an explicit policy for overlapping bands and station-level lane aggregation, followed by its own chronological test evaluation.

**Sources:** Final Project Report.docx, Conclusions and remaining validation; reports/models/evaluation/evaluation_report.md; reports/models/label_review/pems_schema_density_validation.json; reports/models/label_review/phase3_analysis.md

## Slide 17 — Reproducibility and reference
**Target time:** 0:45

The project code and evidence are retained alongside the report. The acquisition and EDA parsers use the corrected eight-lane, five-field schema. The new validation script scans the complete mainline cohort to reconcile station flow and samples against lane sums and compute the documented density sensitivity. The current classifier and review scripts reproduce metrics against the speed-only proxy; they do not fit a density target. Caltrans PeMS publishes the five-minute station and lane field specification on its traffic data downloads page. The full research reference is Lopez-Garcia, Onieva, Osaba, Masegosa, and Perallos, published in IEEE Transactions on Intelligent Transportation Systems in 2016, volume 17, issue 2, pages 557 to 567, DOI 10.1109/TITS.2015.2491365. Thank you for listening. Before recording, I’ll keep my face visible, aim for a 10-to-20-minute video, upload it to YouTube, and submit the link through the Canvas Final Project Presentation assignment; unlisted publication is available for privacy.

**Sources:** README.md; scripts/build_i5_d12_dataset.py; scripts/eda_i5_d12.py; scripts/validate_d12_station_inventory.py; scripts/train_i5_d12_speed_forecast.py; scripts/analyze_i5_d12_forecast_errors.py; scripts/train_i5_d12_congestion_classifiers.py; scripts/review_i5_congestion_labels.py; scripts/validate_pems_density_conventions.py; Caltrans PeMS field specifications: https://pems.dot.ca.gov/?dnode=pass; data/metadata/paper_method_notes.md
