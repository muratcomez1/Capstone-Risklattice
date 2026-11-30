# Cost analysis

All amounts in EUR. USD prices are treated as roughly equal to EUR because the amounts are small. **Every assumption is marked**; change it and the result changes.

## 1. AI cost per run

| Item | Estimate | Measured (LangSmith) |
|---|---|---|
| Input tokens per event | ~890 (prompt with 39 risks ~850 + incident ~20 + overhead) | **995** (10-event test run, 30 Nov 2026) |
| Output tokens per event | ~60 | **47** |
| Price, gpt-4o-mini | $0.15 per 1M input, $0.60 per 1M output ([OpenAI pricing](https://developers.openai.com/api/docs/pricing)) | |
| **Cost per event** | **~$0.0002** | **$0.00018** |
| **Cost for all 125 events** | **~$0.02** | **$0.022** (projected) |
| Cost per year at 10x today's volume | ~$0.21 | ~$0.22 |
| Latency per event | | **1.5 s** average |

**The AI itself costs almost nothing.** The real costs are tooling, building and maintenance.

## 2. Tooling (per year)

| Tool | Plan | Cost |
|---|---|---|
| n8n Cloud | Starter: 2,500 workflow executions per month; €24/month billed monthly or €20/month billed annually ([n8n pricing](https://n8n.io/pricing)). One upload = one execution, so this is far more than needed | €288 |
| LangSmith | Developer: free, 1 seat, 5,000 traces per month ([LangSmith pricing](https://www.langchain.com/pricing-langsmith)). Plus ($39/seat/month) only if the team needs several seats | €0 (or ~€430 with one Plus seat) |
| OpenAI API | Usage as above | < €10 |
| **Total tooling** | | **~€300** |

## 3. Build cost (one-off)

| Item | Value |
|---|---|
| Consultant days, pilot + rollout (see `timeline_estimate.md`) | 40 days |
| Day rate (*assumption*) | €850 |
| **Build cost** | **€34,000** |
| Client time (op risk team, IT, compliance) | ~16 days, not charged here |

## 4. Running cost (per year)

| Item | Value |
|---|---|
| Tooling | €300 |
| Maintenance and re-evaluation after model changes: 4 days × €850 (*assumption*) | €3,400 |
| **Total running cost** | **~€3,700** |

## 5. Benefits (per year)

| Benefit | Calculation | Hours |
|---|---|---|
| Less manual RCSA work | 710 hours per cycle (*assumption*, see dashboard) × 25–40% saved (*assumption*) | 178–284 |
| No manual tagging | 125 events × 10 minutes (*assumption*) | ~21 |
| **Total hours freed** | | **199–305** |
| Value at €70 per hour, loaded staff cost (*assumption*) | | **€13,930 – €21,350** |

**Not counted in the base case: avoided losses.** In the backtest, €134K of net loss happened *after* the AI would have raised its first alerts (with correct tags; the real AI-tagged run shows €193K, but part of that comes from an alert triggered by mis-tagged events, so the lower figure is used). Nobody can promise these would all have been prevented, so they are shown as scenarios only.

## 6. Payback

| Scenario | Net benefit per year | Payback on €34,000 |
|---|---|---|
| Hours only, low | €10,232 | 3.3 years |
| Hours only, high | €17,652 | 1.9 years |
| + 10% of post-alert losses avoided (€13,400) | €23,650 – €31,070 | **1.1 – 1.4 years** |
| + 25% of post-alert losses avoided (€33,500) | €43,778 – €51,198 | 0.7 – 0.8 years |

*Net benefit = value of hours (+ avoided losses) − running cost of €3,700.*

## 7. What this means for Chleo
- The **AI cost is negligible** (cents per year). The investment is mainly **build time**, about €34K for pilot and rollout.
- On saved hours alone it pays back in **1.9–3.3 years**. If earlier warnings prevent **even 10%** of the losses that followed the alerts in the backtest, it pays back in **1.1–1.4 years**.
- A cheaper start is possible: running only use case 1 (the tagger) in production takes roughly a third of the build effort.
