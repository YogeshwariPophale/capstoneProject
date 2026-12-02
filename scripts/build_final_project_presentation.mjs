import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";
import { constants as fsConstants } from "node:fs";
import { createHash } from "node:crypto";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const RUNTIME_NODE_MODULES = process.env.RUNTIME_NODE_MODULES;
const SKILL_DIR = "C:/Users/hp/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.10127/skills/presentations";
if (!RUNTIME_NODE_MODULES) throw new Error("Set RUNTIME_NODE_MODULES to the bundled workspace packages path.");
const runtimeRequire = createRequire(path.join(RUNTIME_NODE_MODULES, "__presentation_builder__.cjs"));
const { Presentation, PresentationFile } = runtimeRequire("@oai/artifact-tool");
const { finalizePresentation, resolvePresentationFont } = await import(pathToFileURL(path.join(SKILL_DIR, "container_tools/artifact_tool_utils.mjs")).href);

const OUT_DIR = path.join(ROOT, "presentation_output");
const BUILD_DIR = path.join(ROOT, ".presentation_build");
const FINAL_PPTX = path.join(OUT_DIR, "Final Project Presentation.pptx");
const NOTES_MD = path.join(OUT_DIR, "Speaker Notes.md");
const PREVIEW_DIR = path.join(BUILD_DIR, "rendered");
const W = 1280;
const H = 720;
const FONT = resolvePresentationFont({ fontFamily: "Arial" });
const C = {
  ink: "#102A43", body: "#243B53", muted: "#526D82", teal: "#087E8B",
  blue: "#28669B", pale: "#F4F8FA", lightBlue: "#EAF2F8", lightTeal: "#E5F3F1",
  line: "#CBD5DF", white: "#FFFFFF", coral: "#B5473C", amber: "#A65C12",
};

await fs.mkdir(OUT_DIR, { recursive: true });
await fs.mkdir(BUILD_DIR, { recursive: true });
await fs.mkdir(PREVIEW_DIR, { recursive: true });
for (const p of [FINAL_PPTX, NOTES_MD]) {
  if (await fs.stat(p).then(() => true).catch(() => false)) throw new Error(`Output already exists: ${p}`);
}

const presentation = Presentation.create({ slideSize: { width: W, height: H } });
const notes = [];
const slideTitles = [];

