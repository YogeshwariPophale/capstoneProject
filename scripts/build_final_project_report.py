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
    for row in t.rows:
        cant_split=OxmlElement('w:cantSplit')
        row._tr.get_or_add_trPr().append(cant_split)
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
para(ps[2],'Reporting date: December 3, 2026',10,align=WD_ALIGN_PARAGRAPH.CENTER,after=8)

section(ps[3],'Introduction')
para(ps[4],"This report evaluates short-term traffic forecasting on Caltrans PeMS five-minute observations for I-5 in District 12, both directions. On 1,843,305 eligible July-August holdout windows, gradient boosting reduced 15-minute speed MAE by 8.4% versus persistence, but performed worse below 30 mph. For a separate four-class speed-only proxy, Random Forest led macro-F1 while persistence led accuracy and weighted-F1; HistGradientBoosting led balanced accuracy. The proposed binary congestion target and density-based state model were not evaluated, so classification results apply only to this exploratory proxy.",11,after=5)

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

section(ps[12],'Completed Project Work')
para(ps[13],"The work proceeded in phases, with each decision tied to a data or evaluation need. Phase 1 acquired and preserved raw PeMS files, documented missing dates, built a repeatable District 12 I-5 filter, checked station inventories, and described temporal patterns and data quality. Phase 2 selected an inventory-matched ML cohort and built a leakage-aware 15-minute speed forecast. Phase 3 completed full-holdout regression error review, defined an explicitly exploratory four-class speed proxy, compared four classifiers on common chronological splits, and examined sampled errors by direction, hour, and station. The 90% observed threshold limits reliance on incomplete detector records; exact five-minute continuity prevents gaps from being mistaken for adjacent observations; chronological splits preserve a future-period test. Macro-F1 and balanced accuracy complement accuracy because Free labels dominate the classification cohort.",11,after=5)
cap=image_after(ps[13],ROOT/'reports/eda/report_figures/12_station_inventory_validation.png','Figure 3. Station inventory comparison for the observed cohort. The primary model cohort uses matched mainline stations in both directions.',5.5)
cap=image_after(cap,ROOT/'reports/eda/report_figures/13_chronological_split.png','Figure 4. Chronological training, validation, and holdout periods used for forecasting.',5.5)

section(ps[15],'Experiments and Results')
para(ps[16],"Exploratory analysis. Monthly station records were summarized for coverage, speed observations, observed-data percentage, time patterns, and prediction timestamp alignment. Analysis retained all lane types initially to describe the source; final model scores are restricted to matched ML stations in both directions. A provisional low-speed sensitivity analysis was retained as descriptive evidence and not promoted to a finalized congestion label. The alignment diagnostic showed high timestamp match coverage for 5-, 10-, and 15-minute offsets, while actual model windows still imposed quality and continuity requirements.",11,after=4)
cap=image_after(ps[16],ROOT/'reports/eda/report_figures/05_all_months_hourly_speed_profiles.png','Figure 5. Monthly hourly speed profiles for January-August, the period used for model development and holdout evaluation.',5.4)
cap=image_after(cap,ROOT/'reports/eda/report_figures/03_low_speed_threshold_sensitivity.png','Figure 6. Low-speed threshold sensitivity. These thresholds are exploratory summaries, not validated congestion states.',5.5)

cap=after(cap,"Speed regression. Target: station average speed in mph at t+15. Inputs: speed at t and t-5/t-10/t-15, flow and occupancy at t and t-5, postmile, direction, and time features (17 total). Persistence predicts t+15 speed equals speed at t. The model is HistGradientBoostingRegressor (100 iterations, 31 leaves). January-May training examples: 5,608,018 eligible, 300,000 sampled for fitting; June validation: 901,020 eligible, a deterministic 75,000-row sample scored against persistence to report validation performance. Model parameters were fixed in advance; no hyperparameter search or threshold tuning was performed on validation. July-August test: all 1,843,305 eligible windows, held out chronologically.",11,space=4)
tb=table_after(cap,['Evaluation split','Method','Rows scored','MAE mph','RMSE mph','R2'],[
 ['Validation','Persistence','75,000 sample','1.822','3.313','0.833'],['Validation','Gradient boosting','75,000 sample','1.682','2.993','0.864'],
 ['Test','Persistence','1,843,305 full','1.747','3.198','0.840'],['Test','Gradient boosting','1,843,305 full','1.601','2.858','0.872']],[1.0,1.45,1.35,.8,.85,.55])
