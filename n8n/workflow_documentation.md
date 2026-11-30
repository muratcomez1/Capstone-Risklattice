# n8n workflow: Risk Event Tagger

**Purpose:** classify free-text operational loss events into the company's risk taxonomy with an LLM, record the confidence and reasoning for every decision, and route uncertain cases to a human review queue.

**File:** `n8n/workflow.json` (export from n8n: open the workflow → **⋯** (top right) → **Download**)

## Flow

```mermaid
flowchart LR
    A[On form submission<br/>upload CSV] --> B[Extract from File<br/>CSV to 125 items]
    B --> C[Limit<br/>5 for tests, 200 for full run]
    C --> D[Message a model<br/>OpenAI gpt-4o-mini, JSON]
    D --> E[Code in JavaScript<br/>clean row per event]
    E --> F[AI tags CSV<br/>ai_tagged_events.csv]
    E --> G{If<br/>Confidence < 0.7}
    G -- true --> H[Review queue CSV<br/>review_queue.csv]
    G -- false --> I((auto-accepted))
```

![n8n workflow canvas](workflow_canvas.png)

## Nodes

| # | Node | Settings | Why |
|---|---|---|---|
| 1 | **On form submission** (n8n Form trigger) | Title "Loss Events Intake"; one File field `loss_events` (.csv) | A risk analyst uploads the export in a browser; no technical skills needed |
| 2 | **Extract from File** | Extract From CSV; input binary field `loss_events` | Turns the file into one item per event |
| 3 | **Limit** | Max items 5 while building, 200 for the full run | Cheap, fast tests |
| 4 | **Message a model** (OpenAI) | Model `gpt-4o-mini`; Message 1 = **System** (the tagging prompt), Message 2 = **User** (`Department` + `Raw_Incident_Description`); Output Format: **JSON Object** | The AI step. The prompt lists all 39 risks of the three-level taxonomy, grouped by Basel event type, so the model can't invent categories |
| 5 | **Code in JavaScript** | Reads `output[0].content[0].text`, adds `Event_ID`, outputs `AI_Risk_ID`, `AI_Process_ID`, `Confidence`, `Reasoning` | Turns the AI's answer into clean data |
| 6 | **AI tags CSV** (Convert to File) | Convert to CSV, file `ai_tagged_events.csv` | All results, used by the dashboard and the evaluation |
| 7 | **If** | `{{ $json.Confidence }}` is less than `0.7` | Human-in-the-loop routing |
| 8 | **Review queue CSV** (Convert to File) | Convert to CSV, file `review_queue.csv` | Uncertain cases for a person to check |

### Prompt
The system prompt is stored in `prompts/tagging_prompt.txt`. It is the same text used in n8n and in the LangSmith tracing script, so all three always test the same thing.

### Code node
```javascript
// One clean row per event: the Event_ID from the input + the AI's answer
const source = $('Extract from File').all();   // same order as the AI answers

return $input.all().map((item, i) => {
  let answer = item.json.output?.[0]?.content?.[0]?.text ?? {};
  if (typeof answer === 'string') {
    try { answer = JSON.parse(answer); } catch (e) { answer = {}; }
  }
  return {
    json: {
      Event_ID: source[i].json.Event_ID,
      AI_Risk_ID: answer.risk_id ?? 'UNKNOWN',
      AI_Process_ID: answer.process_id ?? 'UNKNOWN',
      Confidence: Number(answer.confidence ?? 0),
      Reasoning: answer.reasoning ?? '',
    },
  };
});
```

## How to run
1. Import `n8n/workflow.json` (n8n → **Create workflow** → **⋯** → **Import from file**).
2. Add your OpenAI credential to the **Message a model** node.
3. Click **Execute workflow**. The form opens in a new tab; upload `data/loss_events.csv` and submit.
4. When all nodes are green, open **AI tags CSV** → **Download** → save as `data/ai_tagged_events.csv`.
5. Measure accuracy: `python scripts/evaluate_ai_tags.py`
6. Update the dashboard with the real AI tags: `python dashboard/build_dashboard.py`

**Test URL vs production URL:** while building, the form uses the test URL. Once the workflow is activated, the production URL is the link a risk analyst would bookmark.

## Results (full run, 125 events)
Full results in `evaluation/ai_tag_evaluation.md`.

