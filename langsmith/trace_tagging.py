"""
trace_tagging.py - LangSmith tracing for the loss-event tagger.

Sends a small sample of loss events to the same model with the SAME prompt as the
n8n workflow (prompts/tagging_prompt.txt), with LangSmith tracing switched on.
Every call becomes a trace in LangSmith: input, prompt, output, tokens, latency.
The script also checks each answer against the answer key and estimates the cost.

Setup (once):
    pip install -r requirements.txt
    cp .env.example .env        # then add OPENAI_API_KEY and LANGSMITH_API_KEY

Run from the repo root:
    python langsmith/trace_tagging.py            # the 10 events in langsmith/test_dataset.csv
    python langsmith/trace_tagging.py --n 5
    python langsmith/trace_tagging.py --dry-run  # no API calls, just tests the script

Output:
    langsmith/trace_results.csv   one row per traced event
    printed summary               accuracy, tokens, latency, cost
"""
import argparse
import csv
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROMPT = (ROOT / "prompts" / "tagging_prompt.txt").read_text(encoding="utf-8")

# gpt-4o-mini list price in USD per 1M tokens. Check https://developers.openai.com/api/docs/pricing
PRICE_INPUT_PER_M = 0.15
PRICE_OUTPUT_PER_M = 0.60


def load_env(path=ROOT / ".env"):
    """Tiny .env reader, so no extra package is needed. Existing variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pick_sample(n):
    """The fixed LangSmith test dataset (langsmith/test_dataset.csv): 3 events from the green-washing case,
    3 from the access cluster, 1 from the systemic case and 3 background events, with the expected answers.
    The expected answers are only used to score; they are never sent to the model."""
    rows = read_csv(ROOT / "langsmith" / "test_dataset.csv")[:n]
    return [({"Event_ID": r["Event_ID"], "Department": r["Department"], "Raw_Incident_Description": r["Incident"]},
             {"True_Risk_ID": r["Expected_Risk_ID"], "True_Process_ID": r["Expected_Process_ID"], "Scenario": r["Scenario"]})
            for r in rows]


def make_tagger(dry_run):
    """Return a function event -> (answer dict, prompt tokens, completion tokens)."""
    if dry_run:
        expected = {e["Event_ID"]: l for e, l in pick_sample(10_000)}

        def fake(event):
            l = expected[event["Event_ID"]]
            return {"risk_id": l["True_Risk_ID"], "process_id": l["True_Process_ID"], "confidence": 1.0,
                    "reasoning": "dry run: expected answer used, no API call"}, 0, 0
        return fake

    from langsmith import traceable          # imported here so --dry-run works without the packages
    from langsmith.wrappers import wrap_openai
    from openai import OpenAI

    client = wrap_openai(OpenAI())           # every OpenAI call is now traced in LangSmith
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    @traceable(name="tag_loss_event", run_type="chain", tags=["round1", "loss-event-tagger"])
    def tag(event):
        resp = client.chat.completions.create(
            model=model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": f"Department: {event['Department']}\nIncident: {event['Raw_Incident_Description']}"},
            ],
        )
        answer = json.loads(resp.choices[0].message.content)
        return answer, resp.usage.prompt_tokens, resp.usage.completion_tokens

    return tag


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=10, help="number of events to trace")
    parser.add_argument("--dry-run", action="store_true", help="no API calls; checks the script works")
    args = parser.parse_args()

    load_env()
    if not args.dry_run:
        missing = [k for k in ["OPENAI_API_KEY", "LANGSMITH_API_KEY"] if not os.environ.get(k)]
        if missing:
            raise SystemExit(f"Missing in .env: {', '.join(missing)}")
        os.environ.setdefault("LANGSMITH_TRACING", "true")
        os.environ.setdefault("LANGSMITH_PROJECT", "risk-event-tagger")

    tag = make_tagger(args.dry_run)
    rows = []
    for event, label in pick_sample(args.n):
        start = time.time()
        try:
            answer, tok_in, tok_out = tag(event) if args.dry_run else tag(
                event, langsmith_extra={"metadata": {"event_id": event["Event_ID"], "scenario": label["Scenario"]}})
        except Exception as exc:  # one failed call should not stop the run
            answer, tok_in, tok_out = {"risk_id": "ERROR", "process_id": "ERROR", "confidence": 0,
                                       "reasoning": f"{type(exc).__name__}: {exc}"}, 0, 0
        seconds = time.time() - start
        rows.append({
            "Event_ID": event["Event_ID"], "Scenario": label["Scenario"],
            "Description": event["Raw_Incident_Description"],
            "True_Risk_ID": label["True_Risk_ID"], "AI_Risk_ID": answer.get("risk_id", ""),
            "Risk_Correct": answer.get("risk_id") == label["True_Risk_ID"],
            "True_Process_ID": label["True_Process_ID"], "AI_Process_ID": answer.get("process_id", ""),
            "Process_Correct": answer.get("process_id") == label["True_Process_ID"],
            "Confidence": answer.get("confidence", ""), "Reasoning": answer.get("reasoning", ""),
            "Prompt_Tokens": tok_in, "Completion_Tokens": tok_out, "Seconds": round(seconds, 2),
        })
        mark = "OK " if rows[-1]["Risk_Correct"] else "MISS"
        print(f"{mark} {event['Event_ID']}  true {label['True_Risk_ID']}  ai {answer.get('risk_id')}  "
              f"conf {answer.get('confidence')}  {seconds:.1f}s")

    out = ROOT / "langsmith" / "trace_results.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    n = len(rows)
    tok_in = sum(r["Prompt_Tokens"] for r in rows)
    tok_out = sum(r["Completion_Tokens"] for r in rows)
    cost = tok_in / 1e6 * PRICE_INPUT_PER_M + tok_out / 1e6 * PRICE_OUTPUT_PER_M
    per_event = cost / n if n else 0
    print("\n--- Summary ---")
    print(f"Events traced:        {n}")
    print(f"Risk accuracy:        {sum(r['Risk_Correct'] for r in rows)}/{n}")
    print(f"Process accuracy:     {sum(r['Process_Correct'] for r in rows)}/{n}")
    print(f"Tokens in / out:      {tok_in} / {tok_out}  (avg {tok_in / n:.0f} / {tok_out / n:.0f} per event)")
    print(f"Avg latency:          {sum(r['Seconds'] for r in rows) / n:.2f} s")
    print(f"Cost of this run:     ${cost:.5f}  (${per_event:.6f} per event)")
    print(f"Projected, 125 events: ${per_event * 125:.4f}")
    print(f"Results saved to {out.relative_to(ROOT)}")
    if not args.dry_run:
        print(f"Traces: open https://smith.langchain.com -> project '{os.environ['LANGSMITH_PROJECT']}'")


if __name__ == "__main__":
    main()
