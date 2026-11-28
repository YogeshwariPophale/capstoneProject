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
    return para(p,text,size,bold,italic,align,before,space)

def table_after(anchor,headers,rows,widths=None):
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER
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
    return Paragraph(t._tbl.getnext(),anchor._parent)

def image_after(anchor,path,caption,width=6.15):
    p=after(anchor,'',align=WD_ALIGN_PARAGRAPH.CENTER,space=1)
    p.add_run().add_picture(str(path),width=Inches(width))
    return after(p,caption,size=9,italic=True,align=WD_ALIGN_PARAGRAPH.CENTER,space=6)

def section(p,title):return para(p,title,16,after=3,before=9)

# Existing template title block and ordered section slots.
para(ps[0],'I-5 Traffic Congestion Analysis and Short-Term Prediction Final Project Report',20,align=WD_ALIGN_PARAGRAPH.CENTER,after=9)
para(ps[1],'Name: Yogeshwari Pophale                                      NetID: Not listed',13,align=WD_ALIGN_PARAGRAPH.CENTER,after=2)
para(ps[2],'Reporting date: November 28, 2026',10,align=WD_ALIGN_PARAGRAPH.CENTER,after=8)

section(ps[3],'Introduction')
para(ps[4],"This report documents the full project from data acquisition through exploratory analysis, forecasting, classifier evaluation, and final conclusions. The study uses Caltrans PeMS five-minute observations for I-5 in District 12, both directions. On 1,843,305 eligible July-August holdout windows, gradient boosting reduced 15-minute speed MAE by 8.4% versus persistence. For the separately defined speed-only congestion proxy, Random Forest led macro-F1 and HistGradientBoosting led balanced accuracy. Because the reference paper's density and lane conventions are unresolved in the source fields, classification results describe the operational proxy and are not validated congestion ground truth.",11,after=5)

section(ps[6],'Prior Work')
para(ps[7],"Lopez-Garcia, Onieva, Osaba, Masegosa, and Perallos (2016) studied a 9-km I-5 section in Sacramento using September 2013 PeMS observations at five-minute intervals. Their work defined point and section targets, described four traffic states using speed and density, and evaluated 5-, 15-, and 30-minute forecasts with a hierarchical fuzzy-rule system optimized by a Genetic Algorithm/Cross-Entropy hybrid. The present project adapts the forecasting question to a different corridor, year, detector cohort, chronological evaluation, and model family; it is not a replication. The paper's printed speed intervals overlap and its density definition requires unit and lane interpretation, motivating explicit documentation of the proxy and its limitations.",11,after=5)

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
cap=image_after(cap,ROOT/'reports/eda/report_figures/12_station_inventory_validation.png','Figure 3. Station inventory comparison for the observed cohort. The primary model cohort uses matched mainline stations in both directions.',5.5)
cap=image_after(cap,ROOT/'reports/eda/report_figures/13_chronological_split.png','Figure 4. Chronological training, validation, and holdout periods used for forecasting.',5.5)

section(ps[15],'Experiments and Results')
para(ps[16],"Exploratory analysis. Monthly station records were summarized for coverage, speed observations, observed-data percentage, time patterns, and prediction timestamp alignment. Analysis retained all lane types initially to describe the source; final model scores are restricted to matched ML stations in both directions. A provisional low-speed sensitivity analysis was retained as descriptive evidence and not promoted to a finalized congestion label. The alignment diagnostic showed high timestamp match coverage for 5-, 10-, and 15-minute offsets, while actual model windows still imposed quality and continuity requirements.",11,after=4)
cap=image_after(cap,ROOT/'reports/eda/report_figures/01_hourly_profiles_sep2026.png','Figure 5. Example hourly profiles from September 2026; interpret alongside the documented low observed-data quality in that month.',5.4)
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
cap=after(cap,"Classifier error analysis and label sensitivity. The saved deterministic 150,000-row test sample was summarized by direction, hour, and station, with error counts, denominators, and rates. These subgroup outputs are sample-based; Tables 3 and the class-recall chart use full-holdout aggregates. Candidate density was calculated as (total_flow / samples) x 12 / speed_km_h under an explicit but unverified field/lane assumption. Across 15,563,640 scanned mainline rows, only 395 fell in the paper's 29-37, 37-50, and >50 vehicles/km/lane density bands combined; 3,032,620 rows had no candidate density. This discrepancy motivates validation of units and lane conventions; it does not establish which assumption is wrong.",10,space=4)
cap=image_after(cap,ROOT/'reports/models/label_review/sample_nonfree_error_rates.png','Figure 13. Non-Free state error rates by classifier from the saved 150,000-row test sample.',5.4)
cap=image_after(cap,ROOT/'reports/models/label_review/label_candidate_counts.png','Figure 14. Speed-only proxy class counts across processed mainline rows. Candidate density-band counts are documented in the sensitivity paragraph.',5.2)

section(ps[18],'Conclusion and Discussion')
para(ps[19],"The project completed a documented PeMS acquisition and route filter, inventory validation, exploratory summaries, a leakage-aware 15-minute speed benchmark, full-holdout error review, and a comparable classifier evaluation. Evidence supports an 8.4% lower speed MAE for gradient boosting than persistence on this July-August District 12 ML holdout. For the operational speed-only state target, Random Forest is strongest by macro-F1 while HistGradientBoosting is strongest by balanced accuracy; strong class imbalance makes per-class results essential. These results are limited to the selected district, mainline cohort, date window, quality rule, and target definitions. They do not show statewide generalization or validated congestion-state prediction. The density-plus-speed label remains unresolved because flow units, samples meaning, and lane normalization require authoritative confirmation. Future work should resolve those definitions before relabeling or interpreting classifier scores as paper-compatible congestion outcomes, then review low-speed and abrupt-transition errors with confirmed source conventions. Reference: Lopez-Garcia, P., Onieva, E., Osaba, E., Masegosa, A. D., and Perallos, A. (2016). A Hybrid Method for Short-Term Traffic Congestion Forecasting Using Genetic Algorithms and Cross Entropy. IEEE Transactions on Intelligent Transportation Systems, 17(2), 557-567. doi:10.1109/TITS.2015.2491365.",11,after=5)

# Retain the source template's one-column report system and its order; adjust margins for figure legibility.
for s in doc.sections:
    s.top_margin=Inches(.68);s.bottom_margin=Inches(.68);s.left_margin=Inches(.78);s.right_margin=Inches(.78)
doc.save(OUT)
print(OUT)
