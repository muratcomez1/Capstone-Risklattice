# Operational Risk Intelligence: an AI layer for a payment services fintech

*Ironhack AI Consulting & Integration Bootcamp, final project (Round 1)*: Murat Çömez

> Operational risk tools (RCSA, loss data, KRIs) exist but are used in silos, and loss data is too messy to analyse. I built a low-cost, transparent AI layer that classifies incidents, joins the tools and turns them into early warnings, with every decision traced and approved by a person. In a 12-month backtest it raised 4 warnings that the current process missed, including the largest risk, which the RCSA rated Green.

## The case
- **Company:** payment services fintech, about 180 employees (synthetic case)
- **Audience:** Chleo, the CEO. She isn't a data analyst and doesn't trust AI because it feels like a black box.
- **Risk taxonomy:** three levels: Basel event type (1–7) → category (e.g. 7.1) → risk (e.g. 7.1.3), 39 risks in total ([`data/risk_taxonomy.csv`](data/risk_taxonomy.csv))
- **Problem:** 40% of loss events are never linked to a risk. Self-assessments aren't checked against evidence. Nobody joins KRIs with upcoming changes, so warning signs are noticed only after the loss.

Details: [`research/sector_research.md`](research/sector_research.md)

## What I built

| Deliverable | File(s) |
|---|---|
| Sector and problem research | [`research/sector_research.md`](research/sector_research.md) |
| Synthetic dataset (4 linked tables + taxonomy + answer key) | [`data/`](data/) and [`data/README.md`](data/README.md) |
| Opportunities and risks | [`research/opportunities_risks.md`](research/opportunities_risks.md) |
| Use cases and prioritisation | [`research/use_cases.md`](research/use_cases.md) |
| Dashboard (Tableau) | [`dashboard/dashboard.twbx`](dashboard/dashboard.twbx) (5 sheets + 1 dashboard); the same metrics as a web page in [`dashboard/dashboard.html`](dashboard/dashboard.html), screenshot [`dashboard/dashboard_screenshot.png`](dashboard/dashboard_screenshot.png) |
| Metrics and backtest behind the dashboard | [`dashboard/build_dashboard.py`](dashboard/build_dashboard.py) → [`dashboard/metrics/`](dashboard/metrics/) (also renders [`dashboard/dashboard.html`](dashboard/dashboard.html)) |
| Dashboard documentation | [`dashboard/dashboard_documentation.md`](dashboard/dashboard_documentation.md) |
| n8n workflow (AI tagger + human review routing) | [`n8n/workflow.json`](n8n/workflow.json) |
| Workflow documentation | [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md) |
| LangSmith test dataset and traces | [`langsmith/test_dataset.csv`](langsmith/test_dataset.csv), [`langsmith/screenshots/`](langsmith/screenshots/), script [`langsmith/trace_tagging.py`](langsmith/trace_tagging.py) |
| Accuracy evaluation | [`scripts/evaluate_ai_tags.py`](scripts/evaluate_ai_tags.py) → [`evaluation/ai_tag_evaluation.md`](evaluation/ai_tag_evaluation.md) |
| Cost analysis | [`cost_estimation/cost_analysis.md`](cost_estimation/cost_analysis.md) |
| Timeline estimate | [`cost_estimation/timeline_estimate.md`](cost_estimation/timeline_estimate.md) |

## Key results

**AI tagger (n8n, gpt-4o-mini, 125 events)**, full results in [`evaluation/ai_tag_evaluation.md`](evaluation/ai_tag_evaluation.md):
- Risk correctly identified: **90/125 (72%)**, against 60/125 (48%) for today's manual tags; process 92/125 (74%)
- Previously unclassified events correctly tagged: **42/50 (84%)**
- Right at the Level 2 category: **102/125 (82%)**; right at the Level 1 Basel event type: **112/125 (90%)**. Most Level 3 mistakes pick a neighbouring risk in the right family.
- Mis-tagged events corrected: **10/15 (67%)**
- Green-washing case: all **18/18** duplicate payouts tagged to 7.1.3
- Sent to human review: **0**. Every answer had confidence of 0.8 or higher, the 35 wrong ones included (average 0.88 vs 0.91 for right ones). **The model's own confidence is not a usable review trigger**; v1.1 adds rule-based routing (see the workflow documentation).
- Most common mistakes are borderline calls between neighbouring risks: vendor outage tagged as IT availability (7.3.1 → 6.1.1), phishing vs other external fraud (2.1.2 → 2.1.3)
- Cost of the full run: about $0.02

