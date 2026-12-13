"""
Rules-based categorizer that applies the logic in prompts/overdue_categorization_prompt.md.

In the original workflow the prompt was run in an LLM (Copilot / Claude) against the export.
This script is a transparent, reproducible stand-in so anyone can run the repo without an
API key and audit exactly why each survey landed in its category. It follows the same rules:
mandatory controls first, newest note breaks ties, never force a category.

Input:  data/raw_export.csv
Output: output/categorized_surveys.csv
        prints agreement with data/ground_truth_labels.csv
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

MANDATORY = [  # order = priority when more than one is open
    ("MFA", "Mandatory Control: MFA",
     r"\bmfa\b|multi-?factor|\bsso\b"),
    ("Encryption", "Mandatory Control: Encryption",
     r"(?<!crypto )\bencrypt(?!ion keys)|\bunencrypted\b|plain ftp|\bno tls\b|data at rest"),
    ("SailPoint", "Mandatory Control: SailPoint",
     r"sail ?point"),
    ("V1/V0 Vulnerability", "Mandatory Control: V1/V0 Vulnerability",
     r"\bv[01]s?\b|critical vuln"),
]
# Other reasons, checked in priority order (most specific blocker first)
OTHER = [
    ("Decommission in Progress", r"decom|retir|sunset"),
    ("Risk Exception Pending", r"exception|risk acceptance"),
    ("Key Management", r"key rotation|key mgmt|key management|keys are stored|\bhsm\b|\bkms\b|sc-12"),
    ("Ownership Change", r"left the firm|no longer the owner|reassign|new (app )?owner|ownership|owner changed"),
    ("Vendor Evidence Pending", r"soc ?2|soc report|pen test|bridge letter|questionnaire back|third party evidence|3rd party docs"),
    ("Vendor Unsure / Needs Clarification", r"not sure|unsure|clarif|dont know|don't know"),
    ("Incorrect Answers - Returned for Rework", r"rework|sent back|reopened|answers wrong|contradict|inconsistent"),
    ("Survey Complete - Pending Closure", r"100% complete|completed 100%|all sections done|finished the survey|owner says complete"),
    ("No Response / Feedback", r"no reply|no response|not responded|no feedback"),
    ("No Activity", r"\b0% complete|not been opened|nothing started"),
]
VENDOR_ONLY = {"Vendor Evidence Pending", "Vendor Unsure / Needs Clarification"}

CONTROL_RE = re.compile(r"\b[A-Z]{2}-\d+(?:\(\d+\))?")


def split_notes(text):
    """Return note bodies newest-first, ignoring the launch note's 'controls in scope' list."""
    parts = re.split(r"\n| \|\| ", str(text))
    bodies = []
    for p in parts:
        p = re.sub(r"^\d{4}-\d{2}-\d{2} - ", "", p.strip())
        p = re.sub(r"controls in scope:.*", "", p, flags=re.I)
        if p:
            bodies.append(p)
    return bodies


def categorize(row):
    notes = split_notes(row["Work Notes"])
    blob = " ".join(notes).lower()
    third_party = row["Application Type"] == "Third-Party"

    open_mandatory = [label for label, _, rx in MANDATORY if re.search(rx, blob)]
    if open_mandatory:
        cat = next(c for label, c, _ in MANDATORY if label == open_mandatory[0])
        return cat, "Mandatory Control", "; ".join(open_mandatory), "High", ""

    # newest note that matches a rule wins; fall back to the whole thread
    for scope in [n.lower() for n in notes] + [blob]:
        for cat, rx in OTHER:
            if re.search(rx, scope):
                if cat in VENDOR_ONLY and not third_party:
                    return ("Needs Human Review", "Human Review", "", "Low",
                            "Owner is unsure but app is in-house, so vendor categories do not apply.")
                conf = "High" if scope != blob else "Medium"
                return cat, "Other Reason", "", conf, ""

    return ("Needs Human Review", "Human Review", "", "Low",
            f"Notes do not clearly support a category (latest: \"{notes[0][:80] if notes else ''}\").")


def reason(row, cat, mand):
    days = row["Days Overdue"]
    ctrls = row["Controls Cited"]
    first = ctrls.split("; ")[0]
    vendor = row["Vendor"] if isinstance(row["Vendor"], str) and row["Vendor"] else "the vendor"
    r = {
        "Mandatory Control: MFA": f"MFA is not enforced for this app ({first}). Survey cannot close until the owner commits to a remediation date.",
        "Mandatory Control: Encryption": f"Data is not confirmed encrypted at rest or in transit ({first}). Owner needs to provide a remediation plan.",
        "Mandatory Control: SailPoint": "App is not onboarded to SailPoint, so access is provisioned and reviewed manually (AC-2). Waiting on an IAM onboarding date.",
        "Mandatory Control: V1/V0 Vulnerability": "Critical V1/V0 scan findings are still open past SLA (RA-5, SI-2). Survey is on hold until patched or an exception is filed.",
        "Key Management": "Encryption key storage or rotation evidence is missing (SC-12). Owner is confirming the process with infrastructure.",
        "Survey Complete - Pending Closure": "Owner reports the survey complete. It is waiting on ISRM review and closure in the tool.",
        "Ownership Change": "App owner changed or left the firm and the survey has not been reassigned.",
        "Vendor Evidence Pending": f"Waiting on third-party evidence (SOC 2, pen test or questionnaire) from {vendor}.",
        "Incorrect Answers - Returned for Rework": "Survey was returned to the owner because answers contradict the data classification, CMDB or control requirements.",
        "Vendor Unsure / Needs Clarification": f"{vendor} needs clarification before it can answer the survey questions.",
        "Decommission in Progress": "App is being retired. Survey is on hold pending decommission evidence.",
        "Risk Exception Pending": "Owner filed a risk exception that is awaiting ISO/CISO approval.",
        "No Response / Feedback": f"Owner started the survey but has not responded to follow-ups; {days} days overdue.",
        "No Activity": f"Survey has not been started; 0% complete and {days} days overdue.",
        "Needs Human Review": "Work notes are unclear or conflicting. Flagged for analyst review rather than forced into a category.",
    }[cat]
    if mand and "; " in mand:
        r += f" Other mandatory gaps also open: {mand.split('; ', 1)[1]}."
    return r


def main():
    df = pd.read_csv(ROOT / "data" / "raw_export.csv", keep_default_na=False)
    out = df.apply(lambda r: pd.Series(categorize(r), index=[
        "Overdue Category", "Category Group", "Mandatory Controls Open", "Confidence", "Human Review Note"]), axis=1)
    df = pd.concat([df, out], axis=1)
    df["Overdue Reason"] = [reason(r, r["Overdue Category"], r["Mandatory Controls Open"]) for _, r in df.iterrows()]

    (ROOT / "output").mkdir(exist_ok=True)
    df.to_csv(ROOT / "output" / "categorized_surveys.csv", index=False)

    truth = pd.read_csv(ROOT / "data" / "ground_truth_labels.csv")
    m = df.merge(truth, on="Survey ID")
    agree = (m["Overdue Category"] == m["Generated Category"]).mean()
    print(df["Overdue Category"].value_counts().to_string())
    print(f"\nAgreement with generated labels: {agree:.1%} ({len(m)} surveys)")
    miss = m[m["Overdue Category"] != m["Generated Category"]]
    if len(miss):
        print(miss.groupby(["Generated Category", "Overdue Category"]).size().to_string())


if __name__ == "__main__":
    main()
