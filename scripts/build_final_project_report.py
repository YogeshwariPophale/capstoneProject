"""Build the all-phases final capstone report from the project report template."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT=Path(__file__).resolve().parents[1]
TEMPLATE=ROOT/'[Template] Project Report.docx'
OUT=ROOT/'Final Project Report.docx'
doc=Document(TEMPLATE)
ps=doc.paragraphs

def para(p,text,size=11,bold=False,italic=False,align=None,before=0,after=6):
    p.clear(); r=p.add_run(text); r.font.name='Arial'; r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Arial')
    r.font.size=Pt(size); r.bold=bold; r.italic=italic
    p.paragraph_format.space_before=Pt(before); p.paragraph_format.space_after=Pt(after)
    p.paragraph_format.line_spacing=1.05
    if align is not None:p.alignment=align
    return p

def after(anchor,text,size=10,bold=False,italic=False,align=None,before=0,space=5):
    node=OxmlElement('w:p'); anchor._p.addnext(node); p=Paragraph(node,anchor._parent)
    para(p,text,size,bold,italic,align,before,space)
    if bold and size>=13:p.paragraph_format.keep_with_next=True
    return p

def table_after(anchor,headers,rows,widths=None):
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER
    # Repeat the header if Word breaks a long evidence table across pages.
    tr_pr=t.rows[0]._tr.get_or_add_trPr()
    header_repeat=OxmlElement('w:tblHeader');header_repeat.set(qn('w:val'),'true');tr_pr.append(header_repeat)
    borders=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'B7C9D1');borders.append(e)
    t._tbl.tblPr.append(borders)
    for j,v in enumerate(headers):
        c=t.rows[0].cells[j];c.text=str(v);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'D9EAF2');c._tc.get_or_add_tcPr().append(sh)
        for r in c.paragraphs[0].runs:r.bold=True;r.font.size=Pt(8);r.font.name='Arial'
    for row in rows:
        cells=t.add_row().cells
        for j,v in enumerate(row):
            cells[j].text=str(v);cells[j].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cells[j].paragraphs:
                p.paragraph_format.space_after=Pt(1)
                for r in p.runs:r.font.size=Pt(8);r.font.name='Arial'
    if widths:
        for row in t.rows:
            for j,w in enumerate(widths):row.cells[j].width=Inches(w)
    anchor._p.addnext(t._tbl)
    following=t._tbl.getnext()
    if following is None:
        following=OxmlElement('w:p');t._tbl.addnext(following)
    return Paragraph(following,anchor._parent)

def image_after(anchor,path,caption,width=6.15):
    p=after(anchor,'',align=WD_ALIGN_PARAGRAPH.CENTER,space=1)
    p.add_run().add_picture(str(path),width=Inches(width))
    return after(p,caption,size=9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=6)

def section(p,title):
    p=para(p,title,16,after=3,before=9)
    p.paragraph_format.keep_with_next=True
    return p

# Existing template title block and ordered section slots.
para(ps[0],'I-5 Traffic Congestion Analysis and Short-Term Prediction Final Project Report',20,align=WD_ALIGN_PARAGRAPH.CENTER,after=9)
para(ps[1],'Name: Yogeshwari Pophale                                      NetID: Not listed',13,align=WD_ALIGN_PARAGRAPH.CENTER,after=2)
para(ps[2],'Reporting date: December 2, 2026',10,align=WD_ALIGN_PARAGRAPH.CENTER,after=8)

section(ps[3],'Introduction')
para(ps[4],"This report documents the full project from data acquisition through exploratory analysis, forecasting, classifier evaluation, and final conclusions. The study uses Caltrans PeMS five-minute observations for I-5 in District 12, both directions. On 1,843,305 eligible July-August holdout windows, gradient boosting reduced 15-minute speed MAE by 8.4% versus persistence. For the separately defined speed-only congestion proxy, Random Forest led macro-F1 and HistGradientBoosting led balanced accuracy. A full-cohort lane-schema audit now confirms the source field layout and station flow/sample totals. A corrected per-lane density diagnostic is included; density-based classification results remain unreported because the reference thresholds overlap and the project must state its own aggregation and precedence policy.",11,after=5)

section(ps[6],'Prior Work')
para(ps[7],"Lopez-Garcia, Onieva, Osaba, Masegosa, and Perallos (2016) studied a 9-km I-5 section in Sacramento using September 2013 PeMS observations at five-minute intervals. Their work defined point and section targets, described four traffic states using speed and density, and evaluated 5-, 15-, and 30-minute forecasts with a hierarchical fuzzy-rule system optimized by a Genetic Algorithm/Cross-Entropy hybrid. The present project adapts the forecasting question to a different corridor, year, detector cohort, chronological evaluation, and model family; it is not a replication. The paper's printed speed and density intervals overlap. Caltrans PeMS field specifications clarify the 5-minute station and lane fields, while the project uses an explicitly labeled lane-average density candidate rather than claiming a reproduction.",11,after=5)

section(ps[9],'Dataset')
para(ps[10],"The source is the Caltrans PeMS Station 5-Minute district product. The collected period is January 1 through September 30, 2026, for District 12, freeway 5, northbound and southbound. District-wide daily files were filtered to I-5. Processing retained all lane types for exploration; modeling used inventory-matched mainline (ML) stations. The transformation processed 175,057,116 source rows and retained 48,382,620 I-5 records across 715 station IDs. Mainline and HOV contributed 15,563,640 and 14,886,960 records, respectively; other retained types were OR 7,917,156, FR 7,511,148, FF 2,030,040, and CD 473,676. The local collection contains 235 of 273 dates, with 38 dates absent; this describes the local files and does not establish PeMS availability. Direction-specific inventory checks matched 362 northbound and 353 southbound observed station IDs. September was excluded from model training/evaluation because 85.6% of its records had less than 90% observed.",11,after=4)
tab=table_after(ps[10],['Period','I-5 rows','Speed observations'],[
 ['Jan 2026','6,177,600','3,888,000'],['Feb 2026','5,765,760','3,628,800'],['Mar 2026','4,933,500','3,105,000'],
 ['Apr 2026','5,353,920','3,369,600'],['May 2026','5,971,680','3,758,400'],['Jun 2026','5,148,000','3,240,000'],
 ['Jul 2026','5,559,840','3,499,200'],['Aug 2026','5,765,760','3,628,800'],['Sep 2026','3,706,560','2,332,800']], [1.4,1.8,2])
cap=after(tab,'Table 1. Monthly processed I-5 record volume and rows with speed observations, as recorded in the monthly scan outputs.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=5)
cap=image_after(cap,ROOT/'reports/eda/report_figures/02_monthly_data_quality.png','Figure 1. Monthly data quality and observed-data coverage. September has substantially lower quality and was excluded from model evaluation.',5.7)
cap=image_after(cap,ROOT/'reports/eda/report_figures/04_prediction_timestamp_alignment.png','Figure 2. Timestamp alignment checks for history and future offsets. These checks assess timestamp coverage; model eligibility additionally requires quality and exact local continuity.',5.7)

section(ps[12],'Intended Tasks and Milestones')
para(ps[13],"The work proceeded in phases, with each decision tied to a data or evaluation need. Phase 1 acquired and preserved raw PeMS files, documented missing dates, built a repeatable District 12 I-5 filter, checked station inventories, and described temporal patterns and data quality. Phase 2 selected an inventory-matched ML cohort and built a leakage-aware 15-minute speed forecast. Phase 3 completed full-holdout regression error review, defined an explicitly exploratory four-class speed proxy, compared four classifiers on common chronological splits, and examined sampled errors by direction, hour, and station. The 90% observed threshold limits reliance on incomplete detector records; exact five-minute continuity prevents gaps from being mistaken for adjacent observations; chronological splits preserve a future-period test. Macro-F1 and balanced accuracy complement accuracy because Free labels dominate the classification cohort.",11,after=5)
cap=image_after(ps[13],ROOT/'reports/eda/report_figures/12_station_inventory_validation.png','Figure 3. Station inventory comparison for the observed cohort. The primary model cohort uses matched mainline stations in both directions.',5.5)
cap=image_after(cap,ROOT/'reports/eda/report_figures/13_chronological_split.png','Figure 4. Chronological training, validation, and holdout periods used for forecasting.',5.5)

section(ps[15],'Experiments and Results')
para(ps[16],"Exploratory analysis. Monthly station records were summarized for coverage, speed observations, observed-data percentage, time patterns, and prediction timestamp alignment. Analysis retained all lane types initially to describe the source; final model scores are restricted to matched ML stations in both directions. A provisional low-speed sensitivity analysis was retained as descriptive evidence and not promoted to a finalized congestion label. The alignment diagnostic showed high timestamp match coverage for 5-, 10-, and 15-minute offsets, while actual model windows still imposed quality and continuity requirements.",11,after=4)
cap=image_after(ps[16],ROOT/'reports/eda/report_figures/01_hourly_profiles_sep2026.png','Figure 5. Example hourly profiles from September 2026; interpret alongside the documented low observed-data quality in that month.',5.4)
cap=image_after(cap,ROOT/'reports/eda/report_figures/03_low_speed_threshold_sensitivity.png','Figure 6. Low-speed threshold sensitivity. These thresholds are exploratory summaries, not validated congestion states.',5.5)

para(cap,"Speed regression. Target: station average speed in mph at t+15. Inputs: speed at t and t-5/t-10/t-15, flow and occupancy at t and t-5, postmile, direction, and time features (17 total). Persistence predicts t+15 speed equals speed at t. The model is HistGradientBoostingRegressor (100 iterations, 31 leaves). January-May training examples: 5,608,018 eligible, 300,000 sampled for fitting; June validation: 901,020 eligible, 75,000 sampled for metric selection; July-August test: all 1,843,305 eligible windows. Test data were held out chronologically.",11,after=4)
tb=table_after(cap,['Evaluation split','Method','Rows scored','MAE mph','RMSE mph','R2'],[
 ['Validation','Persistence','75,000 sample','1.822','3.313','0.833'],['Validation','Gradient boosting','75,000 sample','1.682','2.993','0.864'],
 ['Test','Persistence','1,843,305 full','1.747','3.198','0.840'],['Test','Gradient boosting','1,843,305 full','1.601','2.858','0.872']],[1.0,1.45,1.35,.8,.85,.55])
cap=after(tb,'Table 2. Regression metrics. Validation uses the deterministic 75,000-row sample; test scores use every eligible July-August holdout example.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
cap=after(cap,"Gradient boosting reduced test MAE by 8.4% relative to persistence. Full-test direction-specific MAE was 1.540 mph northbound (895,730 windows) and 1.659 mph southbound (947,575). July MAE was 1.600 mph (884,734 windows) and August was 1.602 mph (958,571). Weekday MAE was 1.736 mph (1,214,698 windows) versus 1.340 mph on weekends (628,607). Lowest hourly MAE was 1.174 mph at 02:00; highest was 2.060 mph at 17:00.",10,space=4)
cap=image_after(cap,ROOT/'reports/models/evaluation/figures/actual_vs_predicted_hexbin.png','Figure 7. Actual-versus-predicted speed density for the saved 150,000-row test sample; metrics in Table 2 use the full test holdout.',5.4)
cap=image_after(cap,ROOT/'reports/models/evaluation/figures/mae_by_hour.png','Figure 8. Hourly MAE comparison computed on the full eligible test holdout.',5.4)
cap=image_after(cap,ROOT/'reports/models/evaluation/figures/mae_by_speed_and_transition.png','Figure 9. Full-holdout MAE by target-speed band and speed-change magnitude. Speed bands are descriptive error strata, not congestion labels.',5.4)
cap=after(cap,"The principal regression weakness is low target speed: below 30 mph, gradient boosting MAE was 6.473 mph versus 5.020 mph for persistence (20,707 windows). At 30-50 mph, the methods were nearly tied (6.122 versus 6.140 mph). For target changes greater than 15 mph, MAE was 16.888 versus 21.102 mph for persistence (17,244 windows). The largest 100 misses all exceeded 20 mph; median absolute error was 43.28 mph. One reviewed southbound example at station 1204886 rose from 14.9 to 82.4 mph over 15 minutes with 100% observed at both rows; the existing evidence could not determine whether it was a real recovery or detector/aggregation issue.",10,space=5)

para(cap,"Congestion-state classification. To compare state prediction without asserting an unresolved density label, the project used speed-only thresholds converted from the reference paper and applied severe-first precedence: Severe <24.854848 mph; Moderate 24.854848-39.767756 mph; Slight >39.767756-49.709695 mph; Free >49.709695 mph. This resolves overlapping printed speed ranges operationally but does not reproduce the paper's density-plus-speed method. The same 17-feature cohort, 90% observed rule, continuity check, t+15 target, and chronological train/validation/test periods were used. Classifiers used imbalance weighting; persistence carried the current state forward.",11,after=4)
tb=table_after(cap,['Test model','Accuracy','Balanced accuracy','Macro-F1','Weighted-F1'],[
 ['Persistence','0.9722','0.7145','0.7147','0.9722'],['Logistic Regression','0.9460','0.7678','0.6734','0.9569'],
 ['Random Forest','0.9708','0.7611','0.7273','0.9721'],['HistGradientBoosting','0.9464','0.7974','0.6858','0.9574']],[2,1,1.2,.9,1])
cap=after(tb,'Table 3. Full-holdout classification metrics for all 1,843,305 test windows.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
cap=after(cap,"The test labels were Free 1,753,539 (95.1%), Slight 33,526, Moderate 45,353, and Severe 10,887. Random Forest had the highest macro-F1 (0.7273); HistGradientBoosting had the highest balanced accuracy (0.7974). Best class recall was Persistence for Free (0.9908), HistGradientBoosting for Slight (0.6545) and Severe (0.8530), and Random Forest for Moderate (0.7493). Thus no classifier led every class, and high accuracy alone would obscure minority-class performance.",10,space=4)
cap=image_after(cap,ROOT/'reports/models/label_review/classifier_macro_comparison.png','Figure 10. Full-holdout comparison of macro-F1 and balanced accuracy.',5.5)
cap=image_after(cap,ROOT/'reports/models/label_review/classifier_class_recall.png','Figure 11. Full-holdout class recall by model; support varies substantially by class.',5.7)
cap=image_after(cap,ROOT/'reports/models/congestion_classifiers/phase3_random_forest_confusion.png','Figure 12. Random Forest confusion matrix for the deterministic 150,000-row test prediction sample; sample counts, not full-holdout counts.',5.1)
cap=after(cap,"Classifier error analysis and label sensitivity. The saved deterministic 150,000-row test sample was summarized by direction, hour, and station, with error counts, denominators, and rates. These subgroup outputs are sample-based; classifier headline and class-recall results use full-holdout aggregates. After correcting the lane schema, the full-cohort audit found exact agreement between station samples and lane sample sums on all 15,563,640 mainline rows, and exact station total-flow agreement with lane-flow sums at the stated 0.1 tolerance on all rows. The corrected density diagnostic is described below and does not change the speed-only classifier target or its metrics.",10,space=4)
cap=image_after(cap,ROOT/'reports/models/label_review/sample_nonfree_error_rates.png','Figure 13. Non-Free state error rates by classifier from the saved 150,000-row test sample.',5.4)
cap=image_after(cap,ROOT/'reports/models/label_review/label_candidate_counts.png','Figure 14. Speed-only proxy class counts across processed mainline rows. Candidate density-band counts are documented in the sensitivity paragraph.',5.2)

section(ps[18],'Conclusion and Discussion')
para(ps[19],"The project completed a documented PeMS acquisition and route filter, inventory validation, exploratory summaries, a leakage-aware 15-minute speed benchmark, full-holdout error review, and a comparable classifier evaluation. Evidence supports an 8.4% lower speed MAE for gradient boosting than persistence on this July-August District 12 ML holdout. For the operational speed-only state target, Random Forest is strongest by macro-F1 while HistGradientBoosting is strongest by balanced accuracy; strong class imbalance makes per-class results essential. A full-cohort audit confirmed the corrected eight-lane, five-field schema and exact agreement of station flow/sample totals with lane sums. A per-lane density sensitivity diagnostic is now available, but a new density-based classifier is not reported because the source paper's thresholds overlap and its lane-to-station aggregation is unspecified for this cohort. Findings remain limited to the selected district, mainline cohort, date window, quality rule, and target definitions; they do not show statewide generalization. Reference: Lopez-Garcia, P., Onieva, E., Osaba, E., Masegosa, A. D., and Perallos, A. (2016). A Hybrid Method for Short-Term Traffic Congestion Forecasting Using Genetic Algorithms and Cross Entropy. IEEE Transactions on Intelligent Transportation Systems, 17(2), 557-567. doi:10.1109/TITS.2015.2491365.",11,after=5)

# Evidence-rich project record. The template's six top-level sections remain in
# their original order; the following labeled subsections provide the fuller
# all-phase account requested. Figures remain separate paragraphs, never table cells.
tail=ps[19]
tail=after(tail,'Project phases and completed milestones',13,bold=True,before=8,space=4)
tail=after(tail,"The project began with acquisition reconnaissance and narrowed to a defensible District 12 I-5 study. Each phase below records the reason for the choice and the repository evidence that supports it.",10,space=4)
tb=table_after(tail,['Phase','Work completed','Why this was done','Evidence'],[
 ['1. Acquisition and EDA','Downloaded district PeMS daily files; filtered D12 I-5 northbound/southbound; validated records, inventory, coverage, quality and time patterns.','Establish provenance, scope, route coverage and usable windows before modeling.','build_i5_d12_dataset.py; acquisition_log.md; station_inventory_validation.csv; reports/eda/'],
 ['2. Speed forecast','Defined a continuous t+15 speed target; built persistence and HistGradientBoosting; chronological evaluation; full-test error and subgroup review.','A continuous target avoided inventing an unapproved congestion label and enabled direct comparison with persistence.','train_i5_d12_speed_forecast.py; analyze_i5_d12_forecast_errors.py; model card; evaluation/'],
 ['3. Congestion proxy','Implemented four transparent speed-only classes; compared four classifiers; reviewed class recall, confusion, sampled errors, and density-field sensitivity.','Evaluate state prediction while explicitly separating a proxy from the paper’s unvalidated density-plus-speed states.','train_i5_d12_congestion_classifiers.py; review_i5_congestion_labels.py; phase3_analysis.md'],
 ['4. Final synthesis','Reconciled sampled and full-holdout estimates; recorded conclusions, limitations and reproducibility paths.','Prevent earlier sampled scores and exploratory thresholds from being mistaken for final evidence.','checkpoints.md; evaluation_report.md; this report']
],[1.0,2.15,1.7,1.75])
tail=after(tb,'Table 4. Completed project phases, decision rationale, and reproducible evidence locations.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)

tail=after(tail,'Acquisition history and processing decisions',13,bold=True,before=8,space=4)
tail=after(tail,"The acquisition log records an initial six-district one-day PeMS Station 5-Minute download dated October 18, 2026. Because the target analysis required a complete, locally available route segment and District 2 was absent from the selector, the project scoped the sustained analysis to District 12 I-5 rather than claim corridor-wide I-5 coverage. The extended D12 source comprised 235 daily plain-text files from a 273-day requested window. The filter retained only District 12, freeway 5, and N/S records while preserving all lane types and raw fields; the modeling cohort was narrowed later to inventory-matched mainline stations.",10,space=4)
tail=after(tail,"Processing examined 175,057,116 district-source rows and retained 48,382,620 I-5 rows. No malformed-width rows were recorded; output contained 715 station IDs. Nine monthly CSV.GZ files total about 1.51 GB. The log records successful gzip CRC verification and monthly row-count agreement with the manifest. Missing local dates are listed in the manifest and were not represented as proof that PeMS lacked those dates. One initial sequential processing attempt stopped after 16 days; the repeatable transformation was optimized for parallel day processing and streaming compressed output, then rerun from unchanged raw files.",10,space=4)
tb=table_after(tail,['Lane type','Northbound rows','Southbound rows','Project treatment'],[
 ['Mainline (ML)','7,781,820','7,781,820','Primary modeling cohort'],['HOV (HV)','7,646,484','7,240,476','Retained for EDA; excluded from primary model'],['On-ramp (OR)','4,330,752','3,586,404','Retained for EDA; excluded from primary model'],['Off-ramp (FR)','3,518,736','3,992,412','Retained for EDA; excluded from primary model'],['Freeway connector (FF)','1,015,020','1,015,020','Retained for EDA; excluded from primary model'],['Collector-distributor (CD)','203,004','270,672','Retained for EDA; excluded from primary model']
],[1.45,1.2,1.2,2.75])
tail=after(tb,'Table 5. Retained I-5 row counts by lane/station type and direction, transcribed from the acquisition manifest.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
tail=after(tail,"Both direction-specific observed station inventories matched completely: 362 northbound observations IDs matched 362 inventory IDs, and 353 southbound IDs matched 353 inventory IDs. There were zero observation-only and zero inventory-only IDs in either direction. The mainline inventory contains 115 northbound and 115 southbound stations; the inventory also records the differing HOV, ramp, connector and CD counts. The model's mainline restriction therefore had an explicit route-inventory basis rather than relying on an arbitrary station-ID filter.",10,space=4)

tail=after(tail,'Monthly coverage and quality results',13,bold=True,before=8,space=4)
tail=after(tail,"Every month had zero duplicate station/time/type keys in the monthly scan. Percent-observed values were present for the scanned records; speed observations were fewer than total rows. Average observed-data quality across Jan-Aug ranged from 65.1% to 79.3%, while September averaged 15.7%. September had 3,173,025 of 3,706,560 rows below 90% observed (85.6%), so it was excluded from model evaluation. This rule leaves the remaining data subject to quality selection too; January-August are not complete-coverage months.",10,space=4)
qualityRows=[
 ['Jan','6,177,600','3,888,000','72.1%','33.0%'],['Feb','5,765,760','3,628,800','74.0%','31.2%'],['Mar','4,933,500','3,105,000','79.3%','26.5%'],['Apr','5,353,920','3,369,600','71.3%','33.7%'],['May','5,971,680','3,758,400','72.4%','32.8%'],['Jun','5,148,000','3,240,000','70.2%','36.1%'],['Jul','5,559,840','3,499,200','65.1%','40.6%'],['Aug','5,765,760','3,628,800','67.1%','38.6%'],['Sep','3,706,560','2,332,800','15.7%','85.6%']
]
tb=table_after(tail,['Month 2026','I-5 rows','Rows with speed','Mean observed','Rows <90% observed'],qualityRows,[.9,1.35,1.35,1.2,1.6])
tail=after(tb,'Table 6. Monthly coverage and quality from the chunked EDA scan. Percentages are reported as recorded in the derived quality summary.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
tail=image_after(tail,ROOT/'reports/eda/report_figures/02_monthly_data_quality.png','Figure 15. Monthly observed-data coverage and quality threshold context. September’s 85.6% below-threshold share explains its exclusion.',5.8)

tail=after(tail,'Exploratory analysis and descriptive findings',13,bold=True,before=8,space=4)
tail=after(tail,"EDA was intentionally run on all retained lane types before the mainline restriction. The monthly scans and selected-month diagnostics covered record counts, duplicate keys, missingness, speed/flow/occupancy, direction, lane type, hour, weekday/weekend, station hot spots, sampling gaps, adjacent timestamps, and 5/10/15-minute alignment. The plots below are descriptive and support the cohort and evaluation decisions; they are not causal claims about traffic operations.",10,space=4)
tail=image_after(tail,ROOT/'reports/eda/report_figures/05_all_months_hourly_speed_profiles.png','Figure 16. Hour-of-day speed profiles by month for the selected all-lane scan. Month-to-month interpretation is conditioned on the quality coverage in Table 6.',5.8)
tail=after(tail,"The August diagnostic contains 5,765,760 records, 715 station IDs, timestamps from August 1 through August 31, and zero duplicate station/time/type rows. August hourly grouping shows mean speeds falling during the daytime, with the lowest displayed hourly average at 17:00 (58.63 mph) and higher overnight levels; average occupancy rises from 0.0187 at 00:00 to 0.0800 at 17:00 in the same all-lane scan. Across the August all-lane summary, mean speeds were 63.21 mph northbound and 63.66 mph southbound. Those descriptive averages include ramps/connectors and are not comparable to the ML-only model cohort as if they were model performance.",10,space=4)
tail=image_after(tail,ROOT/'reports/eda/report_figures/08_weekday_hourly_speed_heatmap.png','Figure 17. Weekday-by-hour heatmap supporting the temporal profile review.',5.6)
tail=image_after(tail,ROOT/'reports/eda/report_figures/06_monday_hourly_speed_by_month.png','Figure 18. Monday hourly profiles across months; compare with monthly quality before interpreting changes.',5.6)
tail=after(tail,"Timestamp scans found 99.826% to 99.963% matching coverage for monthly 15-minute alignment checks; the range reflects the nine monthly scans. This is a diagnostic for matching keys and timestamps, not a guarantee that a usable model window exists. Model eligibility additionally checks quality and exact local continuity. The EDA also tested speed cutoffs of 30, 40 and 50 mph and episode-duration sensitivity. For example, the observed share at 30 mph or lower ranged from about 0.92% to 1.37% by month; at 40 mph or lower it ranged from about 2.31% to 2.90%; and at 50 mph or lower it ranged from about 4.42% to 5.53%. Since those cutoffs were exploratory and no congestion label had yet been validated, these analyses were kept explicitly descriptive.",10,space=4)
tail=image_after(tail,ROOT/'reports/eda/report_figures/03_low_speed_threshold_sensitivity.png','Figure 19. Sensitivity to exploratory low-speed cutoffs. Counts change with the cutoff, so none is treated as a validated event label.',5.8)
tail=image_after(tail,ROOT/'reports/eda/report_figures/07_daywise_hourly_speed_heatmap.png','Figure 20. Day-by-hour descriptive speed pattern from the EDA report figures.',5.6)
tail=image_after(tail,ROOT/'reports/eda/report_figures/12_station_inventory_validation.png','Figure 21. Direction-specific station inventory validation underlying the matched mainline modeling cohort.',5.6)

tail=after(tail,'Regression design and full evaluation',13,bold=True,before=8,space=4)
tail=after(tail,"The regression question was whether a station's average speed could be estimated 15 minutes ahead from information already available at t. The continuous outcome was chosen because it avoids forcing unresolved congestion definitions into the first forecasting benchmark. The 17 features were current speed and 5-, 10-, and 15-minute lagged speeds; current and 5-minute lagged total flow and average occupancy; absolute postmile; direction; cyclic hour, weekday, and month; and weekend indicator. The 90% observed rule and complete five-minute history/target continuity restrict each example to supported measurements. The test period remained July-August and the fitted comparison was evaluated on all eligible test rows.",10,space=4)
tail=image_after(tail,ROOT/'reports/eda/report_figures/18_feature_target_timeline.png','Figure 22. Feature and target timing. Predictors are at t or earlier; the target is at t+15.',5.7)
tb=table_after(tail,['Split','Model','Rows evaluated','MAE mph','RMSE mph','R²'],[
 ['June validation','Persistence','75,000 sample','1.822','3.313','0.833'],['June validation','HistGradientBoosting','75,000 sample','1.682','2.993','0.864'],['July-Aug test','Persistence','1,843,305 full','1.747','3.198','0.840'],['July-Aug test','HistGradientBoosting','1,843,305 full','1.601','2.858','0.872']
],[1.1,1.45,1.3,.8,.85,.55])
tail=after(tb,'Table 7. Regression validation and held-out results. The deterministic validation sample and full-test holdout have different denominators.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
tail=after(tail,"On the full test holdout, the MAE reduction was 0.146 mph, or 8.4% relative to persistence. July and August performance was very similar at 1.600 and 1.602 mph MAE. Northbound MAE was 1.540 mph across 895,730 examples; southbound MAE was 1.659 mph across 947,575. Weekday MAE was 1.736 mph across 1,214,698 rows and weekend MAE was 1.340 mph across 628,607. The 17:00 hour had the highest MAE (2.060 mph), while 02:00 had the lowest (1.174 mph). These stratifications describe where forecast error varied; they do not indicate why the differences occurred.",10,space=4)
tb=table_after(tail,['Full-test stratum','N','GB MAE mph','Persistence MAE mph','Result'],[
 ['Northbound','895,730','1.540','1.673','GB lower'],['Southbound','947,575','1.659','1.817','GB lower'],['July','884,734','1.600','1.741','GB lower'],['August','958,571','1.602','1.753','GB lower'],['Weekday','1,214,698','1.736','1.909','GB lower'],['Weekend','628,607','1.340','1.435','GB lower'],['Target <30 mph','20,707','6.473','5.020','Persistence lower'],['Target 30-50 mph','69,699','6.122','6.140','Near tie'],['Target 50-65 mph','535,294','1.860','2.075','GB lower'],['Target ≥65 mph','1,217,605','1.146','1.296','GB lower'],['Speed change ≤5 mph','1,742,092','1.219','1.254','GB lower'],['Speed change 5-15 mph','83,969','6.389','8.010','GB lower'],['Speed change >15 mph','17,244','16.888','21.102','GB lower']
],[1.65,1.15,1.15,1.45,1.15])
tail=after(tb,'Table 8. Full-holdout regression subgroup MAE. Speed bins and speed-change bins are post-hoc error strata, not congestion labels.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
tail=image_after(tail,ROOT/'reports/eda/report_figures/10_error_by_target_speed.png','Figure 23. Full-holdout regression error by target-speed group.',5.8)
tail=image_after(tail,ROOT/'reports/eda/report_figures/17_error_by_speed_change.png','Figure 24. Forecast error by magnitude of speed change from current speed.',5.8)
tail=image_after(tail,ROOT/'reports/eda/report_figures/11_hourly_error_validation.png','Figure 25. Hourly validation error comparison, based on the June validation sample.',5.8)
tail=image_after(tail,ROOT/'reports/eda/report_figures/16_holdout_by_direction_month.png','Figure 26. July-August full-holdout error by direction and month.',5.8)
tail=image_after(tail,ROOT/'reports/eda/report_figures/14_actual_vs_predicted_density.png','Figure 27. Actual versus predicted distribution. This plot uses the saved deterministic 150,000-row prediction sample; Table 7 uses the complete test holdout.',5.8)
tail=image_after(tail,ROOT/'reports/eda/report_figures/15_residual_distribution.png','Figure 28. Residual distribution for the saved test prediction sample; use full-holdout tables for headline metrics.',5.8)
tail=after(tail,"The first regression milestone reported test-sample MAE of 1.610 mph for gradient boosting and 1.760 mph for persistence. The later streamed full-holdout analysis superseded these estimates with 1.601 and 1.747 mph. The document preserves that progression so the earlier checkpoint is not confused with final test metrics. On low target speeds below 30 mph, the trained model was worse than persistence by the reported MAE; this is the clearest use-case weakness in the regression evidence. Abrupt transitions remained hard even though gradient boosting reduced MAE compared with persistence for the >15 mph change stratum.",10,space=4)
tail=after(tail,"The top 100 absolute errors each exceeded 20 mph and their median absolute error was 43.28 mph. The reviewed southbound station 1204886 example at 05:45 on July 16 changed from 14.9 mph to 82.4 mph at 06:00, with 100% observed at both records and subsequent speeds near 80 mph. The stored analysis cannot distinguish a real rapid recovery from detector or aggregation behavior. It remains a review case, not a confirmed data defect.",10,space=4)

tail=after(tail,'Classifier comparison and class-level findings',13,bold=True,before=8,space=4)
tail=after(tail,"Classification was added as a separate t+15 task after the speed benchmark. The state target was formed from future average speed under a speed-only proxy, with severe-first precedence to make the overlapping source speed ranges operational. All models use the same matched mainline cohort, 17 features, quality and continuity checks, and chronological split. Model fits were capped at 300,000 training examples; all eligible June validation and July-August test examples were scored. Inverse-frequency balancing was used for the learned classifiers; persistence simply carries the current state forward.",10,space=4)
tb=table_after(tail,['Model','Documented configuration'],[
 ['Persistence','Predict current-time state unchanged'],['Logistic Regression','StandardScaler; C=1; balanced class weights; lbfgs; 300 iterations'],['Random Forest','200 trees; min leaf 5; sqrt feature subset; balanced_subsample'],['HistGradientBoosting','100 iterations; 31 leaves; inverse-frequency sample weights']
],[1.7,4.8])
tail=after(tb,'Table 9. Classifier configurations recorded in the model card.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
tb=table_after(tail,['Split','Model','Accuracy','Balanced accuracy','Macro-F1','Weighted-F1'],[
 ['Validation','Persistence','0.9707','0.7109','0.7110','0.9707'],['Validation','Logistic Regression','0.9183','0.7691','0.6470','0.9402'],['Validation','Random Forest','0.9683','0.7644','0.7242','0.9701'],['Validation','HistGradientBoosting','0.9318','0.7996','0.6725','0.9482'],['Test','Persistence','0.9722','0.7145','0.7147','0.9722'],['Test','Logistic Regression','0.9460','0.7678','0.6734','0.9569'],['Test','Random Forest','0.9708','0.7611','0.7273','0.9721'],['Test','HistGradientBoosting','0.9464','0.7974','0.6858','0.9574']
],[.85,1.55,1,1.25,.9,1])
tail=after(tb,'Table 10. All-row classifier metrics on the full June validation and July-August test sets.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
tail=after(tail,"Test labels numbered Free 1,753,539 (95.1%), Slight 33,526, Moderate 45,353 and Severe 10,887, total 1,843,305. As a result, accuracy and weighted-F1 are heavily driven by Free-state performance. Persistence had the highest test accuracy and Free recall (0.9908), Random Forest had the highest macro-F1 (0.7273) and Moderate recall (0.7493), and HistGradientBoosting had the highest balanced accuracy (0.7974), Slight recall (0.6545) and Severe recall (0.8530). No one model led every class or metric. The model choice therefore depends on which errors matter operationally; the project did not assign real-world cost weights.",10,space=4)
tail=image_after(tail,ROOT/'reports/models/label_review/classifier_macro_comparison.png','Figure 29. Full-test macro-F1 and balanced-accuracy comparison; each value is calculated over all 1,843,305 eligible test rows.',5.8)
tail=image_after(tail,ROOT/'reports/models/label_review/classifier_class_recall.png','Figure 30. Recall by class and model on the full test set; note class support differs substantially.',5.8)
tail=image_after(tail,ROOT/'reports/models/congestion_classifiers/phase3_persistence_confusion.png','Figure 31. Persistence confusion matrix from the deterministic 150,000-row test prediction sample.',5.4)
tail=image_after(tail,ROOT/'reports/models/congestion_classifiers/phase3_logistic_regression_confusion.png','Figure 32. Logistic Regression confusion matrix from the deterministic 150,000-row test prediction sample.',5.4)
tail=image_after(tail,ROOT/'reports/models/congestion_classifiers/phase3_random_forest_confusion.png','Figure 33. Random Forest confusion matrix from the deterministic 150,000-row test prediction sample.',5.4)
tail=image_after(tail,ROOT/'reports/models/congestion_classifiers/phase3_hist_gradient_boosting_confusion.png','Figure 34. HistGradientBoosting confusion matrix from the deterministic 150,000-row test prediction sample.',5.4)
tail=after(tail,"The confusion matrices above are visual diagnostics from the deterministic 150,000-row test sample; their displayed counts are not the all-row metrics. Sampled classifier error summaries by direction, hour and station are saved in CSV form. For HistGradientBoosting, the sample's non-Free error rate varied by direction and class: northbound Slight 36.6% (421/1,150), Moderate 15.3% (306/2,005), Severe 18.4% (33/179); southbound Slight 31.2% (512/1,639), Moderate 43.9% (714/1,628), Severe 16.1% (112/697). These are sample-level slices and should not be used as full-holdout class estimates, especially for small supports.",10,space=4)
tail=image_after(tail,ROOT/'reports/models/label_review/sample_nonfree_error_rates.png','Figure 35. Non-Free error rates for the deterministic classifier prediction sample; sample-based subgroup diagnostic.',5.8)

tail=after(tail,'Congestion-label sensitivity and boundaries of interpretation',13,bold=True,before=8,space=4)
tail=after(tail,"The operational proxy defines Severe below 24.854848 mph (<40 km/h), Moderate from 24.854848 to 39.767756 mph (40-64 km/h), Slight above 39.767756 through 49.709695 mph (>64-80 km/h), and Free above 49.709695 mph (>80 km/h). Severe-first precedence resolves the overlapping printed speed ranges for this experiment. The class boundaries are inherited and converted for the proxy; they were not empirically calibrated to District 12 outcomes. They are not equivalent to the reference paper's four density-plus-speed states.",10,space=4)
tail=after(tail,"The corrected input layout is 12 station fields followed by eight five-field lane groups: samples, flow, average occupancy, average speed, and observed status. This matches the Caltrans PeMS 5-minute field specifications. For this diagnostic, each available lane density is computed as lane flow (vehicles per five minutes) multiplied by 12, divided by lane speed converted to km/h; the station-level value is the mean of lanes with positive samples and valid flow and speed. On the complete 15,563,640-row mainline scan, lane sample sums exactly matched station Samples and lane flow sums exactly matched station Total Flow within 0.1 on every row. Candidate density was calculable for 12,531,020 rows (80.5%). Among records with at least 90% observed, severe-first candidate counts were Free 8,487,311, Slight 13,800, Moderate 24,185, Severe 8,500; 0 rows in this quality subset lacked candidate density. These counts are descriptive observations, not eligible t+15 examples or classification metrics.",10,space=4)
tail=image_after(tail,ROOT/'reports/models/label_review/label_candidate_counts.png','Figure 36. Speed-only proxy class counts. Class imbalance motivates reporting per-class classifier results.',5.6)
tail=image_after(tail,ROOT/'reports/models/label_review/pems_density_validated_schema_counts.png','Figure 37. Candidate density-plus-speed row counts under the corrected lane schema for records with at least 90% observed. These counts are descriptive, not classifier scores.',5.6)
tail=after(tail,"The audit validates how the current PeMS fields map and reconcile, but not a unique congestion state for every record. The 2016 paper's density and speed bands overlap at their boundaries; this project applies severe-first precedence only to make the diagnostic reproducible. The paper also does not specify how to aggregate lane density to this project's station-level cohort. Accordingly, the density counts are a documented candidate sensitivity analysis. The classifier metrics in this report remain the scores against the separately defined speed-only proxy. Before presenting a density-based classifier, prespecify the overlap precedence and station aggregation rule, create an independently versioned target, and then run a separate chronological evaluation.",10,space=4)
tail=after(tail,"Caltrans PeMS, Traffic Data Downloads, Data Format & Field Specifications, Station-Level Fields and Per-Lane Fields, https://pems.dot.ca.gov/?dnode=pass (accessed December 2, 2026). The page defines station Samples as the sample count across lanes, Total Flow as five-minute flow summed across lanes, and the repeating lane fields including samples, flow, average speed, and observed status. This official specification informed the corrected schema and row reconciliation checks.",9,space=4)
tail=after(tail,"The paper by Lopez-Garcia et al. used September 2013 PeMS observations from a 9-km Sacramento corridor at five-minute resolution, considered 5-, 15- and 30-minute forecasts, and described four states using speed and density with a hierarchical fuzzy-rule model optimized by a Genetic Algorithm/Cross-Entropy hybrid. The current study differs in corridor, year, station cohort, target coverage, split, model family and label treatment. It is a scoped adaptation of the forecasting question, not a reproduction or head-to-head comparison; the project results do not establish superiority to the paper's method.",10,space=4)

tail=after(tail,'Reproducibility and evidence map',13,bold=True,before=8,space=4)
tail=after(tail,"The repository retains the code and derived records used in the project. The following map gives the primary entry point for each phase; machine-generated metrics, CSVs, figures and model cards are stored beside the corresponding outputs.",10,space=4)
tb=table_after(tail,['Project output','Primary code or record','What it reproduces or documents'],[
 ['Acquisition filter and manifest','scripts/build_i5_d12_dataset.py; data/metadata/acquisition_log.md','Daily-to-monthly I-5 filtering, row totals, missing dates, directions, types, gzip outputs'],
 ['Inventory validation','scripts/validate_d12_station_inventory.py; reports/eda/overview/station_inventory_validation.csv','Direction-matched station IDs and metadata'],
 ['EDA','scripts/eda_i5_d12.py; scripts/extended_eda_i5_d12.py; scripts/eda_diagnostics_i5_d12.py','Monthly scans, time patterns, quality, alignment, speed cutoffs, episode sensitivity and plots'],
 ['Speed benchmark','scripts/train_i5_d12_speed_forecast.py; reports/models/i5_d12_speed_forecast_model_card.md','Feature/target construction, fitting, split, sampled checkpoint metrics and saved model'],
 ['Full error evaluation','scripts/analyze_i5_d12_forecast_errors.py; reports/models/i5_d12_forecast_error_review.md','Full holdout metrics, subgroup errors, largest misses and alignment review'],
 ['Forecast visuals','scripts/create_i5_d12_forecast_visuals.py; reports/models/evaluation/','Plots from saved predictions and metrics; does not retrain'],
 ['Classifier comparison','scripts/train_i5_d12_congestion_classifiers.py; reports/models/congestion_classifiers/','Proxy labels, four models, all-row split metrics, predictions and confusion data'],
 ['Phase 3 analysis','scripts/review_i5_congestion_labels.py; scripts/validate_pems_density_conventions.py; reports/models/label_review/phase3_analysis.md','Class comparisons, sampled error slices, full-cohort lane reconciliation and corrected density sensitivity'],
 ['Milestone log','reports/models/checkpoints.md; README.md','Completed checkpoints, stated remaining validation dependency, repository guide'],
 ['Final report','scripts/build_final_project_report.py; Final Project Report.docx','Template-based report built from the documented result files and figures']
],[1.35,2.3,2.75])
tail=after(tb,'Table 11. Code-to-evidence map for rerunning or auditing the project phases.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
tail=after(tail,"The daily raw PeMS downloads and processed CSV.GZ data are large and are not intended to be committed to GitHub; the repository README describes their location and processing path. The report therefore provides project-wide conclusions and explicit references to code and derived evidence while the full raw/processed data remain local. Reproduction of model fitting requires the corresponding processed data and the fitted model artifacts described in the model cards.",10,space=4)

tail=after(tail,'Conclusions and remaining validation',13,bold=True,before=8,space=4)
tail=after(tail,"1. The acquisition and route-filtering pipeline completed with 48,382,620 retained I-5 records, zero malformed-width rows, monthly outputs matching the manifest, and full observed-station inventory matches in both directions. Coverage gaps and low September quality are explicit constraints on the analyzed period.\n2. On the documented mainline cohort and July-August holdout, HistGradientBoosting improved continuous-speed MAE by 8.4% over persistence. Its low-speed error was worse than persistence below 30 mph, and abrupt transitions remained difficult; this prevents treating the aggregate improvement as uniform across traffic conditions.\n3. For the four-class speed-only proxy, Random Forest led test macro-F1 and HistGradientBoosting led balanced accuracy. Free-state dominance explains why persistence remained strong on accuracy. Per-class recall demonstrates tradeoffs and no universal winner.\n4. Source field structure and internal aggregation passed full-cohort checks: station sample counts equal the sum of lane samples on all 15,563,640 mainline rows, and station total flow equals the sum of lane flows within 0.1 on all rows. The corrected density sensitivity is distinct from the speed-only classifier target.\n5. The reference density-plus-speed classifier remains a separate open evaluation because overlapping thresholds and station-level aggregation require an explicit policy. No density-based classifier scores are claimed here.\n6. Conclusions apply only to the selected D12 I-5 matched-mainline cohort, observed months, ≥90% quality rule, fixed time split, 15-minute horizon, model configurations and proxy definition. They do not demonstrate network-wide or statewide generalization.",10,space=4)
tail=after(tail,"Remaining validation is now a target-definition decision, not a missing field glossary: choose and record precedence for the paper's overlapping state bands and specify how to aggregate lane density at a station. Then construct a distinct target version and rerun the chronological train, validation, and test evaluation before making density-based classifier claims. The present report leaves those results out. No unsupported cause is assigned to data gaps, low-speed weakness, or abrupt-transition outliers.",10,space=4)

# Retain the source template's page geometry and one-column section system.
doc.save(OUT)
print(OUT)
