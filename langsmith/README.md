# LangSmith traces

`trace_tagging.py` sends 10 loss events to the same model with the same prompt as the n8n workflow (`prompts/tagging_prompt.txt`), with LangSmith tracing on. Every call becomes a trace showing the input, prompt, output, tokens, cost and time.

## Setup (10 minutes)
1. Create a free account at https://smith.langchain.com (the Developer plan is free up to 5,000 traces per month).
2. **Settings → API Keys → Create API Key**, then copy it.
3. In the repo root: `cp .env.example .env`, then add `OPENAI_API_KEY` and `LANGSMITH_API_KEY`.
   - If your LangSmith account is in the **EU region** (the URL starts with `eu.`), also uncomment `LANGSMITH_ENDPOINT`.
4. `pip install -r requirements.txt`

## Run
```bash
python langsmith/trace_tagging.py --dry-run   # check the script works, no API calls
python langsmith/trace_tagging.py             # 10 traced events
```
The test dataset is `test_dataset.csv`: 10 events (3 from the green-washing case, 3 from the access cluster, 1 from the systemic case, 3 background) with the expected risk and process for each.

## Screenshots to save in `langsmith/screenshots/`
1. `01_runs_list.png`: the project **risk-event-tagger** with all 10 runs (status, latency, tokens).
2. `02_trace_detail.png`: one run opened, showing the system prompt, the incident text and the JSON answer.
3. `03_tokens_cost.png`: the token and cost details of one run.
4. Copy the printed summary (accuracy, tokens, cost) into `../cost_estimation/cost_analysis.md`.

## What this shows Chleo
Nothing is a black box: for every decision you can see exactly what the AI received, what it answered, why, how long it took and what it cost.

## Results of the traced run (30 Nov 2026)

| Measure | Result |
|---|---|
| Events traced | 10 (`test_dataset.csv`) |
| Risk correct / process correct | 7/10 / 7/10 |
| Tokens per event | 995 in, 47 out |
| Latency | 1.5 s per event on average |
| Cost | $0.0018 for the run, $0.00018 per event, about $0.02 for all 125 events |

The three misses are the same kind as in the n8n run: an intern's access to a salary sheet tagged as 4.4.5 instead of 6.2.4, a ledger API latency spike tagged as 6.1.1 instead of 6.1.2, and an AML alert closed without review tagged as 4.4.1 instead of 4.5.2. Every answer had confidence 0.9 or higher, which confirms the main finding: confidence alone does not trigger review.

Screenshots in `screenshots/`: runs list, one trace (input and output), tokens / latency / cost.
