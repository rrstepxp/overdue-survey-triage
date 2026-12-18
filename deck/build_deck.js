// Build the overdue survey readout deck from deck/stats.json.
// Usage: node deck/build_deck.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const S = JSON.parse(fs.readFileSync(path.join(__dirname, "stats.json"), "utf8"));
// Writes to build/ so a rebuild never overwrites the finished deck in output/.
const OUT = path.join(__dirname, "..", "build", "Overdue_SRA_Survey_Readout.pptx");
fs.mkdirSync(path.dirname(OUT), { recursive: true });

const THEME = {
  name: "Overdue Triage",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2333", lt1: "FFFFFF", dk2: "13294B", lt2: "EEF2F6",
    accent1: "C2410C", accent2: "13294B", accent3: "5B7DA8", accent4: "0F766E", accent5: "9CA3AF", accent6: "D9A441",
    hlink: "0F766E", folHlink: "5B7DA8",
  },
};
const HEX = THEME.colors;
// series colors: mandatory, no activity, no response, other, human review
const SERIES = [HEX.accent1, HEX.accent2, HEX.accent3, HEX.accent4, HEX.accent5];
const MUTED = "5B6472";

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.title = "Overdue SRA Survey Readout";
pres.author = "Roshane Stephenson";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Dark",
  background: { color: HEX.dk2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 8.8, h: 1.4, fontSize: 38, bold: true, color: HEX.lt1, fontFace: "Cambria", valign: "bottom" }, text: "" } }],
});
pres.defineSlideMaster({
  title: "DarkTop",
  background: { color: HEX.dk2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.8, w: 8.8, h: 0.8, fontSize: 32, bold: true, color: "FFFFFF", fontFace: "Cambria", valign: "middle", align: "left", margin: 0 }, text: "" } }],
});
pres.defineSlideMaster({
  title: "Content",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.5, 0.5, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.65, fontSize: 22, bold: true, color: HEX.dk2, fontFace: "Cambria", valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Synthetic data · Harborline Financial Group is fictional", options: { x: 0.5, y: 5.25, w: 6, h: 0.25, fontSize: 9, color: MUTED, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.25, w: 0.4, h: 0.25, fontSize: 9, color: MUTED },
});

const chartBase = () => ({
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 10, valAxisLabelFontSize: 9, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 9,
  valGridLine: { color: "E5E7EB", size: 0.5 }, catGridLine: { style: "none" },
  legendFontFace: "+mn-lt", legendFontSize: 10, legendColor: MUTED,
});

const sub = (slide, text, y = 1.05) =>
  slide.addText(text, { x: 0.5, y, w: 9, h: 0.4, fontSize: 14, color: MUTED, margin: 0, isTextBox: true });

const pct = (n) => `${Math.round((n / S.total) * 100)}%`;
const [mand, noAct, noResp, other, human] = S.buckets;

// 1. Title -------------------------------------------------------------------
pres.addSection({ title: "Overview" });
let s = pres.addSlide({ masterName: "Dark", sectionTitle: "Overview" });
s.addText("Clearing 500 Overdue Security Surveys with AI-Assisted Triage", { placeholder: "title" });
s.addText("Sorting overdue SRA risk surveys by root cause so the right leader gets the right escalation", {
  x: 0.6, y: 3.05, w: 8.8, h: 0.6, fontSize: 16, color: "CBD5E1", margin: 0, isTextBox: true,
});
s.addText("Roshane Stephenson · Information Security Risk Management · Portfolio recreation with synthetic data", {
  x: 0.6, y: 4.7, w: 8.8, h: 0.35, fontSize: 11, color: "94A3B8", margin: 0, isTextBox: true,
});
s.addNotes("This is a recreation of a real project using fully synthetic data. The firm, people, apps and vendors are fictional.");