cap=after(tb,'Table 2. Regression metrics. Validation uses the deterministic 75,000-row sample; test scores use every eligible July-August holdout example.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
cap=after(cap,"Gradient boosting reduced test MAE by 8.4% relative to persistence. Full-test direction-specific MAE was 1.540 mph northbound (895,730 windows) and 1.659 mph southbound (947,575). July MAE was 1.600 mph (884,734 windows) and August was 1.602 mph (958,571). Weekday MAE was 1.736 mph (1,214,698 windows) versus 1.340 mph on weekends (628,607). Lowest hourly MAE was 1.174 mph at 02:00; highest was 2.060 mph at 17:00.",10,space=4)
cap=image_after(cap,ROOT/'reports/models/evaluation/figures/actual_vs_predicted_hexbin.png','Figure 7. Actual-versus-predicted speed density for the saved 150,000-row test sample; metrics in Table 2 use the full test holdout.',5.4)
cap=image_after(cap,ROOT/'reports/models/evaluation/figures/mae_by_hour.png','Figure 8. Hourly MAE comparison computed on the full eligible test holdout.',5.4)
cap=image_after(cap,ROOT/'reports/models/evaluation/figures/mae_by_speed_and_transition.png','Figure 9. Full-holdout MAE by target-speed band and speed-change magnitude. Speed bands are descriptive error strata, not congestion labels.',5.4)
cap=after(cap,"The principal regression weakness is low target speed: below 30 mph, gradient boosting MAE was 6.473 mph versus 5.020 mph for persistence (20,707 windows). At 30-50 mph, the methods were nearly tied (6.122 versus 6.140 mph). For target changes greater than 15 mph, MAE was 16.888 versus 21.102 mph for persistence (17,244 windows). The largest 100 misses all exceeded 20 mph; median absolute error was 43.28 mph. One reviewed southbound example at station 1204886 rose from 14.9 to 82.4 mph over 15 minutes with 100% observed at both rows; the existing evidence could not determine whether it was a real recovery or detector/aggregation issue.",10,space=5)

para(cap,"Congestion-state classification. The proposal's binary ‘congested in 15 minutes’ target was changed to a four-class speed-only proxy, converted from the reference paper and assigned severe-first precedence: Severe <24.854848 mph; Moderate 24.854848-39.767756 mph; Slight >39.767756-49.709695 mph; Free >49.709695 mph. Caltrans performance reports commonly use below 35 mph as a severe-congestion threshold, with exact definitions set by district; this project did not evaluate that alternative threshold. The inherited proxy is uncalibrated and does not reproduce the paper's density-plus-speed method. The same 17-feature cohort, 90% observed rule, continuity check, t+15 target, and chronological splits were used. A density-plus-speed classifier was deferred to future work because the source intervals overlap and no local lane-to-station aggregation policy was prespecified. SUMO was optional in the proposal and was not pursued.",11,after=4)
tb=table_after(cap,['Test model','Accuracy','Balanced accuracy','Macro-F1','Weighted-F1'],[
 ['Persistence','0.9722','0.7145','0.7147','0.9722'],['Logistic Regression','0.9460','0.7678','0.6734','0.9569'],
 ['Random Forest','0.9708','0.7611','0.7273','0.9721'],['HistGradientBoosting','0.9464','0.7974','0.6858','0.9574']],[2,1,1.2,.9,1])
cap=after(tb,'Table 3. Full-holdout classification metrics for all 1,843,305 test windows.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=4)
cap=after(cap,'Conclusion and Discussion',16,bold=True,before=9,space=3)
cap=after(cap,"This answers RQ4 for the defined proxy: Random Forest beats Logistic Regression and persistence on macro-F1 (0.7273), but persistence wins accuracy (0.9722) and weighted-F1 (0.9722); HistGradientBoosting wins balanced accuracy (0.7974). No model dominates all metrics. Full-holdout recalls were Free 0.9908 (persistence), Slight 0.6545 and Severe 0.8530 (HistGradientBoosting), and Moderate 0.7493 (Random Forest). Per-class precision and F1 are provided below; confusion counts use all 1,843,305 test windows.",10,space=4)
cap=image_after(cap,ROOT/'reports/models/label_review/classifier_macro_comparison.png','Figure 10. Full-holdout comparison of macro-F1 and balanced accuracy.',5.5)
cap=image_after(cap,ROOT/'reports/models/label_review/classifier_class_recall.png','Figure 11. Full-holdout class recall by model; support varies substantially by class.',5.7)
cap=image_after(cap,ROOT/'reports/models/congestion_classifiers/phase3_random_forest_confusion.png','Figure 12. Random Forest confusion matrix from the deterministic 150,000-row sample. The following table reports full-holdout confusion counts.',5.1)
cap=after(cap,"Classifier error analysis and label sensitivity. The saved deterministic 150,000-row test sample was summarized by direction, hour, and station, with error counts, denominators, and rates. These subgroup outputs are sample-based; classifier headline and class-recall results use full-holdout aggregates. The full-cohort lane audit found exact agreement between station samples and lane sample sums on all 15,563,640 mainline rows, and exact station total-flow agreement with lane-flow sums at the stated 0.1 tolerance on all rows. The per-lane density diagnostic is exploratory and does not change the speed-only classifier target or its metrics.",10,space=4)
cap=image_after(cap,ROOT/'reports/models/label_review/sample_nonfree_error_rates.png','Figure 13. Non-Free state error rates by classifier from the saved 150,000-row test sample.',5.4)
cap=image_after(cap,ROOT/'reports/models/label_review/label_candidate_counts.png','Figure 14. Speed-only proxy class counts across processed mainline rows. Candidate density-band counts are documented in the sensitivity paragraph.',5.2)

para(ps[18],'',11,after=0)
para(ps[19],"For the tested 15-minute speed task, gradient boosting improved aggregate MAE over persistence by 8.4%, but the model was worse in the below-30-mph stratum (6.473 versus 5.020 mph MAE). The result therefore does not establish improved forecasting in congestion. For the four-class speed proxy, results are mixed: Random Forest leads macro-F1, persistence leads accuracy and weighted-F1, and HistGradientBoosting leads balanced accuracy. The proposal's binary congestion question and spatial-pattern hypothesis remain untested. These findings apply only to inventory-matched mainline stations, the available dates, chosen quality threshold, split, and target definitions.",11,after=5)

# Focused final synthesis: keep each result once and replace the earlier draft's
# repeated evidence appendix with RQ answers, complete class metrics, limitations,
# implications, and scope decisions.
tail=ps[19]
tail=after(tail,'Exploratory findings and research-question answers',13,bold=True,before=8,space=4)
tail=after(tail,"Mainline-only EDA uses inventory-matched ML stations, both directions, January-August, and rows with at least 90% observed plus a valid speed (8,422,599 rows). Across that cohort, weekday/weekend mean speeds were 64.21/65.74 mph northbound and 64.49/66.82 mph southbound. The lowest pooled hourly means were 57.35 mph northbound at 16:00 and 58.37 mph southbound at 08:00. Monthly direction means ranged from 64.34 to 65.03 mph northbound and 64.88 to 65.68 mph southbound. These describe available qualified records, not seasonal effects; the 38 locally absent dates and quality filtering constrain month comparisons.",10,space=4)
tail=after(tail,"Using a transparent exploratory threshold of speed ≤35 mph, 167,004 qualified mainline records (1.98%) met the cutoff. The highest station-level shares were southbound postmile 105.388 (station 1205286, MAIN 2: 18.5%, 10,226 records), northbound postmile 100.351 (1205088, TUSTIN RANCH: 16.6%, 4,259), and southbound postmile 105.188 (1205276, MAIN 1: 14.0%, 8,283). Across stations, the scan identified 20,652 continuous episodes; 12,085 lasted at least 15 minutes, median duration was 15 minutes, the 90th percentile was 120 minutes, and the longest was 850 minutes. These are station-level candidate hotspots and episodes under a descriptive ≤35 mph rule; they do not establish causes or recurrent bottlenecks. Full station rankings and episode records are saved under reports/eda/overview/mainline_jan_aug_*.",10,space=4)
tail=after(tail,"For the same quality-filtered mainline cohort, Pearson correlations estimated from every twentieth qualified record were speed-flow −0.370, speed-occupancy −0.774, and flow-occupancy +0.742. Mean flow and occupancy also declined across faster speed strata: at ≤30 mph, mean occupancy was 0.253 and flow 443; at ≥65 mph, occupancy was 0.0465 and flow 295. This quantifies cross-sectional relationships, but the study does not trace how flow, speed, and occupancy change through congestion onset and recovery.",10,space=4)
tb=table_after(tail,['Research question / hypothesis','Evidence-based answer'],[
 ['RQ1: NB vs SB patterns by peak hour, day type, season','Partly answered: mainline weekday/weekend, monthly and direction-specific lowest-hour means are quantified for Jan-Aug; 38 missing dates limit seasonal inference.'],
 ['RQ2: hotspot frequency, duration, severity','Partly answered: mainline station shares and ≤35 mph episode frequency/duration are ranked; recurrent bottleneck causes and severity impacts are not validated.'],
 ['RQ3: speed-flow-occupancy relationships','Partly answered: mainline correlations and speed-stratum means are reported; temporal development through congestion is not evaluated.'],
 ['RQ4: 15-minute classification vs LR and persistence','Answered for the four-class proxy: RF leads macro-F1; persistence leads accuracy/weighted-F1; HGB leads balanced accuracy.'],
 ['Central hypothesis','Mixed: aggregate speed-regression MAE improves, low-speed MAE worsens, proxy classification rankings are mixed, and spatial-pattern claims remain untested.']
],[2.15,4.25])
tail=after(tb,'Table 4. Research questions and hypothesis verdicts against the results actually produced.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=5)

tail=after(tail,'Full-holdout class precision, recall, F1, and confusion counts',13,bold=True,before=8,space=4)
import csv
conf_path=ROOT/'reports/models/congestion_classifiers/i5_d12_congestion_15m_confusion_matrices.csv'
conf={}
with conf_path.open(encoding='utf-8',newline='') as f:
    for row in csv.DictReader(f):
        if row['split']=='test': conf[(row['model'],row['actual_state'],row['predicted_state'])]=int(row['count'])
classes=['Free','Slight','Moderate','Severe']
rows=[]
for model in ['persistence','logistic_regression','random_forest','hist_gradient_boosting']:
    for cls in classes:
        tp=conf.get((model,cls,cls),0)
        actual=sum(conf.get((model,cls,p),0) for p in classes)
        predicted=sum(conf.get((model,a,cls),0) for a in classes)
        precision=tp/predicted if predicted else 0
        recall=tp/actual if actual else 0
        f1=2*precision*recall/(precision+recall) if precision+recall else 0
        rows.append([model.replace('_',' ').title(),cls,f'{actual:,}',f'{precision:.4f}',f'{recall:.4f}',f'{f1:.4f}'])
tb=table_after(tail,['Model','Class','Support','Precision','Recall','F1'],rows,[1.65,1.0,1.0,1.0,1.0,0.8])
tail=after(tb,'Table 5. Per-class metrics calculated from the full test confusion-count file; support is 1,843,305 in aggregate.',9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=5)
for cls in classes:
    tail=after(tail,'Full-holdout confusion counts for '+cls+' (actual rows; predicted columns)',10,bold=True,before=4,space=2)
    rows=[]
    for model in ['persistence','logistic_regression','random_forest','hist_gradient_boosting']:
        rows.append([model.replace('_',' ').title()]+[f"{conf.get((model,cls,p),0):,}" for p in classes])
    tb=table_after(tail,['Model']+classes,rows,[1.8,1.15,1.15,1.15,1.15])
    tail=after(tb,'',8,space=2)

tail=after(tail,'Feature contribution and sensitivity',13,bold=True,before=8,space=4)
tail=after(tail,"For the Random Forest speed-proxy classifier, its built-in impurity importance assigned 87.7% of total importance to the eight speed/flow/occupancy inputs, 8.7% to time features, and 3.6% to postmile/direction. Current speed was the largest individual feature (25.1%), followed by speed at t−5 (18.5%), speed at t−10 (11.6%), and current occupancy (10.9%). This is a model-specific split-importance summary; correlated predictors can share importance, so it is not causal evidence and does not replace ablation. The threshold counts above are descriptive sensitivity summaries, not model sensitivity experiments: classifier models were not retrained under alternative labels. The proposed binary <35 mph result remains unmeasured.",10,space=4)
tail=after(tail,'Limitations',13,bold=True,before=8,space=4)
tail=after(tail,"The study uses 230 inventory-matched mainline stations from District 12 I-5 where model windows are eligible; broader source records retain all lane types. PeMS summary speed is absent for ramps, connectors, and some other non-mainline classes because the lane aggregation does not provide a reliable station speed for those types; speed coverage is therefore not expected to equal total row coverage. Missing or invalid required values are excluded by the eligibility checks, not imputed. Quality requires at least 90% observed and exact five-minute continuity across input and target; the source also has 38 locally absent dates, and September is excluded from modeling because 85.6% of rows fall below the quality threshold. The estimator uses a deterministic 300,000-row training sample and one chronological split; no repeated-split or bootstrap uncertainty interval was computed. Validation used for model/metric selection is a deterministic 75,000-row sample for regression and all eligible rows for classification. The classifier's 150,000-row confusion images are illustrative only; full-holdout counts above are authoritative. Speed/occupancy plausibility range checks and the proposed binary congestion evaluation were not performed. Results do not establish generalization beyond this cohort and period.",10,space=4)
tail=after(tail,'Implications and deviations from proposal',13,bold=True,before=8,space=4)
tail=after(tail,"For monitoring, the average regression gain should not justify replacing persistence for low-speed conditions: below 30 mph the tested model is worse. Deployment would require a low-speed fallback or retraining and a dedicated evaluation. For planning, the August station ranks can guide where to inspect data but cannot support investment decisions without recurring, quality-controlled hotspot frequency and duration analysis. Scope changed from 20-40 stations and roughly six months to a matched 230-station I-5 mainline cohort and Jan-Aug modeling, following a broader Jan-Sep acquisition with September excluded for quality. The continuous speed-regression study was added beyond the proposal. Classification changed from binary congestion to an uncalibrated four-class speed proxy; no binary score is claimed. The optional SUMO simulation was not pursued. A <35 mph threshold is a common Caltrans severe-congestion convention, although districts set the threshold for their own reports. The 2016 reference is Lopez-Garcia, P., Onieva, E., Osaba, E., Masegosa, A. D., & Perallos, A. (2016), 'A Hybrid Method for Short-Term Traffic Congestion Forecasting Using Genetic Algorithms and Cross Entropy,' IEEE Transactions on Intelligent Transportation Systems, 17(2), 557-569, doi:10.1109/TITS.2015.2491365.",10,space=4)
tail=after(tail,'Future work',13,bold=True,before=8,space=4)
tail=after(tail,"Extend the current qualified mainline summaries with missing-date-aware seasonal inference and dynamic flow-speed-occupancy trajectories through congestion onset and recovery. Add feature-group ablations and retrain classifiers under the proposal's binary <35 mph target on the same chronological split. A density-based target can be considered only after recording a reproducible lane aggregation and overlap policy; the present severe-first lane-average diagnostic remains exploratory. Reproduce the mainline EDA with scripts/summarize_i5_mainline_eda.py.",10,space=4)
tail=after(tail,'References',13,bold=True,before=8,space=4)
tail=after(tail,'Lopez-Garcia, P., Onieva, E., Osaba, A. D., & Perallos, A. (2016). A Hybrid Method for Short-Term Traffic Congestion Forecasting Using Genetic Algorithms and Cross Entropy. IEEE Transactions on Intelligent Transportation Systems, 17(2), 557-569. https://doi.org/10.1109/TITS.2015.2491365',9,space=3)
tail=after(tail,'Caltrans PeMS. Traffic Data Downloads: Data Format & Field Specifications, Station-Level Fields and Per-Lane Fields. https://pems.dot.ca.gov/?dnode=pass (accessed December 3, 2026).',9,space=5)
tail=after(tail,'Caltrans District 5. Mobility Performance Report, 2025. Defines severe congestion as freeway speed below 35 mph in the report methodology. https://dot.ca.gov/-/media/dot-media/programs/traffic-operations/documents/mpr/2025/2025-d5-q2-a11y.pdf',9,space=5)

doc.save(OUT)
print(OUT)
raise SystemExit(0)
