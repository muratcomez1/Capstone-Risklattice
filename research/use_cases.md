# AI use cases: operational risk intelligence

**Client:** payment services fintech, about 180 employees (synthetic case)
**Core pain point:** RCSA, loss events, KRIs and upcoming changes live in separate places; 40% of losses are never linked to a risk.

---

## Use case 1: AI loss-event tagger *(built as the Round 1 proof of concept)*

| | |
|---|---|
| **Problem** | Loss events are logged as free text with inconsistent tags. 40% are never linked to a risk, and some are linked to the wrong one. Nothing downstream (limits, RCSA challenge, alerts) works on that data. |
| **AI solution** | An LLM reads each description and returns a risk ID, process ID, confidence and one-sentence reasoning, using only the company's three-level taxonomy (39 risks, grouped by Basel event type). |
| **Human in the loop** | Answers with confidence below 0.7 go to a review queue. |
| **Users** | Op risk team (reviews the queue); the dashboard and Chleo use the results. |
| **Value** | Makes the loss data usable; reveals hidden concentration (7.1.3 Accounting, Reconciliation & Settlement Errors: 8% → 23.2% of losses). |
| **KPI** | Share of events correctly tagged (measured against the answer key), share sent to review |
| **Built with** | n8n (form upload → OpenAI → routing), LangSmith tracing |

## Use case 2: RCSA challenge on evidence

| | |
|---|---|
| **Problem** | Process owners rate their risks themselves, once a year. Ratings are rarely checked against what actually happened. |
| **AI solution** | Rules check every rating against tagged losses and KRIs. A contradicted Green rating goes back to the owner with the evidence attached. |
| **Human in the loop** | The owner and the second line decide the final rating. |
| **Value** | 6 of 14 Green ratings contradicted in the case data; less meeting time per RCSA cycle. |
| **KPI** | Contradicted ratings found; hours per RCSA cycle |
| **Depends on** | Use case 1 (needs correctly tagged losses) |

## Use case 3: early warning (recurring clusters and systemic alerts)

| | |
|---|---|
| **Problem** | Small incidents stay below every threshold; KRIs and upcoming changes are never looked at together. |
| **AI solution** | (a) Group small incidents by risk across departments; (b) combine KRIs that stay red with upcoming changes for the same process. |
| **Human in the loop** | Alerts go to the process owner; the risk team decides on action. |
| **Value** | In the 12-month backtest: 4 alerts with joined data vs 0 today; one 24 days before the predicted impact. |
| **KPI** | Alerts raised, lead time before impact, losses after the first alert |
| **Depends on** | Use case 1 |

---

## Prioritisation

| Use case | Business value | Feasibility | Data ready? | Priority |
|---|---|---|---|---|
| 1. Loss-event tagger | High: everything else depends on it | High: one LLM call per event | Yes | **1 (proof of concept)** |
| 2. RCSA challenge | High | High: rules on tagged data | After UC1 | 2 |
| 3. Early warning | Very high | Medium: needs KRI and change data feeds | Partly | 3 |

**Why use case 1 first:** it's the foundation. Use cases 2 and 3 only work on correctly tagged data. That's also why it is the Round 1 proof of concept, while the dashboard backtest shows what use cases 2 and 3 add on top.

---

## How this differs from my Project 3

**Project 3 (RCSA Evidence & Challenge Agent, LangGraph)** asked: *"Is this one RCSA assessment right?"* It took one process, proposed its risks and controls, and checked them against **already-classified** loss events and KRIs. The output was a report for that process.

**This project** asks: *"What is our data hiding across the whole company, and what is about to go wrong?"*

| | Project 3 | This project |
|---|---|---|
| Problem | Quality of one self-assessment | Fragmented, unusable risk data across the firm |
| Input | Structured data, assumed clean and mapped | Free-text incidents, 40% never mapped |
| Core AI task | Reasoning about one process's risks and controls | Classifying unstructured text into one taxonomy |
| Scope | One process at a time | All processes and departments |
| Finds | A wrong rating | Hidden concentration, cross-department clusters, KRI + change convergence |
| Time direction | Backward | Forward (early warning with lead time) |
| Output | A report | Tagged data, review queue, alerts, CEO dashboard |
| Proof | A demo | Accuracy against an answer key + 12-month backtest |
| Stack | LangGraph | n8n, LangSmith, dashboard |

**What I reuse, openly:** the idea of challenging a rating with evidence. Here it is one of three use cases, and it now runs on data this project cleans first. Project 3 could only challenge ratings where losses were already tagged. With 40% of losses unclassified, it would have missed the largest risk in this case.

**In one line:** Project 3 checked whether one answer was right. This project makes the data trustworthy first, then watches the whole company for what's coming.