// 2. Problem -----------------------------------------------------------------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Overview" });
s.addText("500 surveys were overdue, with the reasons buried in notes", { placeholder: "title" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 1.35, w: 3.1, h: 3.6, fill: { color: HEX.dk2 }, rectRadius: 0.12, objectName: "problem stat card" });
s.addText([
  { text: String(S.total), options: { fontSize: 66, bold: true, color: "FFFFFF", fontFace: "Cambria", breakLine: true } },
  { text: "overdue SRA surveys across third-party and in-house apps", options: { fontSize: 14, color: "CBD5E1", breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: `${S.over90} more than 90 days late`, options: { fontSize: 14, bold: true, color: HEX.accent6 } },
], { x: 0.75, y: 1.55, w: 2.6, h: 3.2, valign: "top", margin: 0, isTextBox: true });
const probs = [
  ["10 to 20 different reasons", "Each survey stalled for its own reason: a missing control, a silent owner, a vendor waiting on a SOC 2."],
  ["Free-text work notes", "The reason lived in messy, dated notes, not in a field you could filter or count."],
  ["Weeks of manual reading", "Building the overdue report meant reading every thread by hand, so escalations were broad and slow."],
];
probs.forEach(([h, b], i) => {
  const y = 1.35 + i * 1.22;
  s.addShape(pres.shapes.OVAL, { x: 3.95, y: y + 0.08, w: 0.42, h: 0.42, fill: { color: HEX.accent1 }, objectName: `problem marker ${i + 1}` });
  s.addText(String(i + 1), { x: 3.95, y: y + 0.08, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle", margin: 0, isTextBox: true });
  s.addText([
    { text: h, options: { fontSize: 16, bold: true, color: HEX.dk2, breakLine: true } },
    { text: b, options: { fontSize: 13, color: "374151" } },
  ], { x: 4.6, y, w: 4.9, h: 1.1, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("The problem was not effort. It was that nobody could see why surveys were stuck without reading every note.");

// 3. Headline numbers ----------------------------------------------------------
pres.addSection({ title: "Findings" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Findings" });
s.addText("One in three overdue surveys was blocked on a mandatory control", { placeholder: "title" });
sub(s, "Splitting blocked owners from inactive ones changes who you escalate and what you ask for");
const tiles = [
  [S.total, "Total overdue", "All surveys past due date", HEX.dk2],
  [mand, "Mandatory control gap", `${pct(mand)}: MFA, encryption, SailPoint, V1/V0`, HEX.accent1],
  [noAct + noResp, "Inactive owners", `${pct(noAct + noResp)}: ${noAct} no activity, ${noResp} no response`, HEX.accent3],
  [human, "Human review", `${pct(human)}: unclear notes, not forced`, "6B7280"],
];
tiles.forEach(([n, h, b, col], i) => {
  const x = 0.5 + i * 2.3;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.75, w: 2.05, h: 2.6, fill: { color: HEX.lt2 }, rectRadius: 0.1, objectName: `stat tile ${h}` });
  s.addText([
    { text: String(n), options: { fontSize: 48, bold: true, color: col, fontFace: "Cambria", breakLine: true } },
    { text: h, options: { fontSize: 15, bold: true, color: HEX.dk2, breakLine: true } },
    { text: b, options: { fontSize: 12, color: MUTED } },
  ], { x: x + 0.2, y: 1.95, w: 1.7, h: 2.25, valign: "top", margin: 0, isTextBox: true });
});
s.addText(`The remaining ${other} surveys (${pct(other)}) had specific blockers: vendor evidence, ownership changes, key management, rework and more.`, {
  x: 0.5, y: 4.55, w: 9, h: 0.5, fontSize: 13, color: "374151", margin: 0, isTextBox: true,
});
s.addNotes("Mandatory controls are the four SRA controls that block closure. Inactive owners are where targeted escalation moves the number fastest.");

// 4. Category breakdown ---------------------------------------------------------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Findings" });
s.addText("No activity leads, but control gaps add up to a third", { placeholder: "title" });
const cats = S.categories; // ascending by n
const groups = ["Mandatory Control", "Other Reason", "Human Review"];
s.addChart(pres.charts.BAR, groups.map((g) => ({
  name: g, labels: cats.map((c) => c.cat.replace("Mandatory Control: ", "Mandatory: ")), values: cats.map((c) => (c.group === g ? c.n : 0)),
})), {
  x: 0.5, y: 1.1, w: 9, h: 4.05, barDir: "bar", barGrouping: "stacked", overlap: 100, gapWidth: 35,
  chartColors: [HEX.accent1, HEX.accent4, HEX.accent5], showLegend: true, legendPos: "b",
  showValue: true, dataLabelPosition: "inEnd", dataLabelColor: "FFFFFF", dataLabelFormatCode: "0;;;",
  ...chartBase(), catAxisLabelFontSize: 9, valAxisHidden: true, valGridLine: { style: "none" },
});
s.addNotes(cats.slice().reverse().map((c) => `${c.cat}: ${c.n}`).join("\n"));

// 5. Mandatory controls --------------------------------------------------------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Findings" });
s.addText("Mandatory control gaps need a remediation date, not a reminder", { placeholder: "title" });
const mc = [
  ["MFA", "IA-2(1), IA-2(2), AC-17", "Password-only remote or admin access"],
  ["Encryption", "SC-28, SC-8, SC-13", "Unencrypted data at rest or plain FTP"],
  ["SailPoint", "AC-2, AC-6, IA-4", "Manual provisioning and access reviews"],
  ["V1/V0 Vulnerability", "RA-5, SI-2", "Critical scan findings past SLA"],
];
mc.forEach(([k, ctrls, desc], i) => {
  const m = S.mandatory[k];
  const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.95;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.4, h: 1.75, fill: { color: HEX.lt2 }, rectRadius: 0.1, objectName: `mandatory card ${k}` });
  s.addText(String(m.n), { x: x + 0.2, y: y + 0.2, w: 1.2, h: 0.9, fontSize: 44, bold: true, color: HEX.accent1, fontFace: "Cambria", margin: 0, isTextBox: true });
  s.addText("surveys", { x: x + 0.2, y: y + 0.95, w: 1.2, h: 0.3, fontSize: 11, color: MUTED, margin: 0, isTextBox: true });
  s.addText([
    { text: k, options: { fontSize: 16, bold: true, color: HEX.dk2, breakLine: true } },
    { text: desc, options: { fontSize: 12, color: "374151", breakLine: true } },
    { text: `NIST ${ctrls}`, options: { fontSize: 11, color: HEX.accent4, breakLine: true } },
    { text: `Avg ${m.days} days overdue · ${m.tp} third-party`, options: { fontSize: 11, color: MUTED } },
  ], { x: x + 1.5, y: y + 0.18, w: 2.75, h: 1.45, valign: "top", margin: 0, isTextBox: true });
});
s.addNotes("If an app has more than one mandatory gap, the report lists every open gap, and the category goes to the first in priority order.");

// 6. EVP -----------------------------------------------------------------------
pres.addSection({ title: "Who to escalate" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Who to escalate" });
s.addText("Every EVP has both blocked and inactive surveys", { placeholder: "title" });
s.addChart(pres.charts.BAR, S.bucketNames.map((b) => ({ name: b, labels: S.evp.labels, values: S.evp.series[b] })), {
  x: 0.5, y: 1.1, w: 9, h: 4.05, barDir: "bar", barGrouping: "stacked", overlap: 100, gapWidth: 45,
  chartColors: SERIES, showLegend: true, legendPos: "b", showValue: true, dataLabelPosition: "ctr", dataLabelColor: "FFFFFF", dataLabelFormatCode: "0;;;",
  ...chartBase(), catAxisLabelFontSize: 11, valAxisHidden: true, valGridLine: { style: "none" },
});
s.addNotes("Overdue surveys by EVP, split by reason. The Leadership View sheet in the workbook has the full category matrix.");

// 7. SVP -----------------------------------------------------------------------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Who to escalate" });
s.addText("At SVP level, the mix sets the conversation", { placeholder: "title" });
s.addChart(pres.charts.BAR, S.bucketNames.map((b) => ({ name: b, labels: S.svp.labels, values: S.svp.series[b] })), {
  x: 0.5, y: 1.0, w: 9, h: 4.2, barDir: "bar", barGrouping: "stacked", overlap: 100, gapWidth: 30,
  chartColors: SERIES, showLegend: true, legendPos: "b", showValue: true, dataLabelPosition: "ctr", dataLabelColor: "FFFFFF", dataLabelFormatCode: "0;;;",
  ...chartBase(), catAxisLabelFontSize: 9, valAxisHidden: true, valGridLine: { style: "none" },
});
s.addNotes("A leader with mostly orange needs remediation plans for mandatory controls. A leader with mostly navy and blue needs owners to engage.");

// 8. Third-party vs in-house ----------------------------------------------------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Who to escalate" });
s.addText("Third-party apps stall on vendors, in-house on owners", { placeholder: "title" });
const tp = S.typeTotals["Third-Party"], ih = S.typeTotals["In-House Developed"];
s.addChart(pres.charts.BAR, S.bucketNames.map((b, i) => ({ name: b, labels: [`Third-Party (${tp})`, `In-House (${ih})`], values: [S.type["Third-Party"][i], S.type["In-House Developed"][i]] })), {
  x: 0.5, y: 1.15, w: 5.4, h: 3.95, barDir: "col", barGrouping: "percentStacked", overlap: 100, gapWidth: 60,
  chartColors: SERIES, showLegend: true, legendPos: "b", showValue: true, dataLabelPosition: "ctr", dataLabelColor: "FFFFFF",
  ...chartBase(), valAxisHidden: true, valGridLine: { style: "none" },
});
const tpOther = S.type["Third-Party"][3], ihInactive = S.type["In-House Developed"][1] + S.type["In-House Developed"][2];
s.addText([
  { text: "Third-party", options: { fontSize: 16, bold: true, color: HEX.dk2, breakLine: true } },
  { text: `${tpOther} of ${tp} are stuck on other reasons, led by vendor evidence (SOC 2, pen tests) and vendors who need clarification.`, options: { fontSize: 13, color: "374151", breakLine: true } },
  { text: " ", options: { fontSize: 10, breakLine: true } },
  { text: "In-house", options: { fontSize: 16, bold: true, color: HEX.dk2, breakLine: true } },
  { text: `${ihInactive} of ${ih} have no activity or no response. These owners work here, so escalation works.`, options: { fontSize: 13, color: "374151" } },
], { x: 6.2, y: 1.3, w: 3.3, h: 3.6, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Vendor categories are only allowed for third-party apps; the prompt routes in-house 'not sure' notes to human review.");

// 9. Controls cited --------------------------------------------------------------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Who to escalate" });
s.addText("The most cited controls map to the mandatory four", { placeholder: "title" });
const ctr = S.controls.slice().reverse();
s.addChart(pres.charts.BAR, [{ name: "Times cited", labels: ctr.map((c) => c.id), values: ctr.map((c) => c.n) }], {
  x: 0.5, y: 1.1, w: 5.6, h: 4.05, barDir: "bar", gapWidth: 40, chartColors: [HEX.accent4], showLegend: false,
  showValue: true, dataLabelPosition: "outEnd", dataLabelColor: MUTED, ...chartBase(), valAxisHidden: true, valGridLine: { style: "none" },
});
s.addText([
  { text: "Top 10 NIST SP 800-53 r5 controls", options: { fontSize: 15, bold: true, color: HEX.dk2, breakLine: true } },
  { text: "cited across overdue surveys.", options: { fontSize: 13, color: "374151", breakLine: true } },
  { text: " ", options: { fontSize: 10, breakLine: true } },
  { text: "Flaw remediation (SI-2), remote access (AC-17), MFA (IA-2), and encryption at rest (SC-28) lead the list.", options: { fontSize: 13, color: "374151", breakLine: true } },
  { text: " ", options: { fontSize: 10, breakLine: true } },
  { text: "Full counts with control names are on the Controls Cited sheet.", options: { fontSize: 12, color: MUTED } },
], { x: 6.4, y: 1.3, w: 3.1, h: 3.6, valign: "top", margin: 0, isTextBox: true });

// 10. Method ------------------------------------------------------------------------
pres.addSection({ title: "Method and impact" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Method and impact" });
s.addText("How it works: one prompt and a human in the loop", { placeholder: "title" });
const steps = [
  ["Export", "Pull overdue surveys with work notes from the GRC tool"],
  ["Prompt", "Paste the export into Claude or Copilot with the categorization prompt"],
  ["Map", "Match notes to NIST 800-53 and SRA; mandatory controls first"],
  ["Review", "Unclear notes go to a human review queue, never forced"],
  ["Report", "Workbook and charts by EVP and SVP drive targeted escalation"],
];
steps.forEach(([h, b], i) => {
  const x = 0.5 + i * 1.84;
  s.addShape(pres.shapes.OVAL, { x: x + 0.52, y: 1.45, w: 0.62, h: 0.62, fill: { color: i === 3 ? HEX.accent1 : HEX.dk2 }, objectName: `step ${i + 1} marker` });
  s.addText(String(i + 1), { x: x + 0.52, y: 1.45, w: 0.62, h: 0.62, fontSize: 18, bold: true, color: "FFFFFF", align: "center", valign: "middle", margin: 0, isTextBox: true });
  if (i < steps.length - 1) s.addShape(pres.shapes.LINE, { x: x + 1.24, y: 1.76, w: 1.44, h: 0, line: { color: "CBD5E1", width: 1.5, endArrowType: "triangle" }, objectName: `step ${i + 1} arrow` });
  s.addText([
    { text: h, options: { fontSize: 16, bold: true, color: HEX.dk2, breakLine: true } },
    { text: b, options: { fontSize: 12, color: "374151" } },
  ], { x, y: 2.3, w: 1.66, h: 1.8, align: "center", valign: "top", margin: 0, isTextBox: true });
});
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.25, w: 9, h: 0.75, fill: { color: HEX.lt2 }, rectRadius: 0.08, objectName: "rule callout" });
s.addText([
  { text: "The key rule: ", options: { bold: true, color: HEX.accent1 } },
  { text: "never force a category. A wrong label sends an escalation to the wrong person, which is worse than no label.", options: { color: HEX.dk2 } },
], { x: 0.75, y: 4.25, w: 8.5, h: 0.75, fontSize: 14, valign: "middle", margin: 0, isTextBox: true });
s.addNotes("The prompt is in prompts/overdue_categorization_prompt.md. The repo also has a rules-based version so anyone can rerun it without an API key.");

// 11. Impact ------------------------------------------------------------------------
s = pres.addSlide({ masterName: "DarkTop", sectionTitle: "Method and impact" });
s.addText("From weeks of reading to about an hour", { placeholder: "title" });
const impact = [
  ["~1 hr", "to build the overdue report, down from weeks of manually reading work notes"],
  ["2 groups", "owners stuck on a security gap get a fix-by date; owners who went quiet get escalated to their leaders"],
  ["2 fixes", "to stop surveys going overdue again: early warnings before the due date, and reusing last year's answers when nothing changed"],
];
impact.forEach(([n, b], i) => {
  const x = 0.6 + i * 3.0;
  s.addText([
    { text: n, options: { fontSize: 34, bold: true, color: HEX.accent6, fontFace: "Cambria", breakLine: true } },
    { text: b, options: { fontSize: 14, color: "E2E8F0" } },
  ], { x, y: 2.0, w: 2.7, h: 2.2, valign: "top", margin: 0, isTextBox: true });
});
s.addText("Impact figures describe the original project. All data in this recreation is synthetic.", {
  x: 0.6, y: 4.85, w: 8.8, h: 0.3, fontSize: 10, color: "94A3B8", margin: 0, isTextBox: true,
});

(async () => {
  await pres.writeFile({ fileName: OUT });
  const themeMod = process.argv[2];
  if (themeMod) {
    const { applyTheme } = require(themeMod);
    await applyTheme(OUT, THEME);
  }
  console.log("saved", OUT);
})();
