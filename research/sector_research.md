# Sector research: sector, company size and problem

## 1. Sector and company

| | |
|---|---|
| **Sector** | Financial services: payment services fintech (EU payment institution) |
| **Company size** | Mid-size, about 180 employees |
| **Business** | Merchant acquiring, card processing, payouts and SEPA transfers for online merchants |
| **Decision maker** | Chleo, CEO. Not a data analyst and sceptical of AI, which she sees as a "black box" |
| **Risk taxonomy** | Three levels: Basel event type (1–7) → category (e.g. 7.1) → risk (e.g. 7.1.3); 39 risks. Level 1 follows the Basel event types, so results can be reported in the regulatory standard |
| **Data** | All company data in this project is synthetic (see `data/README.md`) |

**Why this size matters.** A firm of about 180 people is big enough to be fully regulated and to have a real loss history, but too small for an expensive enterprise GRC platform. Its risk team is a handful of people working in spreadsheets.

## 2. The regulatory pressure

- **DORA applies to payment institutions.** The Digital Operational Resilience Act lists payment institutions in its scope (Art. 2(1)), and it has applied since 17 January 2025 ([FMA Liechtenstein](https://www.fma-li.li/en/supervision-regulation/dora/target-group), [FMA Austria](https://www.fma.gv.at/en/cross-sectoral-topics/dora/general-questions-dora/)).
- **Incident reporting runs on hours, not weeks.** A major ICT incident must be notified within 4 hours of being classified as major and no later than 24 hours after discovery. An intermediate report follows within 72 hours and a final report within one month ([FMA Austria](https://www.fma.gv.at/en/?p=156101), [CMS](https://cms.law/en/ukr/legal-updates/cyber-space-global-insights-on-cyber-and-data-risks-for-insurers-october-2025-cyber-incident-response-and-compliance-with-dora)).
- **Supervisors act on weak risk management at fintechs.** In Germany, Solaris, Unzer and N26 have had to pay for BaFin-appointed external monitors ([Bloomberg via BNN](https://www.bnnbloomberg.ca/watchdog-marred-by-wirecard-now-leads-europe-s-fintech-crackdown-1.1996094)).

## 3. The loss environment

- External fraud stays high: ORX member banks reported **34,445** external fraud loss events in 2024, even as overall loss frequency fell ([ORX](https://orx.org/blog/gross-op-risk-losses-fall-despite-geopolitical-and-regulatory-uncertainty)).
- UK payment fraud losses reached **£1.28bn in 2025**, up 4% on the year before ([UK Finance via FinTech Futures](https://www.fintechfutures.com/financial-crime-fraud-prevention/uk-payment-fraud-losses-topped-1-28bn-in-2025-new-uk-finance-report-finds)).

## 4. The core problem: the tools exist, but they don't talk to each other

The Basel Committee's principles name the standard tools for identifying and assessing operational risk: RCSAs, key risk indicators, loss data, business process mapping and more ([BCBS 2021](https://www.bis.org/bcbs/publ/d515.pdf)). A Basel review found that several principles had not been adequately implemented ([BIS FSI summary](https://www.bis.org/publications/fsi-summary-principles-sound-management-operational-risk-psmor-executive-summary)).

In practice each tool lives in its own place:

| Tool | Where it lives | Weakness |
|---|---|---|
| RCSA | Spreadsheet, once a year | Opinion-based, slow, rarely challenged with evidence |
| Loss events | Ticket system / spreadsheet | Free text, inconsistent tags, many never linked to a risk |
| KRIs | Monthly report | Watched one metric at a time |
| Upcoming changes | IT tickets, vendor reports, regulatory updates | Never joined with the other three |

**The RCSA is expensive.** The most common time banks need to run one RCSA is **2–3 months** (40% of respondents, [RMA & PwC survey](https://rmahq.org/journal-articles/2024/december-january-2025/the-potential-of-rcsas-key-findings-from-rma-s-industry-survey/)). Senior op risk professionals name it the activity that uses the most first- and second-line time ([Deloitte UK](https://www.deloitte.com/uk/en/services/consulting/blogs/2025/risk-and-control-self-assessment-the-ten-steps-to-rsca-redemption.html)).

**From my own experience:** As an operational risk analyst at Solaris I owned the loss-event process. The RCSA there ran over several months and ten workshops; I led three and was invited to the other seven to challenge control ratings, because those departments had many loss events. The ratings were mostly opinion, and the loss data needed to challenge them was hard to connect: losses arrived as free text, some never reached the risk database at all, and one systemic control weakness in the card product only became visible when I grouped 80 small loss events across six event types by hand. This project automates that grouping and challenge work.

## 5. What the (synthetic) case data shows

| Finding | Value |
|---|---|
| Loss events never linked to a risk | **40%** (50 of 125) |
| Largest risk, once losses are mapped correctly | 7.1.3 Accounting, Reconciliation & Settlement Errors, **23.2%** of net loss (looks like 8% with today's tags) |
| Green RCSA ratings contradicted by losses or KRIs | **6 of 14** (with perfect tagging; see the dashboard for the AI-tagged result) |
| Early warnings in a 12-month backtest | **4** with joined data vs **0** with today's process |

## 6. Problem statement

> At the case company, operational risk data is fragmented and partly unusable: 40% of losses are never linked to a risk, self-assessments are not challenged with evidence, and nobody joins KRIs with upcoming changes. As a result, the largest risk is rated Green, and warning signs are only noticed after the loss.

## Sources
- BCBS, Revisions to the Principles for the Sound Management of Operational Risk (2021): https://www.bis.org/bcbs/publ/d515.pdf
- BIS FSI, PSMOR executive summary: https://www.bis.org/publications/fsi-summary-principles-sound-management-operational-risk-psmor-executive-summary
- RMA & PwC RCSA survey: https://rmahq.org/journal-articles/2024/december-january-2025/the-potential-of-rcsas-key-findings-from-rma-s-industry-survey/
- Deloitte UK, RCSA (2025): https://www.deloitte.com/uk/en/services/consulting/blogs/2025/risk-and-control-self-assessment-the-ten-steps-to-rsca-redemption.html
- ORX loss data: https://orx.org/blog/gross-op-risk-losses-fall-despite-geopolitical-and-regulatory-uncertainty
- UK Finance via FinTech Futures: https://www.fintechfutures.com/financial-crime-fraud-prevention/uk-payment-fraud-losses-topped-1-28bn-in-2025-new-uk-finance-report-finds
- DORA scope: https://www.fma-li.li/en/supervision-regulation/dora/target-group and https://www.fma.gv.at/en/cross-sectoral-topics/dora/general-questions-dora/
- DORA incident reporting: https://www.fma.gv.at/en/?p=156101
- BaFin monitors: https://www.bnnbloomberg.ca/watchdog-marred-by-wirecard-now-leads-europe-s-fintech-crackdown-1.1996094
