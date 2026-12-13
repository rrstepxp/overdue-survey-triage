"""
Build the overdue report workbook (xlsx, opens cleanly in Google Sheets and Excel).

Input:  output/categorized_surveys.csv
Output: build/Overdue_SRA_Survey_Report.xlsx (the polished copy lives in output/)
"""
from collections import Counter
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
AS_OF = "2026-12-11"

NAVY, TEAL, LIGHT, AMBER = "1B2A41", "0F766E", "EEF4F3", "FDE68A"
HEAD = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor=NAVY)
GROUP_FILL = PatternFill("solid", fgColor=LIGHT)
THIN = Border(bottom=Side(style="thin", color="D0D7DE"))

CATEGORY_ORDER = [
    ("Mandatory Control", "Mandatory Control: MFA"),
    ("Mandatory Control", "Mandatory Control: Encryption"),
    ("Mandatory Control", "Mandatory Control: SailPoint"),
    ("Mandatory Control", "Mandatory Control: V1/V0 Vulnerability"),
    ("Other Reason", "No Activity"),
    ("Other Reason", "No Response / Feedback"),
    ("Other Reason", "Survey Complete - Pending Closure"),
    ("Other Reason", "Key Management"),
    ("Other Reason", "Vendor Evidence Pending"),
    ("Other Reason", "Incorrect Answers - Returned for Rework"),
    ("Other Reason", "Ownership Change"),
    ("Other Reason", "Decommission in Progress"),
    ("Other Reason", "Risk Exception Pending"),
    ("Other Reason", "Vendor Unsure / Needs Clarification"),
    ("Human Review", "Needs Human Review"),
]

NIST = {
    "AC-2": "Account Management", "AC-2(1)": "Account Management | Automated System Account Management",
    "AC-6": "Least Privilege", "AC-17": "Remote Access", "AU-6": "Audit Record Review, Analysis, and Reporting",
    "CA-7": "Continuous Monitoring", "CM-8": "System Component Inventory", "CP-9": "System Backup",
    "IA-2(1)": "Identification and Authentication | MFA to Privileged Accounts",
    "IA-2(2)": "Identification and Authentication | MFA to Non-Privileged Accounts",
    "IA-4": "Identifier Management", "IR-4": "Incident Handling", "PL-2": "System Security and Privacy Plans",
    "RA-5": "Vulnerability Monitoring and Scanning", "SA-4": "Acquisition Process",
    "SA-9": "External System Services", "SC-8": "Transmission Confidentiality and Integrity",
    "SC-12": "Cryptographic Key Establishment and Management", "SC-13": "Cryptographic Protection",
    "SC-17": "Public Key Infrastructure Certificates", "SC-28": "Protection of Information at Rest",
    "SI-2": "Flaw Remediation", "SR-6": "Supplier Assessments and Reviews",
}
MANDATORY_MAP = {"IA-2(1)": "MFA", "IA-2(2)": "MFA", "AC-17": "MFA", "SC-28": "Encryption", "SC-8": "Encryption",
                 "SC-13": "Encryption", "AC-2": "SailPoint", "AC-2(1)": "SailPoint", "AC-6": "SailPoint",
                 "IA-4": "SailPoint", "RA-5": "V1/V0 Vulnerability", "SI-2": "V1/V0 Vulnerability"}

RAW_COLS = ["Survey ID", "Application ID", "App Code", "Application Name", "Application Type", "Vendor",
            "Business Unit", "ISO", "App Manager", "Senior Manager", "SVP", "EVP", "Survey Due Date",
            "Days Overdue", "Percent Complete", "Controls Cited", "Work Notes"]
REPORT_COLS = ["Survey ID", "Application ID", "App Code", "Application Name", "Application Type", "Vendor",
               "Business Unit", "ISO", "App Manager", "Senior Manager", "SVP", "EVP", "Survey Due Date",
               "Days Overdue", "Aging Bucket", "Controls Cited", "Overdue Reason", "Overdue Category",
               "Category Group", "Mandatory Controls Open", "Confidence", "Work Notes"]
WIDTHS = {"Application Name": 20, "Business Unit": 24, "Overdue Reason": 60, "Overdue Category": 34,
          "Work Notes": 80, "Controls Cited": 22, "Vendor": 22, "Mandatory Controls Open": 22,
          "Human Review Note": 50}


def aging(d):
    return "0-30" if d <= 30 else "31-60" if d <= 60 else "61-90" if d <= 90 else "91-180" if d <= 180 else "180+"


