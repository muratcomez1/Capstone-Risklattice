# Timeline estimate: prototype, pilot, rollout

## Overview

| Stage | What | When | Duration |
|---|---|---|---|
| **1. Prototype** | n8n tagger, dashboard and backtest on synthetic data (this repo, Round 1); MVP with human review (Round 2) | Nov – Dec 2026 | 4 weeks |
| **2. Pilot** | Build on the company's real data and run in parallel with the current process, everything reviewed by a person (phases 0–6 below) | Q1 2027 | 12 weeks |
| **3. Rollout** | All processes and departments; tagging starts automatically from the ticket tool; monthly alert review in the risk committee; quarterly re-evaluation of accuracy | Q2 2027 | 6 weeks, then business as usual |

**Go / no-go gates:**
- **Prototype → pilot:** the CEO accepts the business case, and data access is approved.
- **Pilot → rollout:** tagging accuracy on real data is at least 85% for auto-accepted events, and the risk team confirms the alerts are useful.

## Pilot phases (stage 2)

| Phase | What happens | Weeks | Consultant days | Client effort |
|---|---|---|---|---|
| 0. Discovery | Agree the risk taxonomy and process list with the risk team; confirm data sources and owners | 1 | 4 | Op risk team: 2 days |
| 1. Data connections | Connect the loss-event tool, KRI report, RCSA register and change tickets (exports or APIs) | 2 | 7 | IT: 3 days |
| 2. Tagger hardening | Personal-data removal before the AI call, ID validation, retries; label ~150 real events as a test set and calibrate the review threshold | 2 | 7 | Op risk team: 3 days (labelling) |
| 3. Alerts and routing | Blind-spot, cluster and early-warning rules; routing to process owners; weekly report for the CEO | 2 | 6 | Op risk team: 1 day |
| 4. Dashboard | Rebuild the dashboard on real data (Tableau or Power BI) | 1 | 3 | — |
| 5. Pilot | Parallel run for one month: AI tags and alerts next to the current process, everything reviewed by a person | 4 | 4 | Op risk team: 2 days |
| 6. Governance and handover | AI Act classification note, DORA register entry for the AI provider, runbook, training (runs alongside phases 4–5) | (parallel) | 3 | Compliance: 1 day |
| **Total pilot** | | **12 weeks** | **34 days** | **~12 days** |
| Rollout (stage 3) | Extend to all processes, connect the ticket tool trigger, train process owners, hand over to the risk team | 6 | 6 | Op risk team: 4 days |
| **Total pilot + rollout** | | **18 weeks** | **40 days** | **~16 days** |

```mermaid
gantt
    title Pilot and rollout (18 weeks)
    dateFormat  YYYY-MM-DD
    axisFormat  W%W
    section Build
    Discovery            :a0, 2027-01-04, 7d
    Data connections     :a1, after a0, 14d
    Tagger hardening     :a2, after a1, 14d
    Alerts and routing   :a3, after a2, 14d
    Dashboard            :a4, after a3, 7d
    section Run
    Pilot (parallel run) :a5, after a4, 28d
    Rollout              :a7, after a5, 42d
    section Governance
    AI Act, DORA, runbook :a6, after a3, 35d
```
*Example start date only.*

## Bootcamp timeline (this project)

| Round | Content | Status |
|---|---|---|
| Round 1 | Sector and problem research, synthetic data, dashboard, n8n proof of concept, LangSmith traces, cost and timeline | Submitted 30 Nov 2026 |
| Round 2 | MVP: upload incidents → AI tags with review → alerts → dashboard; EU AI Act and GDPR assessment | After Round 1 feedback |

## Assumptions and risks to the timeline
- Data can be exported from the source systems; if an API is needed, phase 1 can double.
- The risk team can label ~150 real events for the test set in phase 2.
- The biggest delay risk is **data access approval** (security and data protection review), so start it in week 1.
