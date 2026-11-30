# Opportunities and risks of using AI here

## Opportunities

| # | Opportunity | What AI adds | Evidence in this project |
|---|---|---|---|
| 1 | **Make loss data usable** | Reads free-text incident descriptions and maps each one to one risk taxonomy, with confidence and reasoning | 40% of losses are unclassified today; the n8n tagger classifies all 125 |
| 2 | **Reveal hidden concentration** | Once losses are tagged correctly, limits can be monitored, like a credit limit | 7.1.3 Accounting, Reconciliation & Settlement Errors goes from 8% to 23.2% of losses, breaching a 20% limit |
| 3 | **Challenge self-assessments with evidence** | Flags Green ratings that losses or KRIs contradict, with the evidence attached | 6 of 14 Green ratings contradicted (perfect-tagger case) |
| 4 | **Find systemic patterns in small incidents** | Groups near misses by meaning across departments | 25 access tickets across IT, HR and Finance form one access-management weakness |
| 5 | **Early warning before the loss** | Combines worsening KRIs with upcoming changes (IT tickets, vendor audits) | Alert 24 days before the predicted impact date in the backtest |
| 6 | **Less manual RCSA work** | Evidence is collected automatically instead of in meetings | Estimated 178–284 hours saved per cycle (see `cost_estimation/cost_analysis.md`) |

## Risks and how the design handles them

| # | Risk | What could go wrong | Mitigation in this project | Still to do |
|---|---|---|---|---|
| 1 | **Wrong classification** | An event is mapped to the wrong risk, and a concentration or alert is missed | Accuracy measured against an answer key (`scripts/evaluate_ai_tags.py`); confidence score on every answer | Re-run the evaluation on real, human-labelled data before go-live |
| 2 | **Invented IDs** | The model returns a risk ID that doesn't exist | Closed list of IDs in the prompt; JSON output format | Add an ID check in the Code node: unknown ID → review queue |
| 3 | **Over-reliance on the AI** (automation bias) | People accept AI tags without thinking | Low-confidence answers (< 0.7) go to a human review queue; alerts are decision support, and owners decide | Sample-check auto-accepted tags every month |
| 4 | **Personal data in incident text** (GDPR) | Descriptions may contain names, IBANs or customer details that are sent to an external AI provider | Synthetic data only in this project | Remove personal data before the AI call; data processing agreement and EU data residency with the provider |
| 5 | **Prompt injection** | Malicious text inside an incident description tries to steer the model | Fixed system prompt, JSON-only output, closed ID list | Validate every output field in the Code node |
| 6 | **The AI provider is itself a third-party risk** (DORA) | Outage, price change or model retirement at the provider | Model-agnostic prompt (works with other providers); small and cheap to switch | Add the provider to the register of information; define an exit plan |
| 7 | **Model changes** | A new model version behaves differently | The model is named explicitly in the workflow; the answer key acts as a fixed test set | Re-run the evaluation whenever the model changes |
| 8 | **Opaque decisions** ("black box") | The CEO and auditors can't see why the AI decided something | Reasoning stored for every event; LangSmith traces show input, prompt, output, tokens and time | Keep traces for the audit trail period |
| 9 | **Regulatory classification of the AI system** | The system might count as high-risk under the EU AI Act | It is internal decision support on process risks. Annex III lists uses such as creditworthiness assessment of natural persons ([EU AI Act Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3)); classifying operational incidents isn't on that list, so it is likely not high-risk | Confirm with compliance and document the assessment |

## Summary
The opportunity is large and the AI cost is tiny. The main risks are **wrong tags and blind trust**, and both are handled the same way: measure accuracy, show confidence and reasoning, and let a person review anything uncertain.
