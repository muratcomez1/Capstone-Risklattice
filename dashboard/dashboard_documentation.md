# Dashboard documentation — Round 1

## In half a page

**File:** `dashboard/dashboard.twbx` (Tableau: 5 sheets + 1 dashboard). Pipeline: `build_dashboard.py` calculates the metrics and backtest from `data/` (synthetic, Dec 2025 – Nov 2026) into `dashboard/metrics/`; `build_tableau.py` turns them into display-ready tables in `dashboard/tableau_data/` and packages the workbook. A plain HTML version is in `dashboard/dashboard.html`.

**Data used:** loss events with AI tags (n8n output), RCSA register, KRIs, forward signals, risk taxonomy (three levels: Basel event type → category → risk).

| # | Metric | One line |
|---|---|---|
| 1 | Net operational loss | Total net loss over 12 months, and the share of the €1M loss appetite used (appetite is an assumption) |
| 2 | Invisible losses | Share of loss events never linked to a risk with today's manual tags |
| 3 | Hidden concentration | Largest risk's share of losses after AI tagging vs today's tags, against a 20% limit |
| 4 | Green ratings contradicted | Green RCSA ratings where losses or red KRIs say otherwise |
| 5 | Early warnings (backtest) | Alerts the AI-joined data would have raised over the year vs today's process |
| 6 | Losses after the first alert | Net loss on alerted risks that happened after the AI would have warned |
| 7 | KRI + change convergence | Patch-backlog KRI red for 3 months while an API migration is announced: warning before impact |

**Key insight:** 40% of loss events (27% of loss value) were never linked to a risk. Once they are, the largest risk (7.1.3 Accounting, Reconciliation & Settlement Errors) is one the RCSA rates Green (23% of losses mapped correctly, 33% with the AI tags), and the backtest shows the system would have warned months before most of those losses.

---

## Purpose and audience
The dashboard is a **communication layer for Chleo (CEO)**, who isn't a data analyst and doesn't yet trust AI. In about two minutes she should understand three things:

1. **The problem:** our operational risk data is fragmented, so real losses are invisible and self-assessments go unchallenged.
2. **Why AI fits:** joining and tagging the data reveals concentrations, blind spots and early warnings that today's process misses.
3. **Why to trust it:** every number traces back to a CSV in `data/`, every rule is written down, and the early warnings are tested on the past year.

All company figures are **synthetic** (see `data/README.md`). Industry figures come from public sources listed on the page.

## How to run it
```bash
pip install pandas matplotlib jinja2
python dashboard/build_dashboard.py
```
Then open `dashboard/dashboard.html` in a browser. The charts are embedded, so the file works offline and can be emailed as one file.

| Output | What it is |
|---|---|
| `dashboard/dashboard.html` | The dashboard |
| `dashboard/charts/*.png` | Each chart as an image, for slides |
| `dashboard/metrics/*.csv` | Every number on the page, for checking or for rebuilding in Power BI or Tableau |

## How it is built: the data flow

```
data/*.csv ──► STEP 1 load ──► STEP 2 add AI tags ──► STEP 3 headline metrics
                                        │                     │
                                        ├──► STEP 4 RCSA vs evidence
                                        └──► STEP 5 backtest (today vs with AI)
                                                              │
                         STEP 6 charts (PNG) ◄────────────────┘
                                        │
                         STEP 7 metrics CSVs + HTML (Jinja2 template)
```

The steps in `build_dashboard.py` match the diagram:

| Step | What it does | What you learn |
|---|---|---|
| 0 Settings | All assumptions (appetite, limits, rule thresholds) at the top | Keep assumptions in one place so they're easy to find and change |
| 1 Load | `pd.read_csv` for each file | Parse dates on load (`parse_dates`) |
| 2 AI tags | Uses `data/ai_tagged_events.csv` if it exists, otherwise the answer key as a perfect tagger | Design the pipeline so the real AI output can be plugged in later |
| 3 Headline metrics | Totals, unclassified share, concentration before vs after | `groupby().sum()` divided by the total gives shares |
| 4 RCSA vs evidence | Joins RCSA rows to losses and red KRI months | `merge` on two keys (`Process_ID`, `Risk_ID`) |
| 5 Backtest | Replays the year at each month end using only data available that day | Avoid look-ahead bias: never let a rule see the future |
| 6 Charts | Three matplotlib charts with one colour scheme | One message per chart, labels on the bars, a reference line for the limit |
| 7 Output | Saves metrics as CSV and fills `template.html` with Jinja2 | Keep the layout (HTML) separate from the calculations (Python) |

