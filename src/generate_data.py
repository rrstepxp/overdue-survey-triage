"""
Generate a synthetic export of overdue SRA security risk surveys.

Everything here is FAKE. The company (Harborline Financial Group), people,
applications, vendors and work notes are invented to recreate the shape of a
real-world workflow without exposing any real data.

Output:
  data/raw_export.csv          -> what the GRC tool export looks like (no category)
  data/ground_truth_labels.csv -> the label each record was generated from
                                  (used only to evaluate the categorizer)
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
N_RECORDS = 500
AS_OF = date(2026, 12, 11)
ROOT = Path(__file__).resolve().parents[1]
rng = random.Random(SEED)

# --------------------------------------------------------------------------
# Fake org chart
# --------------------------------------------------------------------------
FIRST = ["Avery", "Jordan", "Priya", "Marcus", "Elena", "Tomas", "Keisha", "Daniel", "Mei", "Andre",
         "Sofia", "Rahul", "Grace", "Omar", "Hannah", "Victor", "Nadia", "Liam", "Tanya", "Kwame",
         "Rosa", "Ethan", "Leila", "Caleb", "Imani", "Felix", "Yuki", "Diego", "Brianna", "Samuel",
         "Aisha", "Noah", "Carmen", "Isaac", "Zara", "Henry", "Ines", "Malik", "Chloe", "Ravi"]
LAST = ["Okafor", "Brennan", "Castillo", "Nguyen", "Whitfield", "Sharma", "Kowalski", "Mendez",
        "Delacroix", "Ashford", "Mwangi", "Lindqvist", "Ferreira", "Patel", "Holloway", "Tanaka",
        "Abernathy", "Osei", "Romano", "Fitzgerald", "Bishop", "Haddad", "Larsen", "Quinteros",
        "Vance", "Achebe", "Morrow", "Szabo", "Iyer", "Calloway", "Duarte", "Ellison", "Grant",
        "Novak", "Pryce", "Sato", "Thornton", "Ulloa", "Winslow", "Yilmaz"]

def person(used):
    while True:
        n = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        if n not in used:
            used.add(n)
            return n

USED = set()
BUSINESS_UNITS = {
    "Custody & Fund Services": "CFS",
    "Global Markets": "GM",
    "Investment Management": "IM",
    "Enterprise Technology": "ET",
    "Finance & Treasury": "FT",
    "Human Resources & Corporate": "HRC",
    "Client Data & Analytics": "CDA",
}
# 4 EVPs, each owns 1-2 business units; 2 SVPs per BU; senior managers + managers below
EVPS = [person(USED) for _ in range(4)]
BU_EVP = dict(zip(BUSINESS_UNITS, [EVPS[0], EVPS[0], EVPS[1], EVPS[2], EVPS[1], EVPS[3], EVPS[2]]))
ORG = {}
for bu in BUSINESS_UNITS:
    svps = [person(USED) for _ in range(2)]
    tree = []
    for svp in svps:
        for _ in range(2):
            sm = person(USED)
            mgrs = [person(USED) for _ in range(rng.randint(2, 3))]
            tree.append((svp, sm, mgrs))
    ORG[bu] = tree
ISOS = {bu: person(USED) for bu in BUSINESS_UNITS}  # one Information Security Officer per BU
ANALYSTS = ["R.Daley", "J.Alvarez", "K.Brooks", "M.Chen"]  # ISRM analysts who write notes

VENDORS = ["Cloudreach Payroll Inc.", "Northwind Analytics", "Ledgerly Systems", "Altamira Data",
           "BrightPath HR Cloud", "Kestrel Trading Tech", "Quillstone Docs", "Vantor Risk Labs",
           "Orbital CRM Co.", "Pinecrest Messaging", "Sablewave Storage", "Tidemark FX",
           "Corvid Identity", "Helix Reporting", "Juniper Lane Software", "Meridian Ticketing"]
APP_WORDS_A = ["Trade", "Client", "Fund", "Ledger", "Risk", "Payroll", "Custody", "Pricing", "Recon",
               "Treasury", "Data", "Portal", "Margin", "Cash", "Compliance", "Benefits", "Talent",
               "Vendor", "Statement", "Collateral", "Settlement", "Market", "Tax", "Audit"]
APP_WORDS_B = ["Hub", "Engine", "Vault", "Console", "Tracker", "Gateway", "Insight", "Flow",
               "Manager", "Studio", "Bridge", "Lens", "Desk", "Sync", "Pulse", "Core"]

# --------------------------------------------------------------------------
# Controls (NIST SP 800-53 Rev. 5 IDs). Mandatory controls in this fictional
# SRA framework: MFA, encryption, SailPoint (identity governance), V1/V0 vulns.
# --------------------------------------------------------------------------
CTRL = {
    "MFA": ["IA-2(1)", "IA-2(2)", "AC-17"],
    "ENC": ["SC-28", "SC-8", "SC-13"],
    "SAIL": ["AC-2", "AC-2(1)", "AC-6", "IA-4"],
    "VULN": ["RA-5", "SI-2"],
    "KEY": ["SC-12", "SC-17"],
    "VENDOR": ["SR-6", "SA-9", "SA-4"],
    "GENERAL": ["CM-8", "AU-6", "CP-9", "IR-4", "CA-7", "PL-2"],
}

# Ground-truth category -> how many records to generate (sums to 478; +22 ambiguous)
PLAN = [
    ("No Activity", 90), ("No Response / Feedback", 60),
    ("Mandatory Control: MFA", 45), ("Mandatory Control: Encryption", 36),
    ("Mandatory Control: SailPoint", 38), ("Mandatory Control: V1/V0 Vulnerability", 38),
    ("Key Management", 28), ("Survey Complete - Pending Closure", 30),
    ("Ownership Change", 21), ("Vendor Evidence Pending", 25),
    ("Incorrect Answers - Returned for Rework", 22), ("Vendor Unsure / Needs Clarification", 18),
    ("Decommission in Progress", 15), ("Risk Exception Pending", 12),
    ("AMBIGUOUS", 22),
]
THIRD_PARTY_ONLY = {"Vendor Evidence Pending", "Vendor Unsure / Needs Clarification"}

# --------------------------------------------------------------------------
# Work-note templates. Deliberately messy: typos, abbreviations, lower case,
# half sentences, the way real tickets read.
# --------------------------------------------------------------------------
def d(days_ago):
    return (AS_OF - timedelta(days=days_ago)).strftime("%Y-%m-%d")

def who():
    return rng.choice(ANALYSTS)

def owner_initial(name):
    f, l = name.split()
    return f"{f[0]}.{l}"

def notes_for(cat, ctx):
    o = owner_initial(ctx["manager"])
    v = ctx["vendor"]
    c = ctx["controls"]
    cs = ", ".join(c)
    due_ago = ctx["days_overdue"]
    opened = due_ago + rng.randint(30, 45)
    n = [(opened, f"{who()}: SRA survey launched for annual review. assigned to {o}. Controls in scope: {cs}.")]
    if rng.random() < 0.7:
        n.append((due_ago + rng.randint(3, 10), f"{who()}: reminder sent to app owner, due in 1 wk"))

    late = rng.randint(2, max(3, min(due_ago - 1, 25))) if due_ago > 3 else 1

    if cat == "No Activity":
        n.append((due_ago - rng.randint(0, 2), rng.choice([
            f"{who()}: survey now overdue. 0% complete, no sections started",
            f"{who()}: overdue - survey has not been opened by owner",
            f"{who()}: pastdue. nothing started in tool, no updates",
        ])))
        if rng.random() < 0.5:
            n.append((late, f"{who()}: still 0% complete. escalation email to {owner_initial(ctx['senior_manager'])} (Sr Mgr)"))
    elif cat == "No Response / Feedback":
        n.append((due_ago + 1, f"{o}: started survey, will finish next wk"))
        n.append((late + 7, rng.choice([
            f"{who()}: followed up on open questions for {cs}, no reply from owner",
            f"{who()}: sent 2nd follow up, owner has not responded",
            f"{who()}: pinged on teams + email re: missing evidence. no response",
        ])))
        n.append((late, rng.choice([
            f"{who()}: 3rd follow up sent, no feedback recieved. cc'd SVP",
            f"{who()}: still no response after multiple follow ups",
            f"{who()}: no reply. escalating",
        ])))
    elif cat == "Mandatory Control: MFA":
        n.append((late + 5, rng.choice([
            f"{o}: app does not support MFA today, uses local user/pass. {c[0]}",
            f"{o}: MFA not enabled for admin accounts, working w/ eng on SSO integration. {c[0]}",
            f"{o}: q12 answered NO for multi-factor - remote access is password only ({c[0]})",
        ])))
        n.append((late, rng.choice([
            f"{who()}: mandatory control gap - MFA. survey cannot be closed until remediation plan / target date provided",
            f"{who()}: waiting on MFA remediation date from owner. {c[0]} remains open",
            f"{who()}: mfa gap confirmed, owner says SSO onboarding Q1",
        ])))
    elif cat == "Mandatory Control: Encryption":
        n.append((late + 5, rng.choice([
            f"{o}: data at rest is not encrypted on the reporting db. {c[0]}",
            f"{o}: file transfers to downstream use plain FTP, no TLS yet ({c[0]})",
            f"{o}: encryption at rest - not sure if storage is encrypted, checking w/ infra. {c[0]}",
        ])))
        n.append((late, rng.choice([
            f"{who()}: mandatory control - encryption not in place. need remediation plan",
            f"{who()}: encryption gap (at rest/in transit) open, owner to provide target date",
            f"{who()}: {c[0]} not met. unencrypted data confirmed, cannot attest",
        ])))
    elif cat == "Mandatory Control: SailPoint":
        n.append((late + 5, rng.choice([
            f"{o}: app is not onboarded to SailPoint yet, access reviews done manually in excel",
            f"{o}: sailpoint connector not built, user provisioning is manual ({c[0]})",
            f"{o}: we raised ticket for SailPoint onboarding, IAM team backlog ~6 wks",
        ])))
        n.append((late, rng.choice([
            f"{who()}: mandatory control - SailPoint onboarding outstanding. {c[0]}",
            f"{who()}: identity governance gap, app not in SailPoint. waiting on IAM date",
            f"{who()}: SailPoint integration pending, cannot close survey",
        ])))
    elif cat == "Mandatory Control: V1/V0 Vulnerability":
        sev = rng.choice(["V1", "V0", "V1", "V1"])
        n.append((late + 5, rng.choice([
            f"{who()}: scan shows open {sev} vuln on app server (RA-5). past SLA",
            f"{o}: {sev} findings from last scan still being patched, vendor patch not released",
            f"{o}: 2 open {sev}s on the web tier, patching window next month ({c[0]})",
        ])))
        n.append((late, rng.choice([
            f"{who()}: mandatory control - open {sev} vulnerability. survey on hold until remediated or exception filed",
            f"{who()}: {sev} still open per latest scan. {c[0]}",
            f"{who()}: critical vuln ({sev}) unresolved, escalated to ISO",
        ])))
    elif cat == "Key Management":
        n.append((late + 5, rng.choice([
            f"{o}: encryption keys are stored in app config file, not in HSM/KMS ({c[0]})",
            f"{o}: key rotation not done since 2023, need to confirm process. {c[0]}",
            f"{o}: certs + keys managed by vendor, no rotation evidence. SC-12",
        ])))
        n.append((late, rng.choice([
            f"{who()}: key management question open - need key rotation evidence",
            f"{who()}: waiting on crypto key mgmt evidence (SC-12) before closure",
            f"{who()}: key storage/rotation gap, owner checking with infra team",
        ])))
    elif cat == "Survey Complete - Pending Closure":
        n.append((late + 2, rng.choice([
            f"{o}: all sections done, submitted on my end",
            f"{o}: survey completed 100%, pls review",
            f"{o}: finished the survey last week, should be good",
        ])))
        n.append((late, rng.choice([
            f"{who()}: survey shows complete, pending ISRM review + closure in tool",
            f"{who()}: 100% complete, awaiting final sign off - workflow stuck in 'submitted'",
            f"{who()}: owner says complete. verified answers, need to close out",
        ])))
    elif cat == "Ownership Change":
        new = person(set(USED))
        n.append((late + 4, rng.choice([
            f"{who()}: {o} left the firm, need new app owner assigned",
            f"{who()}: app owner changed in reorg, survey still routed to old owner",
            f"{o}: i am no longer the owner of this app, moved teams. pls reassign",
        ])))
        n.append((late, rng.choice([
            f"{who()}: requested reassignment to {owner_initial(new)}, pending Sr Mgr confirm",
            f"{who()}: ownership transfer pending in CMDB, survey on hold",
            f"{who()}: waiting for business to name new owner",
        ])))
    elif cat == "Vendor Evidence Pending":
        n.append((late + 6, rng.choice([
            f"{o}: requested latest SOC 2 Type II from {v}, they said 2-3 wks",
            f"{o}: waiting on {v} to send pen test summary and bridge letter",
            f"{o}: vendor ({v}) has not sent the security questionnaire back yet",
        ])))
        n.append((late, rng.choice([
            f"{who()}: still waiting on third party evidence ({c[0]}). follow up w/ vendor mgmt",
            f"{who()}: SOC report outstanding from vendor, cannot complete supplier review",
            f"{who()}: 3rd party docs pending. {v} gave no ETA",
        ])))
    elif cat == "Incorrect Answers - Returned for Rework":
        n.append((late + 4, f"{o}: submitted"))
        n.append((late, rng.choice([
            f"{who()}: returned for rework - q7 says no PII but app stores SSNs. answers inconsistent",
            f"{who()}: sent back, owner answered N/A for {c[0]} but control applies",
            f"{who()}: answers wrong on data classification + access sections, returned to owner to fix",
            f"{who()}: reviewed, multiple answers contradict CMDB. reopened survey for corrections",
        ])))
    elif cat == "Vendor Unsure / Needs Clarification":
        n.append((late + 4, rng.choice([
            f"{o}: {v} not sure what is being asked on {c[0]}, can someone explain",
            f"{o}: vendor says they dont know if their hosting provider encrypts backups, asked them to confirm",
            f"{o}: {v} rep is unsure how to answer the access review questions",
        ])))
        n.append((late, rng.choice([
            f"{who()}: scheduled call w/ vendor to clarify questions",
            f"{who()}: sent guidance doc to vendor, waiting on clarification",
            f"{who()}: vendor needs clarification before they can answer, call set for next wk",
        ])))
    elif cat == "Decommission in Progress":
        n.append((late + 4, rng.choice([
            f"{o}: this app is being retired in Jan, do we still need to do survey?",
            f"{o}: app sunset planned Q1, users migrated to new platform",
            f"{o}: decom ticket open, app will be shut down end of quarter",
        ])))
        n.append((late, rng.choice([
            f"{who()}: decommission in progress, need decom evidence to cancel survey",
            f"{who()}: app retiring - waiting on decom date confirmation",
            f"{who()}: pending decommission. survey on hold",
        ])))
    elif cat == "Risk Exception Pending":
        n.append((late + 4, rng.choice([
            f"{o}: we cant meet {c[0]} this yr, filing risk acceptance",
            f"{o}: submitted exception request for {c[0]}, waiting on CISO approval",
        ])))
        n.append((late, rng.choice([
            f"{who()}: risk exception under review by ISO, survey pending outcome",
            f"{who()}: waiting on exception approval before closure",
        ])))
    elif cat == "AMBIGUOUS":
        n.append((late + 3, rng.choice([
            f"{o}: see email",
            f"{o}: discussed w/ team",
            f"{o}: ?? not sure this is ours",
            f"{who()}: spoke to owner, mixed update - some done some not",
            f"{o}: done mostly, couple things left w/ the other team",
            f"{who()}: owner on leave? auto reply received",
            f"{o}: fine",
            f"{who()}: n/a",
        ])))
        if rng.random() < 0.5:
            n.append((late, rng.choice([
                f"{who()}: following up",
                f"{who()}: tbd",
                f"{o}: will check",
                f"{who()}: see prior note",
            ])))

    # sort oldest -> newest, newest first in the export like most GRC tools
    n.sort(key=lambda x: -x[0])
    lines = [f"{d(a)} - {t}" for a, t in n]
    return " || ".join(reversed(lines)) if rng.random() < 0.15 else "\n".join(lines[::-1])


def controls_for(cat):
    key = {
        "Mandatory Control: MFA": "MFA", "Mandatory Control: Encryption": "ENC",
        "Mandatory Control: SailPoint": "SAIL", "Mandatory Control: V1/V0 Vulnerability": "VULN",
        "Key Management": "KEY", "Vendor Evidence Pending": "VENDOR",
        "Vendor Unsure / Needs Clarification": "VENDOR",
    }.get(cat)
    picks = []
    if key:
        picks += rng.sample(CTRL[key], k=min(len(CTRL[key]), rng.randint(1, 2)))
    pool = CTRL["GENERAL"] + CTRL["SAIL"] + CTRL["MFA"] + CTRL["ENC"] + CTRL["VULN"]
    while len(picks) < rng.randint(2, 4):
        c = rng.choice(pool)
        if c not in picks:
            picks.append(c)
    return picks


def main():
    cats = []
    for cat, k in PLAN:
        cats += [cat] * k
    rng.shuffle(cats)
    assert len(cats) == N_RECORDS

    rows, truth, codes = [], [], set()
    for i, cat in enumerate(cats):
        app_type = "Third-Party" if (cat in THIRD_PARTY_ONLY or rng.random() < 0.45) else "In-House Developed"
        bu = rng.choice(list(BUSINESS_UNITS))
        svp, sm, mgrs = rng.choice(ORG[bu])
        mgr = rng.choice(mgrs)
        while True:
            name = f"{rng.choice(APP_WORDS_A)} {rng.choice(APP_WORDS_B)}"
            code = (name.split()[0][:2] + name.split()[1][:1] + str(rng.randint(1, 9))).upper()
            if code not in codes:
                codes.add(code)
                break
        days_overdue = int(min(320, rng.expovariate(1 / 75) + 3))
        due = AS_OF - timedelta(days=days_overdue)
        vendor = rng.choice(VENDORS) if app_type == "Third-Party" else ""
        controls = controls_for(cat)
        ctx = dict(manager=mgr, senior_manager=sm, vendor=vendor or "the vendor",
                   controls=controls, days_overdue=days_overdue)
        ismrp = f"SRA-{26000 + i * 7 + rng.randint(0, 6)}"
        rows.append({
            "Survey ID": ismrp,
            "Application ID": f"APP-{10000 + rng.randint(0, 89999)}",
            "App Code": code,
            "Application Name": name,
            "Application Type": app_type,
            "Vendor": vendor,
            "Business Unit": bu,
            "ISO": ISOS[bu],
            "App Manager": mgr,
            "Senior Manager": sm,
            "SVP": svp,
            "EVP": BU_EVP[bu],
            "Survey Due Date": due.isoformat(),
            "Days Overdue": days_overdue,
            "Percent Complete": {"No Activity": 0, "Survey Complete - Pending Closure": 100}.get(cat, rng.choice([20, 40, 50, 60, 75, 80, 90])),
            "Controls Cited": "; ".join(controls),
            "Work Notes": notes_for(cat, ctx),
        })
        truth.append({"Survey ID": ismrp, "Generated Category": "Needs Human Review" if cat == "AMBIGUOUS" else cat})

    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    with open(out / "raw_export.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    with open(out / "ground_truth_labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(truth[0]))
        w.writeheader(); w.writerows(truth)
    print(f"wrote {len(rows)} records to {out}")


if __name__ == "__main__":
    main()
