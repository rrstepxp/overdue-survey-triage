# Overdue Security Survey Triage with an LLM Prompt

**Sorting 500 overdue information security risk surveys by root cause, so the right leader gets the right escalation.**

This is a portfolio recreation of a project I built as an AI Cybersecurity Senior Associate in Information Security Risk Management at a global bank. **All data is synthetic.** "Harborline Financial Group," its people, applications and vendors are fictional, and no real company data was used.

## At a glance

![500 overdue surveys: 165 blocked on a mandatory control, 150 with inactive owners, 22 sent to human review](docs/images/headline.png)

![Overdue surveys by root cause](docs/images/categories.png)

![How it works: export, prompt, map to NIST, human review, report](docs/images/method.png)

![Impact: from weeks of reading to about an hour](docs/images/impact.png)

## The problem

Every application, whether built in-house or bought from a third-party vendor, owes an annual Security Risk Assessment (SRA) survey mapped to NIST SP 800-53. Hundreds of them went overdue, each for its own reason, and the reason lived in messy free-text work notes. Building the overdue report meant reading every thread by hand, which took weeks, so escalations went out broad and slow.

## What I built

| Deliverable | File |
|---|---|
| Categorization prompt (Claude / Copilot) | [`prompts/overdue_categorization_prompt.md`](prompts/overdue_categorization_prompt.md) |
| Raw overdue export, 500 surveys with work notes | [`data/raw_export.csv`](data/raw_export.csv) |
| Overdue report workbook (opens in Google Sheets or Excel) | [`output/Overdue_SRA_Survey_Report.xlsx`](output/Overdue_SRA_Survey_Report.xlsx) |
| Leadership readout deck | [`output/Overdue_SRA_Survey_Readout.pptx`](output/Overdue_SRA_Survey_Readout.pptx) |

The prompt reads each survey's work notes, maps them to NIST SP 800-53 Rev. 5 and the SRA framework, and assigns one overdue category:

- **Mandatory control gaps (checked first):** MFA (IA-2), encryption (SC-28, SC-8), SailPoint identity governance (AC-2), open V1/V0 vulnerabilities (RA-5, SI-2)
- **Other reasons:** no activity, no response, survey complete pending closure, key management, vendor evidence pending, incorrect answers returned for rework, ownership change, decommission, risk exception, vendor needs clarification
- **Needs Human Review:** the prompt never forces a category. A wrong label sends an escalation to the wrong person, which is worse than no label.

### Workbook sheets

1. **Overdue Report** - every survey with its 1-2 sentence overdue reason and category
2. **Raw Export** - the GRC tool export the report was built from
3. **Third-Party** and 4. **In-House Developed** - the report split by app type
5. **Category Breakdown** - counts, percent, aging and app-type split (live formulas)
6. **Leadership View** - each category by EVP and SVP (live formulas)
7. **Controls Cited** - how often each NIST control appears, flagged when it is a mandatory control
8. **Human Review Queue** - surveys the prompt refused to guess on
9. **About** - method in five lines

## Results on the synthetic data

| | Surveys | Share |
|---|---|---|
| Blocked on a mandatory control | 165 | 33% |
| Inactive owners (no activity or no response) | 150 | 30% |
| Other specific blockers | 163 | 33% |
| Routed to human review | 22 | 4% |

Splitting **blocked** owners (who need a remediation date) from **inactive** owners (who need an escalation) is what made the escalation targeted. In the original project, the report went from weeks of reading to about an hour.

## How it works

```
raw_export.csv ──► categorization prompt ──► categorized surveys ──► workbook + deck
   (GRC tool)       (NIST 800-53 + SRA)      (+ human review queue)
```

In the original workflow I ran the prompt in Copilot or Claude against the export. So anyone can rerun this repo without an API key, `src/categorize.py` applies the same rules (mandatory controls first, newest note breaks ties, never force a category) as transparent keyword logic. Because the data generator knows the category each record was built from, the script also reports how well the categorizer agrees with that label: **98.4%**. The 8 misses are vendors who could not confirm encryption; the rules treat "can't confirm encryption" as an encryption gap, which is the conservative call.

## Run it

Needs Python 3.10+ and Node 18+. Tested from a fresh clone.

```bash
pip install -r requirements.txt
npm install
python src/generate_data.py      # 500 synthetic surveys -> data/
python src/categorize.py         # categorize + agreement check -> output/categorized_surveys.csv
python src/build_workbook.py     # -> build/Overdue_SRA_Survey_Report.xlsx
python src/deck_stats.py         # -> deck/stats.json
node deck/build_deck.js          # -> build/Overdue_SRA_Survey_Readout.pptx
```

The data is seeded, so every run produces the same 500 surveys and the same results. Rebuilt files go to `build/`, so the finished workbook and deck in `output/` are never overwritten.

## Skills shown

Prompt engineering for classification · NIST SP 800-53 Rev. 5 control mapping · GRC and third-party risk · Python (pandas, openpyxl) · data synthesis · executive reporting