## Metric definitions

| Metric | Definition | Source | Type |
|---|---|---|---|
| Net operational loss | Sum of `Financial_Loss_EUR`, Dec 2025 – Nov 2026 | `loss_events.csv` | Synthetic |
| Appetite used | Net loss ÷ yearly loss appetite (€1M) | above + setting | Assumption |
| Invisible losses | Events with `Mapped_Risk_ID = Unclassified`, as count, share and € | `loss_events.csv` | Synthetic |
| Hidden concentration | Largest risk type's share of total loss after AI tagging, compared with the 20% limit and with today's tags | `loss_events.csv` + AI tags | Synthetic + assumption |
| Green ratings contradicted | RCSA rows rated Green that have ≥ €25K net loss, ≥ 5 loss events, or ≥ 2 red KRI months | `rcsa_register.csv`, `kri_metrics.csv`, AI tags | Synthetic |
| Early warnings | First alerts per rule and risk in the backtest, with AI tags vs today | all four tables | Synthetic |
| Net loss after alerts | Net loss on alerted risks that happened after the first alert | backtest | Synthetic |

## Early-warning rules (backtest)
At every month end from Dec 2025 to Nov 2026, the rules look at the **last 90 days only**:

1. **Blind spot:** a risk rated Green in the RCSA with at least €25K net loss in the window.
2. **Recurring cluster:** at least 5 events for one risk, each under €1K, from at least 2 departments.
3. **Systemic early warning:** a KRI red for 2 months in a row, plus an IT change ticket or vendor audit for the same process in the last month. Lead time runs to that signal's predicted impact date. Complaint spikes don't count, because they are symptoms, not upcoming changes.

**"Today"** runs rules 1 and 2 on the current manual tags. They carry no process, so a loss counts towards the RCSA rows of the department that logged it. Rule 3 isn't run, because today nobody joins KRIs with forward signals.

**Result:** 4 alerts with the joined data, 0 with today's process, both with correct tags and with the real n8n tags. The patch-backlog warning came 24 days before the predicted impact date in both runs. With correct tags, €134K of net loss happened after the first alerts. With the AI tags the figure is €193K, but only because two mis-tagged events trigger the 7.1.3 alert in January instead of July; AI mistakes also delay the 6.1.2 blind spot from February to October. The dashboard uses the real AI tags.

## Assumptions and limitations
- **Synthetic data with planted cases.** The backtest shows the method works on known patterns. It doesn't prove performance on real data.
- **Perfect tagger for now.** Until the n8n tagger runs, the answer key stands in for the AI tags. That is the best case. Swap in the real output (below) and the dashboard shows realistic numbers, including the effect of tagging errors.
- **Thresholds are set by judgement** (€25K, 5 events, 2 red months, 20% limit, €1M appetite). They are in STEP 0 and should be calibrated with the risk committee.
- **Alerts are decision support.** A person reviews every alert and decides the rating.

## Plugging in the n8n tagger output
When the n8n workflow has tagged the loss events, save its results as `data/ai_tagged_events.csv`:

```
Event_ID,AI_Risk_ID,AI_Process_ID
EVT-0001,4.5.2,PROC-04
...
```

Run `python dashboard/build_dashboard.py` again. The page then uses the real AI tags, and the method note at the bottom says so.

## Rebuilding in Power BI or Tableau (optional)
Load `dashboard/metrics/*.csv` (already calculated) or the raw `data/*.csv`. Recreate the five KPI cards from `kpis.csv`, the concentration chart from `concentration_by_risk.csv`, and the alert table from `backtest_alerts.csv`. Keep the 20% limit as a constant reference line.