**Dashboard (synthetic data, Dec 2025 – Nov 2026):**
- Net operational loss €725K, which is 72% of a €1M loss appetite
- **7.1.3 Accounting, Reconciliation & Settlement Errors** looks like **8%** of losses with today's tags. Mapped correctly it is **23.2%**; with the AI tags it is **32.9%**, because the AI pulls in 4 events (€70K) that belong to vendor failure and execution errors. Either way it breaches the 20% concentration limit.
- Green RCSA ratings contradicted by losses or KRIs: **6 of 14** with correct mapping, **4 of 14** with the AI tags
- Backtest: **4 early warnings** vs **0** with today's process, with both correct and AI tags. The systemic warning came 24 days before the predicted impact in both runs. But AI mistakes shift two alerts: the 7.1.3 blind spot fires in January instead of July (triggered by 2 mis-tagged events), and the 6.1.2 blind spot fires in October instead of February (server outages tagged as API availability). **Lesson: the tagger is good enough to reveal the concentration, but an alert needs a human check before it goes to the risk committee.**

## How this differs from my Project 3
Project 3 checked whether **one** RCSA assessment was right, using data that was already classified. This project makes the data trustworthy first (classifying free-text losses), then watches the **whole company** for concentrations, cross-department patterns and upcoming threats. The RCSA challenge idea is reused openly as one of three use cases. Full comparison: [`research/use_cases.md`](research/use_cases.md#how-this-differs-from-my-project-3)

## Repository structure
```
├── data/                 synthetic data, taxonomy, answer key (+ README)
├── research/             problem research, opportunities & risks, use cases
├── dashboard/            dashboard.twbx (Tableau), documentation, build scripts, metrics, tableau_data, charts, dashboard.html
├── n8n/                  workflow.json, workflow documentation
├── prompts/              tagging_prompt.txt (shared by n8n and the LangSmith script)
├── langsmith/            test dataset, tracing script, results, screenshots
├── scripts/              evaluate_ai_tags.py
├── evaluation/           accuracy report
├── cost_estimation/      cost analysis, timeline estimate
├── feedback/             round1_decision.md (after feedback)
├── generate_synthetic_data.py
├── requirements.txt
└── .env.example
```

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add your keys (only needed for the LangSmith script)

python generate_synthetic_data.py         # optional: rebuild data/ (fixed seed)
python dashboard/build_dashboard.py       # writes dashboard/dashboard.html
python dashboard/build_tableau.py         # packages the metrics into dashboard/dashboard.twbx
python scripts/evaluate_ai_tags.py        # accuracy of data/ai_tagged_events.csv (from n8n)
python langsmith/trace_tagging.py --n 10  # traced sample in LangSmith
```
n8n: import `n8n/workflow.json`, add an OpenAI credential, click **Execute workflow** and upload `data/loss_events.csv`. See [`n8n/workflow_documentation.md`](n8n/workflow_documentation.md).

## Responsible AI
- **Human in the loop:** answers with confidence below 0.7 go to a review queue; alerts are decision support, and people decide. In the full run no answer scored below 0.7, so confidence alone is not enough; v1.1 adds rule-based routing.
- **Explainable:** every AI answer has a reason; LangSmith traces show input, prompt, output, tokens and time.
- **Measured, not claimed:** accuracy is checked against an answer key.
- **Data:** all data is synthetic. Real incident text would need personal data removed before any AI call (see [`research/opportunities_risks.md`](research/opportunities_risks.md)).

## Data disclaimer
All company data in this repository is **synthetic** and generated with a fixed seed. No real company, person or event is represented. Industry figures come from the public sources cited in the research documents.

## AI assistance
This is my project: I chose the case and the problem from my operational risk work, defined the use cases and the three-level risk taxonomy, built and ran the n8n workflow, and made the design decisions. I used Claude (Anthropic) as a coding and drafting assistant: under my direction it wrote the Python scripts (synthetic data, metrics and backtest, Tableau builder, evaluation, LangSmith tracing) and helped draft the documents, which I reviewed.