| Measure | Result |
|---|---|
| Risk correctly identified | **90/125 (72%)** (today's manual tags: 60/125, 48%) |
| Process correctly identified | 92/125 (74%) |
| Right Level 2 category / Level 1 Basel event type | 102/125 (82%) / 112/125 (90%) |
| Previously unclassified events correctly tagged | **42/50 (84%)** |
| Mis-tagged events corrected | **10/15 (67%)** |
| Green-washing case (duplicate payouts) | 18/18 (100%) |
| Access cluster case | 19/25 (76%) |
| Sent to human review (confidence < 0.7) | **0** |
| Run time | 3 min 43 s for 125 events (execution 17, 30 Nov 2026), about 1.8 s per event |

**What the results show**
- **Confidence did not separate right from wrong.** All 125 answers scored 0.8 or higher; wrong answers averaged 0.88, right ones 0.91. So the confidence threshold sent nothing to review. This is the main lesson of the run, and the reason for the v1.1 rules below.
- **Mistakes are borderline calls, not nonsense.** Most common: vendor outage tagged as IT availability (7.3.1 → 6.1.1, 4x), phishing as other external fraud (2.1.2 → 2.1.3, 4x), chargeback execution error as reporting error (7.1.1 → 7.1.2, 4x). A risk analyst would also hesitate on these.
- **No invalid IDs.** Every answer used a Level 3 ID from the taxonomy.
- **An earlier run on the wrong input file** (the pre-taxonomy version of `loss_events.csv`) gave 42%. Checking reasoning against descriptions caught it. Lesson for production: the workflow should check the input file's columns and ID format before calling the model.

## Limitations (honest list)
- **Pairing by order:** the Code node matches answers to events by position. That's safe here because the items run in order, but a production version should carry `Event_ID` through the OpenAI node.
- **No ID check yet:** an invented or misspelled ID would be accepted. Recommended fix below.
- **No retries:** if one OpenAI call fails, the run stops. In production, turn on **Retry on Fail** in the node settings.
- **Personal data:** incident text goes to an external AI provider. Fine for synthetic data; real data needs redaction first (see `research/opportunities_risks.md`).
- **Tracing:** setting up LangSmith tracing inside n8n needs extra configuration on a self-hosted instance, so for Round 1 tracing is done with `langsmith/trace_tagging.py`, which uses the identical prompt and model.

## Recommended v1.1 (5 minutes): reject unknown IDs
Replace the `return { json: { ... } }` part of the Code node with this, so any ID outside the taxonomy is sent to review:
```javascript
const validRisks = ['1.1.1','1.1.2','1.1.3','2.1.1','2.1.2','2.1.3','3.1.1','3.1.2','3.1.3','4.1.1','4.1.2','4.2.1','4.2.2','4.2.3','4.2.4','4.3.1','4.4.1','4.4.2','4.4.3','4.4.4','4.4.5','4.5.1','4.5.2','4.6.1','5.1.1','6.1.1','6.1.2','6.1.3','6.2.1','6.2.2','6.2.3','6.2.4','7.1.1','7.1.2','7.1.3','7.2.1','7.2.2','7.3.1','7.3.2'];
const validProcs = Array.from({length: 12}, (_, k) => `PROC-${String(k + 1).padStart(2, '0')}`);
const idsOk = validRisks.includes(answer.risk_id) && validProcs.includes(answer.process_id);
return {
  json: {
    Event_ID: source[i].json.Event_ID,
    AI_Risk_ID: answer.risk_id ?? 'UNKNOWN',
    AI_Process_ID: answer.process_id ?? 'UNKNOWN',
    Confidence: idsOk ? Number(answer.confidence ?? 0) : 0,   // invalid ID -> confidence 0 -> review queue
    Reasoning: idsOk ? (answer.reasoning ?? '') : 'Invalid or missing ID: ' + (answer.reasoning ?? ''),
  },
};
```

## Next steps (Round 2)
- **Alert routing:** send each alert to the process owner (email or Slack), looked up by `AI_Process_ID`.
- **Weekly report for Chleo:** new alerts, open reviews, loss appetite used.
- **Trigger from the source system:** a new loss event in the ticket tool starts the workflow automatically instead of a file upload.