function addText(slide, text, x, y, width, height, opts = {}) {
  const sh = slide.shapes.add({
    geometry: "textbox",
    name: opts.name,
    position: { left: x, top: y, width, height },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  sh.text = text;
  sh.text.style = {
    typeface: FONT,
    fontSize: opts.size || "19pt",
    bold: !!opts.bold,
    color: opts.color || C.body,
    alignment: opts.align || "left",
    verticalAlignment: opts.valign || "top",
    autoFit: "shrinkText",
    wrap: "square",
    insets: opts.insets ?? 0,
    ...(opts.italic ? { italic: true } : {}),
  };
  return sh;
}

function addRect(slide, x, y, width, height, fill, line = "none") {
  return slide.shapes.add({
    geometry: "rect",
    position: { left: x, top: y, width, height },
    fill,
    line: { style: "solid", fill: line, width: line === "none" ? 0 : 1 },
  });
}

function addContentSlide(title, number) {
  slideTitles.push(title);
  const slide = presentation.slides.add({ background: { fill: C.white } });
  addText(slide, title, 64, 34, 1148, 54, { size: "30pt", bold: true, color: C.ink, name: `Slide ${number} title` });
  addRect(slide, 64, 101, 88, 4, C.teal);
  addRect(slide, 152, 102, 1064, 1.5, C.line);
  addText(slide, String(number).padStart(2, "0"), 1164, 672, 48, 20, { size: "10pt", color: C.muted, align: "right" });
  return slide;
}

function addNotes(slide, data) {
  const full = `Target ${data.time}\n\n${data.script}\n\nSources: ${data.sources.join("; ")}`;
  slide.speakerNotes.text = full;
  slide.speakerNotes.setVisible(true);
  notes.push({ ...data });
}

async function addImage(slide, relPath, alt, x, y, width, height) {
  const abs = path.join(ROOT, relPath);
  const bytes = await fs.readFile(abs);
  const blob = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  slide.images.add({ blob, contentType: "image/png", alt, fit: "contain", position: { left: x, top: y, width, height } });
}

function addTable(slide, values, x, y, width, height, opts = {}) {
  const rows = values.length;
  const columns = values[0].length;
  const table = slide.tables.add({ rows, columns, left: x, top: y, width, height, values });
  table.styleOptions = { headerRow: true, bandedRows: true };
  table.borders.assign({ style: "solid", fill: C.line, width: 1 });
  for (let r = 0; r < rows; r++) {
    table.rows[r].height = r === 0 ? (opts.headerHeight || 46) : (opts.rowHeight || ((height - (opts.headerHeight || 46)) / (rows - 1)));
    for (let col = 0; col < columns; col++) {
      const cell = table.getCell(r, col);
      cell.fill = r === 0 ? C.ink : (r % 2 === 1 ? C.pale : C.white);
      cell.text.style = {
        typeface: FONT,
        fontSize: r === 0 ? (opts.headerSize || "12pt") : (opts.bodySize || "14pt"),
        bold: r === 0 || (opts.boldFirstColumn && col === 0),
        color: r === 0 ? C.white : C.body,
        alignment: col === 0 ? "left" : "center",
        verticalAlignment: "middle",
        autoFit: "shrinkText",
      };
    }
  }
  return table;
}

// 1. Cover
{
  const slide = presentation.slides.add({ background: { fill: C.pale } });
  slideTitles.push("I-5 Traffic Congestion Analysis and Short-Term Prediction");
  addRect(slide, 0, 0, 16, H, C.teal);
  addText(slide, "I-5 Traffic Congestion Analysis\nand Short-Term Prediction", 82, 150, 1050, 170, { size: "38pt", bold: true, color: C.ink, name: "Presentation title" });
  addRect(slide, 84, 349, 110, 5, C.teal);
  addText(slide, "15-minute speed forecasting and an exploratory\ntraffic-state proxy", 84, 382, 960, 88, { size: "23pt", color: C.body });
  addText(slide, "Yogeshwari Pophale  |  District 12 · I-5 · Northbound and Southbound", 84, 540, 1070, 36, { size: "16pt", color: C.muted });
  addNotes(slide, {
    time: "0:40",
    script: "Hello, I’m Yogeshwari Pophale. My project studies five-minute PeMS observations from I-5 in Caltrans District 12, in both travel directions. I evaluated two related but separate tasks: forecasting average speed 15 minutes ahead, and predicting a four-class state derived from speed. The first task has a continuous target; the second uses an explicitly exploratory speed-only proxy. I’ll walk through the data, the evaluation design, the results, and what the evidence does and does not support.",
    sources: ["Final Project Report.docx, Introduction and Dataset", "reports/models/checkpoints.md"],
  });
}

// 2. Motivation and questions
{
  const slide = addContentSlide("Motivation and study questions", 2);
  addText(slide, "The project asked whether recent detector history can support useful 15-minute-ahead predictions on a defined I-5 cohort.", 68, 132, 1120, 62, { size: "21pt", color: C.body });
  addText(slide, "01", 82, 244, 74, 55, { size: "33pt", bold: true, color: C.teal });
  addText(slide, "Speed forecast", 168, 245, 380, 38, { size: "23pt", bold: true, color: C.ink });
  addText(slide, "How accurately can station-average speed at t+15 be predicted from observations at t and earlier?", 168, 294, 430, 116, { size: "19pt" });
  addRect(slide, 636, 228, 2, 210, C.line);
  addText(slide, "02", 692, 244, 74, 55, { size: "33pt", bold: true, color: C.blue });
  addText(slide, "Traffic-state proxy", 778, 245, 410, 38, { size: "23pt", bold: true, color: C.ink });
  addText(slide, "How do persistence and learned classifiers compare on a future speed-only state label, and which classes are difficult?", 778, 294, 420, 116, { size: "19pt" });
  addText(slide, "A persistence baseline makes the forecast comparison interpretable; chronological splits test performance on later months.", 168, 464, 950, 58, { size: "17pt", color: C.muted });
  addNotes(slide, {
    time: "0:55",
    script: "The motivation was to evaluate short-horizon prediction on a clearly defined, reproducible detector cohort. The first question focuses on continuous speed: can the model improve on the simple assumption that speed stays where it is now? The second asks a different question about traffic-state prediction. Because the reference paper uses both speed and density and its density conventions could not be verified from the available fields, I treated the state classifier as a speed-only proxy. I kept the two tasks separate because regression error in miles per hour and classification scores answer different questions. Chronological splits are important here: the test period occurs after training and validation, which resembles forecasting future observations more closely than a random row split.",
    sources: ["Final Project Report.docx, Introduction and Methodology", "reports/models/i5_d12_speed_forecast_model_card.md", "reports/models/congestion_classifiers/i5_d12_congestion_15m_model_card.md"],
  });
}

// 3. Related work
{
  const slide = addContentSlide("Related work and project scope", 3);
  addText(slide, "Lopez-Garcia et al. (2016)", 72, 144, 500, 42, { size: "24pt", bold: true, color: C.ink });
  addText(slide, "9-km I-5 section in Sacramento\nSeptember 2013 PeMS, five-minute observations\nPoint and section targets\n5-, 15-, and 30-minute forecasts\nHierarchical fuzzy rules with GA/Cross-Entropy optimization", 72, 204, 500, 250, { size: "18pt" });
  addRect(slide, 622, 144, 2, 378, C.line);
  addText(slide, "This project", 682, 144, 480, 42, { size: "24pt", bold: true, color: C.ink });
  addText(slide, "District 12 I-5, 2026 data\nInventory-matched mainline cohort\n15-minute speed forecast with persistence benchmark\nSeparate four-class speed-only proxy\nChronological holdout and class/error review", 682, 204, 500, 242, { size: "18pt" });
  addText(slide, "This is a scoped adaptation of the forecasting question, not a replication or head-to-head comparison.", 72, 560, 1080, 40, { size: "18pt", bold: true, color: C.teal });
  addNotes(slide, {
    time: "0:55",
    script: "The related work is the 2016 paper by Lopez-Garcia and colleagues on short-term traffic congestion forecasting. It studied a nine-kilometer Sacramento I-5 section using September 2013 PeMS observations at five-minute intervals. It defined point and section targets, used traffic states based on speed and density, and examined five-, fifteen-, and thirty-minute horizons with a hierarchical fuzzy-rule method optimized by a Genetic Algorithm and Cross-Entropy hybrid. My project differs in year, corridor cohort, target coverage, model family, and label treatment. I use the paper to motivate the problem and document the state definitions, but I do not claim to reproduce the paper or compare model superiority directly.",
    sources: ["data/metadata/paper_method_notes.md", "Final Project Report.docx, Prior Work", "Lopez-Garcia et al. (2016), DOI: 10.1109/TITS.2015.2491365"],
  });
}

// 4. Data scope
{
  const slide = addContentSlide("Dataset scope and filtering", 4);
  addText(slide, "District 12 daily PeMS files", 74, 156, 290, 42, { size: "22pt", bold: true, color: C.ink, align: "center" });
  addText(slide, "Jan 1–Sep 30, 2026\n235 of 273 requested dates\n38 dates absent locally", 74, 210, 290, 106, { size: "17pt", color: C.body, align: "center" });
  addText(slide, "→", 390, 205, 72, 58, { size: "34pt", bold: true, color: C.teal, align: "center" });
  addText(slide, "Route filter", 480, 156, 290, 42, { size: "22pt", bold: true, color: C.ink, align: "center" });
  addText(slide, "D12 · freeway 5\nNorthbound + southbound\nAll lane types retained for EDA", 480, 210, 290, 106, { size: "17pt", color: C.body, align: "center" });
  addText(slide, "→", 796, 205, 72, 58, { size: "34pt", bold: true, color: C.teal, align: "center" });
  addText(slide, "Model cohort", 886, 156, 300, 42, { size: "22pt", bold: true, color: C.ink, align: "center" });
  addText(slide, "Inventory-matched mainline\n15,563,640 processed ML rows\n362 NB + 353 SB IDs matched", 886, 210, 300, 106, { size: "17pt", color: C.body, align: "center" });
  addRect(slide, 72, 358, 1135, 1.5, C.line);
  addText(slide, "175,057,116", 76, 394, 350, 55, { size: "31pt", bold: true, color: C.teal, align: "center" });
  addText(slide, "district source rows processed", 76, 455, 350, 34, { size: "15pt", color: C.muted, align: "center" });
  addText(slide, "48,382,620", 460, 394, 350, 55, { size: "31pt", bold: true, color: C.blue, align: "center" });
  addText(slide, "I-5 rows retained", 460, 455, 350, 34, { size: "15pt", color: C.muted, align: "center" });
  addText(slide, "715", 845, 394, 350, 55, { size: "31pt", bold: true, color: C.ink, align: "center" });
  addText(slide, "observed station IDs\n9 monthly files · 1.51 GB", 845, 455, 350, 44, { size: "15pt", color: C.muted, align: "center" });
  addText(slide, "Missing local dates describe this collection, not PeMS availability.", 74, 556, 1120, 34, { size: "16pt", italic: true, color: C.muted });
  addNotes(slide, {
    time: "1:00",
    script: "The source was Caltrans PeMS Station 5-Minute data for District 12, freeway 5, northbound and southbound, from January through September 2026. The project processed 175,057,116 district-source rows and retained 48,382,620 I-5 rows across 715 station IDs. Nine monthly compressed files total about 1.51 gigabytes. The local archive has 235 of the 273 calendar dates requested; the 38 missing dates are documented as gaps in the local collection, not as proof that PeMS lacked data. For exploration, all retained lane types were kept. For the main models, the cohort was narrowed to inventory-matched mainline stations. The observed station inventories matched 362 northbound and 353 southbound IDs, which gives the modeling cohort an explicit route-inventory basis.",
    sources: ["data/metadata/acquisition_log.md", "data/processed/d12_i5_2026-01_to_2026-09/manifest.json", "reports/eda/overview/station_inventory_validation.csv", "Final Project Report.docx, Dataset"],
  });
}

// 5. Coverage and quality
{
  const slide = addContentSlide("Coverage and data quality", 5);
  await addImage(slide, "reports/eda/report_figures/02_monthly_data_quality.png", "Monthly observed-data quality and coverage from the project EDA output", 62, 142, 772, 456);
  addText(slide, "September", 872, 164, 300, 38, { size: "22pt", bold: true, color: C.coral });
  addText(slide, "15.7%\nmean observed-data quality", 872, 213, 320, 75, { size: "19pt", bold: true, color: C.ink });
  addText(slide, "85.6%\nof rows below the 90% rule", 872, 317, 320, 74, { size: "19pt", bold: true, color: C.ink });
  addText(slide, "September was excluded from model evaluation. Jan–Aug monthly mean quality ranged from 65.1% to 79.3%; these months were not complete-coverage months.", 872, 432, 326, 142, { size: "16pt", color: C.body });
  addText(slide, "All monthly scans recorded zero duplicate station/time/type keys.", 72, 623, 1080, 28, { size: "15pt", color: C.muted });
  addNotes(slide, {
    time: "0:55",
    script: "The monthly quality scan found zero duplicate station, timestamp, and lane-type keys in every month. It also showed that September coverage was substantially worse: mean observed-data quality was 15.7 percent, and 85.6 percent of September rows fell below the project’s 90 percent observed-data threshold. That is why September was excluded from model evaluation. From January through August, monthly mean quality ranged from 65.1 to 79.3 percent, so those months should not be described as complete. The 90 percent rule is applied at the modeling-window level, together with exact five-minute continuity. This quality check limits how incomplete records can enter the models, but it does not remove every measurement uncertainty.",
    sources: ["reports/eda/report_figures/02_monthly_data_quality.png", "reports/eda/report_figures/temporal_rollup_quality_ge90.csv", "Final Project Report.docx, Monthly coverage and quality results"],
  });
}

// 6. EDA
{
  const slide = addContentSlide("Exploratory speed and occupancy patterns", 6);
  await addImage(slide, "reports/eda/report_figures/05_all_months_hourly_speed_profiles.png", "Hourly speed profiles by month from the all-lane exploratory cohort", 64, 144, 832, 452);
  addText(slide, "August diagnostic", 930, 164, 270, 34, { size: "21pt", bold: true, color: C.ink });
  addText(slide, "17:00\nlowest displayed hourly mean speed\n58.63 mph", 930, 212, 286, 120, { size: "18pt", color: C.body });
  addText(slide, "Occupancy\n0.0187 at 00:00 → 0.0800 at 17:00", 930, 376, 286, 90, { size: "17pt", bold: true, color: C.teal });
  addText(slide, "Descriptive all-lane EDA; interpret with monthly quality coverage.", 72, 623, 1100, 26, { size: "15pt", color: C.muted });
  addNotes(slide, {
    time: "0:55",
    script: "Before restricting to mainline stations, the exploratory analysis described the all-lane data by month, direction, hour, weekday, station, and observed-data quality. This figure compares hourly speed profiles across months. In the recorded August diagnostic, the lowest displayed hourly average speed was 58.63 miles per hour at 5 p.m. Average occupancy in that same all-lane scan rose from 0.0187 at midnight to 0.0800 at 5 p.m. These are descriptive summaries; they do not establish a causal explanation for the pattern. The month-by-month comparison needs to be read alongside the quality chart, because data coverage varies and September is particularly weak.",
    sources: ["reports/eda/report_figures/05_all_months_hourly_speed_profiles.png", "reports/eda/processed_2026-08/temporal_patterns.csv", "reports/eda/processed_2026-08/traffic_relationships.csv"],
  });
}

// 7. Forecast methodology
{
  const slide = addContentSlide("Speed forecast design and time split", 7);
  await addImage(slide, "reports/eda/report_figures/13_chronological_split.png", "Chronological train, validation, and test month split", 60, 157, 724, 370);
  addText(slide, "Target and filters", 820, 153, 368, 34, { size: "22pt", bold: true, color: C.ink });
  addText(slide, "Average speed at t+15 minutes\n≥90% observed; exact 5-minute continuity\nInventory-matched mainline, both directions", 820, 202, 384, 116, { size: "17pt" });
  addText(slide, "17 input features", 820, 345, 360, 32, { size: "20pt", bold: true, color: C.teal });
  addText(slide, "Lagged speed (t, t−5, t−10, t−15), flow and occupancy (t, t−5), postmile, direction, and time features.", 820, 389, 385, 92, { size: "16pt" });
  addText(slide, "Jan–May: 5,608,018 eligible; 300,000 sampled for fit  |  June: 901,020 eligible; 75,000 sampled for validation  |  Jul–Aug: 1,843,305 full test windows", 70, 558, 1135, 66, { size: "15pt", color: C.muted });
  addNotes(slide, {
    time: "1:05",
    script: "The forecast target is station average speed in miles per hour fifteen minutes after the prediction origin. The seventeen inputs use current and lagged speeds, current and recent flow and occupancy, postmile, direction, and time features. A window needs at least 90 percent observed data on required speed records and exact five-minute continuity, so a gap cannot silently be treated as the next interval. The split follows time: January through May supplied 5,608,018 eligible examples, with a deterministic 300,000 sampled for model fitting. June supplied 901,020 eligible validation windows, with 75,000 sampled for validation metrics. July and August were reserved as a full test set of 1,843,305 examples. September was not evaluated due to quality.",
    sources: ["reports/models/i5_d12_speed_forecast_model_card.md", "reports/eda/report_figures/13_chronological_split.png", "reports/models/evaluation/evaluation_report.md"],
  });
}

// 8. Regression results
{
  const slide = addContentSlide("Speed forecast results", 8);
  addText(slide, "On the full July–August holdout, HistGradientBoosting lowered MAE by 8.4% versus persistence.", 72, 128, 1110, 52, { size: "21pt", bold: true, color: C.teal });
  addTable(slide, [
    ["Split", "Method", "Rows scored", "MAE (mph)", "RMSE (mph)", "R²"],
    ["June validation", "Persistence", "75,000 sample", "1.822", "3.313", "0.833"],
    ["June validation", "HistGradientBoosting", "75,000 sample", "1.682", "2.993", "0.864"],
    ["July–August test", "Persistence", "1,843,305 full", "1.747", "3.198", "0.840"],
    ["July–August test", "HistGradientBoosting", "1,843,305 full", "1.601", "2.858", "0.872"],
  ], 72, 215, 1134, 340, { headerHeight: 48, bodySize: "13pt", headerSize: "11pt", rowHeight: 73 });
  addText(slide, "Test metrics use every eligible holdout window; validation metrics use a deterministic sample.", 72, 589, 1120, 33, { size: "15pt", color: C.muted });
  addNotes(slide, {
    time: "1:10",
    script: "This table separates validation from the final test. On the June validation sample of seventy-five thousand windows, persistence had an MAE of 1.822 miles per hour, while HistGradientBoosting had 1.682. On the complete July–August holdout, persistence had MAE 1.747, RMSE 3.198, and R-squared 0.840. HistGradientBoosting had MAE 1.601, RMSE 2.858, and R-squared 0.872. The test MAE reduction is 8.4 percent relative to persistence. Because all eligible holdout windows were scored, these headline test metrics are not sample estimates. The improvement is meaningful for this defined cohort and split, but the next slide shows why the aggregate does not mean the model performs better in every traffic condition.",
    sources: ["reports/models/evaluation/evaluation_report.md", "reports/models/i5_d12_speed_forecast_model_card.md", "Final Project Report.docx, Speed regression"],
  });
}

// 9. Error strata
{
  const slide = addContentSlide("Forecast errors depend on speed and transition size", 9);
  await addImage(slide, "reports/models/evaluation/figures/mae_by_speed_and_transition.png", "Full-holdout MAE by target speed and speed-change size", 58, 150, 736, 442);
  addText(slide, "Below 30 mph", 835, 165, 320, 33, { size: "21pt", bold: true, color: C.coral });
  addText(slide, "HGB 6.473 mph\nPersistence 5.020 mph\n20,707 windows", 835, 210, 338, 104, { size: "18pt", color: C.body });
  addText(slide, "Target change >15 mph", 835, 350, 350, 34, { size: "20pt", bold: true, color: C.ink });
  addText(slide, "HGB 16.888 mph\nPersistence 21.102 mph\n17,244 windows", 835, 399, 338, 103, { size: "18pt", color: C.body });
  addText(slide, "Speed bands describe error strata; they are not congestion labels.", 70, 621, 1090, 26, { size: "15pt", color: C.muted });
  addNotes(slide, {
    time: "1:10",
    script: "The error review makes the aggregate improvement more specific. For targets below thirty miles per hour, HistGradientBoosting MAE was 6.473 miles per hour, worse than persistence at 5.020, across 20,707 windows. For targets between thirty and fifty miles per hour, the methods were nearly tied: 6.122 versus 6.140. When the target speed changed by more than fifteen miles per hour, the model’s MAE was 16.888 compared with 21.102 for persistence, across 17,244 windows. That is an improvement over the baseline, but a large absolute error remains. The figure’s target-speed bands are diagnostic strata for model error. They are not the congestion state definitions used in the separate classifier.",
    sources: ["reports/models/evaluation/figures/mae_by_speed_and_transition.png", "reports/models/i5_d12_forecast_error_subgroups.csv", "reports/models/i5_d12_forecast_error_review.md"],
  });
}

// 10. Subgroup and reviewed errors
{
  const slide = addContentSlide("Holdout patterns and reviewed misses", 10);
  await addImage(slide, "reports/models/evaluation/figures/mae_by_hour.png", "Full-holdout speed forecast MAE by hour", 58, 150, 732, 440);
  addText(slide, "Hourly MAE", 834, 160, 310, 34, { size: "21pt", bold: true, color: C.ink });
  addText(slide, "Lowest 1.174 mph at 02:00\nHighest 2.060 mph at 17:00", 834, 207, 356, 83, { size: "17pt" });
  addText(slide, "Other test slices", 834, 329, 310, 34, { size: "20pt", bold: true, color: C.teal });
  addText(slide, "Northbound 1.540 mph\nSouthbound 1.659 mph\nWeekday 1.736 mph\nWeekend 1.340 mph", 834, 376, 356, 130, { size: "17pt" });
  addText(slide, "Reviewed case: SB station 1204886, 14.9 → 82.4 mph in 15 min; cause unresolved.", 70, 612, 1110, 40, { size: "15pt", color: C.muted });
  addNotes(slide, {
    time: "1:10",
    script: "Other full-test slices also varied. The lowest hourly MAE was 1.174 miles per hour at 2 a.m.; the highest was 2.060 at 5 p.m. Northbound MAE was 1.540 across 895,730 windows, and southbound was 1.659 across 947,575. Weekday MAE was 1.736 across 1,214,698 windows, versus 1.340 on weekends across 628,607 windows. The error review also examined the largest misses. The top one hundred absolute errors all exceeded twenty miles per hour, with a median absolute error of 43.28. One reviewed southbound example at station 1204886 changed from 14.9 to 82.4 miles per hour in fifteen minutes, although both rows reported 100 percent observed. The available evidence could not determine whether that was a real recovery or a detector or aggregation issue, so I do not assign a cause.",
    sources: ["reports/models/evaluation/figures/mae_by_hour.png", "reports/models/i5_d12_forecast_error_subgroups.csv", "reports/models/i5_d12_forecast_largest_errors.csv", "reports/models/i5_d12_forecast_error_review.md"],
  });
}

// 11. Classification target
{
  const slide = addContentSlide("Classification target: a speed-only proxy", 11);
  addText(slide, "Future speed at t+15 was mapped into four operational labels with severe-first precedence.", 70, 126, 1130, 48, { size: "20pt", color: C.body });
  addTable(slide, [
    ["Proxy class", "Speed threshold (mph)", "July–August test rows"],
    ["Severe", "<24.854848", "10,887"],
    ["Moderate", "24.854848–39.767756", "45,353"],
    ["Slight", ">39.767756–49.709695", "33,526"],
    ["Free", ">49.709695", "1,753,539"],
  ], 74, 204, 760, 360, { headerHeight: 48, bodySize: "14pt", headerSize: "12pt", rowHeight: 78 });
  addText(slide, "1,843,305\ntotal eligible test windows", 892, 264, 300, 74, { size: "23pt", bold: true, color: C.teal, align: "center" });
  addText(slide, "Free = 95.1%\nof test labels", 892, 382, 300, 78, { size: "20pt", bold: true, color: C.ink, align: "center" });
  addText(slide, "Proxy only: the paper’s density-plus-speed convention was not validated.", 74, 613, 1110, 32, { size: "15pt", color: C.coral });
  addNotes(slide, {
    time: "1:05",
    script: "For the separate classification task, the future speed at t plus fifteen was converted to one of four classes. The speed cutoffs were converted from the reference paper’s printed ranges, which overlap, so the implementation applies severe-first precedence: severe below 24.854848 miles per hour; moderate from 24.854848 to 39.767756; slight above 39.767756 through 49.709695; and free above 49.709695. The test set had 1,753,539 free rows, 33,526 slight, 45,353 moderate, and 10,887 severe, for 1,843,305 total. Free states make up 95.1 percent. This is a speed-only operational proxy. It does not reproduce the paper’s density-plus-speed state labeling, which remains unvalidated.",
    sources: ["reports/models/congestion_classifiers/i5_d12_congestion_15m_model_card.md", "reports/models/label_review/phase3_analysis.md", "data/metadata/paper_method_notes.md"],
  });
}

// 12. Classifier comparison
{
  const slide = addContentSlide("Classifier comparison on the full holdout", 12);
  addText(slide, "All four methods were scored on the same 1,843,305 July–August test windows.", 70, 126, 1130, 42, { size: "20pt", color: C.body });
  addTable(slide, [
    ["Model", "Accuracy", "Balanced accuracy", "Macro-F1", "Weighted-F1"],
    ["Persistence", "0.9722", "0.7145", "0.7147", "0.9722"],
    ["Logistic Regression", "0.9460", "0.7678", "0.6734", "0.9569"],
    ["Random Forest", "0.9708", "0.7611", "0.7273", "0.9721"],
    ["HistGradientBoosting", "0.9464", "0.7974", "0.6858", "0.9574"],
  ], 72, 198, 1134, 360, { headerHeight: 52, bodySize: "14pt", headerSize: "11pt", rowHeight: 77, boldFirstColumn: true });
  addText(slide, "Random Forest leads macro-F1; HistGradientBoosting leads balanced accuracy. No single model leads every metric.", 72, 587, 1125, 44, { size: "17pt", bold: true, color: C.teal });
  addNotes(slide, {
    time: "1:10",
    script: "The classifier comparison uses identical cohort filters, features, chronological splits, and all-row test scoring. Persistence carries the current state forward. Logistic Regression uses standardized inputs with balanced class weights and C equal to one. Random Forest uses 200 trees, minimum leaf size five, square-root feature sampling, and balanced subsampling. HistGradientBoosting uses 100 iterations and 31 leaves with inverse-frequency sample weights. Random Forest had the best macro-F1 at 0.7273. HistGradientBoosting had the best balanced accuracy at 0.7974. Persistence had the highest overall accuracy at 0.9722, but free labels dominate the holdout. Weighted F1 is also high for that reason. The rankings depend on which metric matters; there is no universal winner in this evaluation.",
    sources: ["reports/models/congestion_classifiers/i5_d12_congestion_15m_metrics.csv", "reports/models/congestion_classifiers/i5_d12_congestion_15m_model_card.md", "reports/models/label_review/phase3_analysis.md"],
  });
}

// 13. Per-class recall
{
  const slide = addContentSlide("Per-class recall shows the model trade-offs", 13);
  await addImage(slide, "reports/models/label_review/classifier_class_recall.png", "Full-holdout recall by class for the four classifiers", 64, 148, 818, 455);
  addText(slide, "Best observed recall", 920, 164, 282, 38, { size: "21pt", bold: true, color: C.ink });
  addText(slide, "Free\nPersistence 0.9908", 920, 219, 282, 70, { size: "17pt" });
  addText(slide, "Slight\nHistGradientBoosting 0.6545", 920, 306, 282, 75, { size: "17pt" });
  addText(slide, "Moderate\nRandom Forest 0.7493", 920, 395, 282, 73, { size: "17pt" });
  addText(slide, "Severe\nHistGradientBoosting 0.8530", 920, 481, 282, 74, { size: "17pt" });
  addText(slide, "Headline metrics use all test rows; direction/hour/station error slices use a deterministic 150,000-row sample.", 70, 624, 1120, 27, { size: "14pt", color: C.muted });
  addNotes(slide, {
    time: "1:00",
    script: "The class-recall chart shows why accuracy alone would hide important differences. Persistence had the strongest recall for free at 0.9908. HistGradientBoosting had the best observed slight recall at 0.6545 and severe recall at 0.8530. Random Forest had the strongest moderate recall at 0.7493. Supports are very unequal: the free class has 1,753,539 examples, compared with 33,526 slight, 45,353 moderate, and 10,887 severe. Macro-F1, balanced accuracy, class recall, and confusion matrices give complementary views. The classifier report’s headline comparisons and class recalls use full-holdout outputs. Direction, hour, and station error slices are based on a deterministic 150,000-row sample and are labeled as sample-based.",
    sources: ["reports/models/label_review/classifier_class_recall.png", "reports/models/label_review/phase3_analysis.md", "reports/models/label_review/errors_by_direction_*.csv", "reports/models/label_review/errors_by_hour_*.csv", "reports/models/label_review/errors_by_station_id_*.csv"],
  });
}

// 14. Density sensitivity and limitation
{
  const slide = addContentSlide("Density sensitivity after schema validation", 14);
  await addImage(slide, "reports/models/label_review/pems_density_validated_schema_counts.png", "Candidate density-plus-speed row counts using corrected PeMS lane fields for records with at least 90 percent observed", 62, 147, 780, 448);
  addText(slide, "Full-cohort field audit", 882, 160, 320, 36, { size: "21pt", bold: true, color: C.ink });
  addText(slide, "15,563,640\nmainline rows checked", 882, 207, 315, 72, { size: "20pt", bold: true, color: C.teal });
  addText(slide, "Samples and total_flow matched lane sums on every row.", 882, 286, 310, 66, { size: "16pt", color: C.body });
  addText(slide, "12,531,020\nrows with calculable lane density (80.5%)", 882, 357, 315, 82, { size: "18pt", bold: true, color: C.ink });
  addText(slide, "46,485 non-Free candidate rows at ≥90% observed; descriptive only.", 882, 452, 310, 68, { size: "15pt", color: C.body });
  addText(slide, "Corrected lane schema; overlapping bands need a local target policy. No density classifier was scored.", 72, 622, 1118, 30, { size: "14pt", bold: true, color: C.coral });
  addNotes(slide, {
    time: "1:05",
    script: "A full-cohort check confirmed the 52-column layout consists of 12 station fields and eight five-field lane groups: samples, flow, occupancy, speed, and observed status. Station sample counts exactly matched summed lane samples on all 15,563,640 mainline rows, and station Total Flow matched summed lane flows within 0.1 on all rows. Using lane flow times twelve divided by lane speed in kilometers per hour, averaged over lanes with positive samples and valid measurements, density was calculable on 12,531,020 rows, or 80.5 percent. For rows at least 90 percent observed, the documented severe-first candidate rules gave 8,487,311 Free, 13,800 Slight, 24,185 Moderate, and 8,500 Severe rows. Those are descriptive row counts, not eligible fifteen-minute examples or classifier results. The paper's ranges overlap and do not specify this project's station aggregation rule, so a distinct density classifier still needs an explicit local target policy. Current classifier scores remain attached to the speed-only proxy.",
    sources: ["reports/models/label_review/pems_schema_density_validation.json", "reports/models/label_review/pems_density_speed_cross_tab.csv", "scripts/validate_pems_density_conventions.py", "Caltrans PeMS 5-minute field specifications: https://pems.dot.ca.gov/?dnode=pass", "data/metadata/paper_method_notes.md"],
  });
}

// 15. Milestones and reflection
{
  const slide = addContentSlide("Project milestones and reflection", 15);
  const phases = [
    ["Phase 1 · Acquisition and EDA", "Preserve source files, filter D12 I-5, validate inventories, describe coverage and patterns."],
    ["Phase 2 · Speed forecast", "Define t+15 target, chronological benchmark, full-holdout evaluation, error review."],
    ["Phase 3 · State proxy", "Implement speed-only labels, compare four classifiers, examine class recall and density sensitivity."],
  ];
  const px = [72, 468, 864];
  for (let i = 0; i < phases.length; i++) {
    addText(slide, phases[i][0], px[i], 156, 350, 54, { size: "19pt", bold: true, color: i === 0 ? C.teal : i === 1 ? C.blue : C.ink });
    addText(slide, phases[i][1], px[i], 222, 352, 114, { size: "17pt" });
    if (i < 2) addRect(slide, px[i] + 360, 157, 1.5, 206, C.line);
  }
  addRect(slide, 72, 382, 1126, 1.5, C.line);
  addText(slide, "Reflection", 74, 416, 250, 38, { size: "22pt", bold: true, color: C.ink });
  addText(slide, "This project reinforced that model scores depend on cohort, data quality, and label conventions. A sequential processing run stopped after 16 days, so I optimized the pipeline for parallel day processing and streamed compressed output. Full error analysis also showed that an average gain can coexist with worse low-speed error. I learned to keep the label proxy and density-based reference method distinct until field definitions are verified.", 74, 468, 1110, 122, { size: "18pt", color: C.body });
  addNotes(slide, {
    time: "1:10",
    script: "The work progressed through three phases. First, I acquired and filtered the data, validated station inventories, and described coverage and traffic patterns before narrowing the modeling cohort. Second, I set up a continuous fifteen-minute speed target, compared it with persistence, and reviewed the full holdout and error subgroups. Third, I implemented a clearly named speed-only state proxy, compared four classifiers, and examined minority-class recall and the density-field sensitivity. One practical challenge recorded in the acquisition history was a sequential processing attempt that stopped after sixteen days. I optimized the repeatable processing for parallel day handling and streamed compressed output. My main reflection is that the data and label conventions are part of the modeling method: the full-holdout error review showed an aggregate gain, but it also revealed worse error below thirty miles per hour. I learned to keep the speed proxy separate from the reference paper’s unverified density-based method.",
    sources: ["data/metadata/acquisition_log.md", "reports/models/checkpoints.md", "reports/models/i5_d12_forecast_error_review.md", "reports/models/label_review/phase3_analysis.md"],
  });
}

// 16. Conclusions
{
  const slide = addContentSlide("Conclusions and next validation step", 16);
  addText(slide, "Supported conclusions", 72, 151, 500, 38, { size: "23pt", bold: true, color: C.teal });
  addText(slide, "• HistGradientBoosting improved full-holdout speed MAE by 8.4% over persistence.\n\n• The aggregate gain is not uniform: error was worse below 30 mph.\n\n• Random Forest led proxy macro-F1; HistGradientBoosting led balanced accuracy.\n\n• Free-state dominance makes overall accuracy incomplete.", 72, 206, 514, 330, { size: "18pt" });
  addRect(slide, 632, 149, 2, 430, C.line);
  addText(slide, "Evidence needed next", 686, 151, 500, 38, { size: "23pt", bold: true, color: C.ink });
  addText(slide, "• Specify precedence for overlapping density/speed bands.\n\n• State the station-level lane-density aggregation rule.\n\n• If this target is needed, run a distinct chronological classifier version.\n\n• Keep results separate from the existing speed-only proxy.", 686, 206, 520, 336, { size: "18pt" });
  addText(slide, "Scope: observed D12 I-5 matched-mainline cohort, Jan–Aug usable periods, ≥90% quality rule, 15-minute horizon, and stated proxy.", 72, 612, 1120, 35, { size: "15pt", bold: true, color: C.muted });
  addNotes(slide, {
    time: "1:05",
    script: "My conclusions are limited to the documented District 12 I-5 matched-mainline cohort, the observed usable months, the 90 percent quality rule, the chronological split, and the fifteen-minute horizon. For continuous speed prediction, HistGradientBoosting improved full-holdout MAE by 8.4 percent compared with persistence, but the low-speed analysis showed a clear weakness below thirty miles per hour. For the speed-only proxy, Random Forest led macro-F1 and HistGradientBoosting led balanced accuracy, with no model leading every class. The PeMS lane schema and station flow/sample totals now pass exact full-cohort consistency checks. The corrected density diagnostic is separate from proxy classifier scores. A density classifier would first need an explicit policy for overlapping bands and station-level lane aggregation, followed by its own chronological test evaluation.",
    sources: ["Final Project Report.docx, Conclusions and remaining validation", "reports/models/evaluation/evaluation_report.md", "reports/models/label_review/pems_schema_density_validation.json", "reports/models/label_review/phase3_analysis.md"],
  });
}

// 17. Reproduction and reference
{
  const slide = addContentSlide("Reproducibility and reference", 17);
  addText(slide, "Primary reproduction paths", 72, 150, 500, 38, { size: "22pt", bold: true, color: C.ink });
  addText(slide, "Acquisition and filtering\nscripts/build_i5_d12_dataset.py\n\nInventory validation\nscripts/validate_d12_station_inventory.py\n\nSpeed forecast and error review\nscripts/train_i5_d12_speed_forecast.py\nscripts/analyze_i5_d12_forecast_errors.py", 72, 204, 520, 310, { size: "16pt" });
  addRect(slide, 632, 150, 2, 425, C.line);
  addText(slide, "Classifier and project evidence", 686, 150, 520, 38, { size: "22pt", bold: true, color: C.ink });
  addText(slide, "scripts/train_i5_d12_congestion_classifiers.py\nscripts/review_i5_congestion_labels.py\nscripts/validate_pems_density_conventions.py\nreports/models/evaluation/\nreports/models/label_review/\nFinal Project Report.docx", 686, 204, 510, 190, { size: "15pt" });
  addText(slide, "Related work", 686, 414, 440, 34, { size: "19pt", bold: true, color: C.teal });
  addText(slide, "Lopez-Garcia, P., Onieva, E., Osaba, E., Masegosa, A. D., & Perallos, A. (2016). A Hybrid Method for Short-Term Traffic Congestion Forecasting Using Genetic Algorithms and Cross Entropy. IEEE Transactions on Intelligent Transportation Systems, 17(2), 557–567. doi:10.1109/TITS.2015.2491365", 686, 458, 508, 112, { size: "13pt", color: C.body });
  addNotes(slide, {
    time: "0:45",
    script: "The project code and evidence are retained alongside the report. The acquisition and EDA parsers use the corrected eight-lane, five-field schema. The new validation script scans the complete mainline cohort to reconcile station flow and samples against lane sums and compute the documented density sensitivity. The current classifier and review scripts reproduce metrics against the speed-only proxy; they do not fit a density target. Caltrans PeMS publishes the five-minute station and lane field specification on its traffic data downloads page. The full research reference is Lopez-Garcia, Onieva, Osaba, Masegosa, and Perallos, published in IEEE Transactions on Intelligent Transportation Systems in 2016, volume 17, issue 2, pages 557 to 567, DOI 10.1109/TITS.2015.2491365. Thank you for listening. Before recording, I’ll keep my face visible, aim for a 10-to-20-minute video, upload it to YouTube, and submit the link through the Canvas Final Project Presentation assignment; unlisted publication is available for privacy.",
    sources: ["README.md", "scripts/build_i5_d12_dataset.py", "scripts/eda_i5_d12.py", "scripts/validate_d12_station_inventory.py", "scripts/train_i5_d12_speed_forecast.py", "scripts/analyze_i5_d12_forecast_errors.py", "scripts/train_i5_d12_congestion_classifiers.py", "scripts/review_i5_congestion_labels.py", "scripts/validate_pems_density_conventions.py", "Caltrans PeMS field specifications: https://pems.dot.ca.gov/?dnode=pass", "data/metadata/paper_method_notes.md"],
  });
}

const totalSeconds = notes.reduce((sum, n) => {
  const [m, s] = n.time.split(":").map(Number);
  return sum + m * 60 + s;
}, 0);
const totalTime = `${Math.floor(totalSeconds / 60)}:${String(totalSeconds % 60).padStart(2, "0")}`;
const noteMarkdown = [
  "# Speaker Notes",
  "",
  `**Planned talk length:** ${totalTime} at a steady pace with brief pauses on the result figures. The narration is designed for the required 10–20 minute recording window.`,
  "",
  "Open the PowerPoint Notes pane or Presenter View to use the same notes from inside the deck.",
  "",
  ...notes.flatMap((n, i) => [`## Slide ${i + 1} — ${slideTitles[i]}`, `**Target time:** ${n.time}`, "", n.script, "", `**Sources:** ${n.sources.join("; ")}`, ""]),
].join("\n");
await fs.writeFile(NOTES_MD, noteMarkdown, "utf8");

const candidatePath = path.join(BUILD_DIR, "candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const requirements = {
  explicitTotalSlideCount: 17,
  requiredNativeTableOwnerSlides: [8, 11, 12],
  fontPolicy: { basis: "design", families: [FONT] },
};
let result;
try {
  result = await finalizePresentation({
    ...requirements,
    workspaceDir: ROOT,
    candidatePath,
    finalPath: FINAL_PPTX,
    pythonExecutable: process.env.RUNTIME_PYTHON,
    integrityValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_package_integrity.py"),
    layoutValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_layout_geometry.py"),
    layoutArgs: [
      "--expected-slide-size-emu", "12192000,6858000",
      "--require-native-table-slide", "8",
      "--require-native-table-slide", "11",
      "--require-native-table-slide", "12",
    ],
    requiredNativeTableOwnerSlides: [8, 11, 12],
    fontPolicy: requirements.fontPolicy,
    verifyArtifactToolImport: true,
    receiptPath: path.join(BUILD_DIR, "Final Project Presentation.validation.json"),
  });
} catch (error) {
  // Windows in this managed workspace denies hard-link publication. The finalizer
  // completes all validations before that link step; copy those validated bytes
  // unchanged, then verify the output hash before continuing.
  if (error?.code !== "EPERM" || error?.syscall !== "link") throw error;
  await fs.copyFile(candidatePath, FINAL_PPTX, fsConstants.COPYFILE_EXCL);
  const candidateHash = createHash("sha256").update(await fs.readFile(candidatePath)).digest("hex");
  const finalHash = createHash("sha256").update(await fs.readFile(FINAL_PPTX)).digest("hex");
  if (candidateHash !== finalHash) throw new Error("Final PPTX differs from the validated candidate bytes.");
  result = { finalPath: FINAL_PPTX, exactCopyOfValidatedCandidate: true, sha256: finalHash, finalizerPublication: "Windows hard-link operation unavailable" };
}

const finalDeck = await PresentationFile.importPptx(await runtimeRequire("@oai/artifact-tool").FileBlob.load(FINAL_PPTX));
if (finalDeck.slides.items.length !== notes.length) throw new Error("Final slide count changed after export.");
for (let i = 0; i < finalDeck.slides.items.length; i++) {
  if (!finalDeck.slides.getItem(i).speakerNotes.text.includes(notes[i].script.slice(0, 48))) {
    throw new Error(`Speaker notes did not survive export on slide ${i + 1}.`);
  }
  const blob = await finalDeck.export({ slide: finalDeck.slides.getItem(i), format: "png", scale: 1 });
  await fs.writeFile(path.join(PREVIEW_DIR, `slide-${String(i + 1).padStart(2, "0")}.png`), new Uint8Array(await blob.arrayBuffer()));
}

console.log(JSON.stringify({
  presentation: FINAL_PPTX,
  notes: NOTES_MD,
  slideCount: finalDeck.slides.items.length,
  plannedDuration: totalTime,
  previewDirectory: PREVIEW_DIR,
  finalizer: result,
}, null, 2));

