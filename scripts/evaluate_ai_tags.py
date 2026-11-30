"""
evaluate_ai_tags.py - How good is the n8n tagger? Compares its output with the answer key.

Input:  data/ai_tagged_events.csv  (downloaded from the n8n node "AI tags CSV")
        data/loss_events_labels.csv (answer key) and data/loss_events.csv (today's manual tags)
Output: printed summary + evaluation/ai_tag_evaluation.md (paste the numbers into the README)

Run from the repo root:
    python scripts/evaluate_ai_tags.py
"""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
REVIEW_THRESHOLD = 0.7  # same as the IF node in n8n


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pct(a, b):
    return f"{a}/{b} ({a / b:.0%})" if b else "n/a"


def main():
    ai_path = DATA / "ai_tagged_events.csv"
    if not ai_path.exists():
        raise SystemExit("data/ai_tagged_events.csv not found. Download it from the n8n node 'AI tags CSV'.")
    ai = {r["Event_ID"]: r for r in read_csv(ai_path)}
    labels = {r["Event_ID"]: r for r in read_csv(DATA / "loss_events_labels.csv")}
    manual = {r["Event_ID"]: r for r in read_csv(DATA / "loss_events.csv")}

    missing = sorted(set(labels) - set(ai))
    rows = []
    for eid, lab in labels.items():
        if eid not in ai:
            continue
        a = ai[eid]
        try:
            conf = float(a.get("Confidence") or 0)
        except ValueError:
            conf = 0.0
        rows.append({
            "id": eid, "scenario": lab["Scenario"], "true_risk": lab["True_Risk_ID"], "ai_risk": a.get("AI_Risk_ID", ""),
            "true_proc": lab["True_Process_ID"], "ai_proc": a.get("AI_Process_ID", ""), "conf": conf,
            "manual": manual[eid]["Mapped_Risk_ID"],
        })

    n = len(rows)
    risk_ok = [r for r in rows if r["ai_risk"] == r["true_risk"]]
    proc_ok = [r for r in rows if r["ai_proc"] == r["true_proc"]]
    uncl = [r for r in rows if r["manual"] == "Unclassified"]
    mis = [r for r in rows if r["manual"] not in ("Unclassified", r["true_risk"])]
    manual_ok = [r for r in rows if r["manual"] == r["true_risk"]]
    review = [r for r in rows if r["conf"] < REVIEW_THRESHOLD]
    auto = [r for r in rows if r["conf"] >= REVIEW_THRESHOLD]
    ok = lambda group: sum(1 for r in group if r["ai_risk"] == r["true_risk"])  # noqa: E731

    lines = [
        "# AI tagging evaluation (n8n workflow vs answer key)", "",
        f"Events evaluated: **{n}** of {len(labels)}" + (f" (missing in AI file: {', '.join(missing)})" if missing else ""), "",
        "| Measure | Result |", "|---|---|",
        f"| Risk correctly identified (all events) | **{pct(len(risk_ok), n)}** |",
        f"| Process correctly identified (all events) | {pct(len(proc_ok), n)} |",
        f"| Today's manual tags correct, for comparison | {pct(len(manual_ok), n)} |",
        f"| Previously **Unclassified** events now correctly tagged | **{pct(ok(uncl), len(uncl))}** |",
        f"| **Mis-tagged** events (wrong manual tag) now corrected | **{pct(ok(mis), len(mis))}** |",
        f"| Sent to human review (confidence < {REVIEW_THRESHOLD}) | {pct(len(review), n)} |",
        f"| Accuracy of auto-accepted answers (confidence >= {REVIEW_THRESHOLD}) | {pct(ok(auto), len(auto))} |",
        f"| Accuracy of answers sent to review | {pct(ok(review), len(review))} |",
        "", "## By embedded case", "", "| Case | Risk correct |", "|---|---|",
    ]
    for scen in ["case1_greenwashing", "case2_access_cluster", "case3_systemic_support", "background"]:
        group = [r for r in rows if r["scenario"] == scen]
        lines.append(f"| {scen} | {pct(ok(group), len(group))} |")

    errors = Counter((r["true_risk"], r["ai_risk"]) for r in rows if r["ai_risk"] != r["true_risk"])
    lines += ["", "## Most common mistakes (true -> AI)", ""]
    lines += [f"- {t} -> {a}: {c}x" for (t, a), c in errors.most_common(5)] or ["- none"]
    lines += ["", "_Synthetic data; the answer key is data/loss_events_labels.csv._"]

    out = ROOT / "evaluation" / "ai_tag_evaluation.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nSaved to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