def write_table(ws, df, start_row=1, wrap_cols=("Overdue Reason", "Work Notes", "Human Review Note")):
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=start_row, column=j, value=col)
        c.font, c.fill = HEAD, HEAD_FILL
        c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = WIDTHS.get(col, max(12, min(20, len(col) + 2)))
    for i, row in enumerate(df.itertuples(index=False), start_row + 1):
        for j, val in enumerate(row, 1):
            c = ws.cell(row=i, column=j, value=val)
            if df.columns[j - 1] in wrap_cols:
                c.alignment = Alignment(wrap_text=True, vertical="top")
            else:
                c.alignment = Alignment(vertical="top")
    ws.freeze_panes = ws.cell(row=start_row + 1, column=2)
    ws.auto_filter.ref = f"A{start_row}:{get_column_letter(len(df.columns))}{start_row + len(df)}"


def header(ws, row, labels, col=1):
    for j, lab in enumerate(labels, col):
        c = ws.cell(row=row, column=j, value=lab)
        c.font, c.fill = HEAD, HEAD_FILL
        c.alignment = Alignment(horizontal="center", wrap_text=True)


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = Font(bold=True, size=14, color=NAVY)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(italic=True, color="555555")


def main():
    df = pd.read_csv(ROOT / "output" / "categorized_surveys.csv", keep_default_na=False)
    df["Aging Bucket"] = df["Days Overdue"].apply(aging)
    df = df.sort_values(["Category Group", "Overdue Category", "Days Overdue"], ascending=[True, True, False])
    n = len(df)

    wb = Workbook()
    # 1. Overdue Report -------------------------------------------------------
    ws = wb.active
    ws.title = "Overdue Report"
    write_table(ws, df[REPORT_COLS])
    rep_last = n + 1
    R = "'Overdue Report'!"
    col = {c: get_column_letter(i + 1) for i, c in enumerate(REPORT_COLS)}
    rng = lambda c: f"{R}${col[c]}$2:${col[c]}${rep_last}"

    # 2. Raw Export -----------------------------------------------------------
    write_table(wb.create_sheet("Raw Export"), df.sort_values("Survey ID")[RAW_COLS])

    # 3/4. Third-Party and In-House -------------------------------------------
    for name, t in [("Third-Party", "Third-Party"), ("In-House Developed", "In-House Developed")]:
        write_table(wb.create_sheet(name), df[df["Application Type"] == t][REPORT_COLS])

    # 5. Category Breakdown (live formulas) -----------------------------------
    ws = wb.create_sheet("Category Breakdown")
    title(ws, "Overdue SRA Surveys by Category", f"As of {AS_OF}. Counts are live formulas on the Overdue Report sheet.")
    header(ws, 4, ["Category Group", "Overdue Category", "Total", "% of Total", "Third-Party", "In-House Developed", "Avg Days Overdue"])
    r = 5
    for grp, cat in CATEGORY_ORDER:
        ws.cell(r, 1, grp); ws.cell(r, 2, cat)
        ws.cell(r, 3, f'=COUNTIF({rng("Overdue Category")},B{r})')
        ws.cell(r, 4, f"=C{r}/$C${5 + len(CATEGORY_ORDER)}").number_format = "0.0%"
        ws.cell(r, 5, f'=COUNTIFS({rng("Overdue Category")},B{r},{rng("Application Type")},"Third-Party")')
        ws.cell(r, 6, f'=COUNTIFS({rng("Overdue Category")},B{r},{rng("Application Type")},"In-House Developed")')
        ws.cell(r, 7, f'=IFERROR(ROUND(AVERAGEIF({rng("Overdue Category")},B{r},{rng("Days Overdue")}),0),0)')
        if grp == "Mandatory Control":
            for j in range(1, 8):
                ws.cell(r, j).fill = PatternFill("solid", fgColor=AMBER)
        r += 1
    tot = r
    ws.cell(tot, 2, "Total").font = Font(bold=True)
    for j, L in [(3, "C"), (5, "E"), (6, "F")]:
        ws.cell(tot, j, f"=SUM({L}5:{L}{tot - 1})").font = Font(bold=True)
    ws.cell(tot, 4, f"=C{tot}/C{tot}").number_format = "0.0%"

    r = tot + 3
    ws.cell(r - 1, 1, "Rollup by group").font = Font(bold=True, color=NAVY)
    header(ws, r, ["Category Group", "Total", "% of Total"])
    for k, grp in enumerate(["Mandatory Control", "Other Reason", "Human Review"], 1):
        ws.cell(r + k, 1, grp)
        ws.cell(r + k, 2, f'=COUNTIF({rng("Category Group")},A{r + k})')
        ws.cell(r + k, 3, f"=B{r + k}/$C${tot}").number_format = "0.0%"

    r = r + 6
    ws.cell(r - 1, 1, "Aging by category group").font = Font(bold=True, color=NAVY)
    buckets = ["0-30", "31-60", "61-90", "91-180", "180+"]
    header(ws, r, ["Category Group"] + buckets)
    for k, grp in enumerate(["Mandatory Control", "Other Reason", "Human Review"], 1):
        ws.cell(r + k, 1, grp)
        for j, b in enumerate(buckets, 2):
            ws.cell(r + k, j, f'=COUNTIFS({rng("Category Group")},$A{r + k},{rng("Aging Bucket")},"{b}")')
    for c, w in zip("ABCDEFG", [20, 40, 10, 11, 13, 19, 16]):
        ws.column_dimensions[c].width = w

    # 6. Leadership View: category x EVP and category x SVP --------------------
    ws = wb.create_sheet("Leadership View")
    title(ws, "Overdue Reasons by Leader", "Who to escalate to, and for what. Live formulas on the Overdue Report sheet.")
    r = 4
    for level in ["EVP", "SVP"]:
        leaders = df.groupby(level).size().sort_values(ascending=False).index.tolist()
        ws.cell(r, 1, f"By {level}").font = Font(bold=True, size=12, color=NAVY)
        r += 1
        header(ws, r, [level, "Total"] + [c for _, c in CATEGORY_ORDER])
        for k, ldr in enumerate(leaders, 1):
            rr = r + k
            ws.cell(rr, 1, ldr)
            ws.cell(rr, 2, f'=COUNTIF({rng(level)},A{rr})').font = Font(bold=True)
            for j, (_, cat) in enumerate(CATEGORY_ORDER, 3):
                ws.cell(rr, j, f'=COUNTIFS({rng(level)},$A{rr},{rng("Overdue Category")},{get_column_letter(j)}${r})')
        r = r + len(leaders) + 3
    ws.column_dimensions["A"].width = 22
    for j in range(3, 3 + len(CATEGORY_ORDER)):
        ws.column_dimensions[get_column_letter(j)].width = 14
    ws.row_dimensions[5].height = 60

    # 7. Controls Cited -------------------------------------------------------
    ws = wb.create_sheet("Controls Cited")
    title(ws, "NIST SP 800-53 Rev. 5 Controls Cited Across Overdue Surveys",
          "A survey can cite several controls, so counts add up to more than the number of surveys.")
    counts = Counter(c for s in df["Controls Cited"] for c in s.split("; ") if c)
    header(ws, 4, ["Control ID", "Control Name", "Family", "SRA Mandatory Control", "Times Cited", "% of Surveys"])
    for k, (cid, cnt) in enumerate(counts.most_common(), 5):
        ws.cell(k, 1, cid); ws.cell(k, 2, NIST.get(cid, "")); ws.cell(k, 3, cid.split("-")[0])
        ws.cell(k, 4, MANDATORY_MAP.get(cid, "")); ws.cell(k, 5, cnt)
        ws.cell(k, 6, cnt / n).number_format = "0.0%"
        if cid in MANDATORY_MAP:
            ws.cell(k, 4).fill = PatternFill("solid", fgColor=AMBER)
    for c, w in zip("ABCDEF", [12, 58, 8, 24, 12, 12]):
        ws.column_dimensions[c].width = w

    # 8. Human Review Queue ---------------------------------------------------
    hr = df[df["Category Group"] == "Human Review"][["Survey ID", "Application Name", "Application Type",
                                                      "App Manager", "SVP", "Days Overdue", "Human Review Note", "Work Notes"]]
    write_table(wb.create_sheet("Human Review Queue"), hr)

    # 9. About ----------------------------------------------------------------
    ws = wb.create_sheet("About")
    lines = [
        ("Overdue SRA Survey Report (portfolio recreation)", True),
        ("All data is synthetic. Harborline Financial Group, its people, applications and vendors are fictional.", False),
        ("", False),
        ("How it was built", True),
        ("1. Export overdue surveys with work notes from the GRC tool (Raw Export sheet).", False),
        ("2. Run the categorization prompt (prompts/overdue_categorization_prompt.md) in Claude or Copilot.", False),
        ("3. Mandatory control gaps (MFA, encryption, SailPoint, V1/V0 vulns) are categorized first.", False),
        ("4. Anything that does not clearly fit goes to the Human Review Queue instead of being forced.", False),
        ("5. Category Breakdown, Leadership View and Controls Cited summarize the result for escalation.", False),
        ("", False),
        ("Result: a report that took weeks of reading work notes now takes about an hour.", True),
    ]
    for i, (t, b) in enumerate(lines, 1):
        ws.cell(i, 1, t).font = Font(bold=b, size=13 if i == 1 else 11, color=NAVY if b else "000000")
    ws.column_dimensions["A"].width = 110

    out = ROOT / "build" / "Overdue_SRA_Survey_Report.xlsx"
    out.parent.mkdir(exist_ok=True)
    wb.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
