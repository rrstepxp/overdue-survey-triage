"""Summarize categorized surveys into deck/stats.json for the PowerPoint build."""
import json
from collections import Counter
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "output" / "categorized_surveys.csv", keep_default_na=False)

def bucket(r):
    if r["Category Group"] == "Mandatory Control": return "Mandatory control gap"
    if r["Category Group"] == "Human Review": return "Human review"
    if r["Overdue Category"] == "No Activity": return "No activity"
    if r["Overdue Category"] == "No Response / Feedback": return "No response"
    return "Other reasons"
df["Bucket"] = df.apply(bucket, axis=1)
B = ["Mandatory control gap", "No activity", "No response", "Other reasons", "Human review"]

def by(level, top=None):
    t = pd.crosstab(df[level], df["Bucket"]).reindex(columns=B, fill_value=0)
    t = t.loc[t.sum(axis=1).sort_values(ascending=True).index]
    if top: t = t.tail(top)
    return {"labels": t.index.tolist(), "series": {b: t[b].tolist() for b in B}}

cats = df.groupby(["Category Group", "Overdue Category"]).size().reset_index(name="n")
mand = df[df["Category Group"] == "Mandatory Control"].groupby("Overdue Category").agg(n=("Survey ID", "size"), days=("Days Overdue", "mean"), tp=("Application Type", lambda s: (s == "Third-Party").sum()))
ctrl = Counter(c for s in df["Controls Cited"] for c in s.split("; ") if c).most_common(10)
stats = {
    "total": len(df),
    "buckets": df["Bucket"].value_counts().reindex(B).tolist(),
    "bucketNames": B,
    "categories": [{"group": g, "cat": c, "n": int(n)} for g, c, n in cats.sort_values("n").itertuples(index=False)],
    "mandatory": {k.replace("Mandatory Control: ", ""): {"n": int(v.n), "days": round(v.days), "tp": int(v.tp)} for k, v in mand.iterrows()},
    "evp": by("EVP"), "svp": by("SVP"),
    "type": {t: pd.Series(df[df["Application Type"] == t]["Bucket"]).value_counts().reindex(B, fill_value=0).tolist() for t in ["Third-Party", "In-House Developed"]},
    "typeTotals": df["Application Type"].value_counts().to_dict(),
    "controls": [{"id": c, "n": n} for c, n in ctrl],
    "avgDays": round(df["Days Overdue"].mean()),
    "over90": int((df["Days Overdue"] > 90).sum()),
}
(ROOT / "deck" / "stats.json").write_text(json.dumps(stats, indent=1))
print(json.dumps({k: stats[k] for k in ["total", "buckets", "mandatory", "type", "typeTotals", "controls", "avgDays", "over90"]}, indent=1))
