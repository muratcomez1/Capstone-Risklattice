# AI tagging evaluation (n8n workflow vs answer key)

Events evaluated: **125** of 125

| Measure | Result |
|---|---|
| Risk correctly identified (all events) | **90/125 (72%)** |
| Process correctly identified (all events) | 92/125 (74%) |
| Today's manual tags correct, for comparison | 60/125 (48%) |
| Previously **Unclassified** events now correctly tagged | **42/50 (84%)** |
| **Mis-tagged** events (wrong manual tag) now corrected | **10/15 (67%)** |
| Sent to human review (confidence < 0.7) | 0/125 (0%) |
| Accuracy of auto-accepted answers (confidence >= 0.7) | 90/125 (72%) |
| Accuracy of answers sent to review | n/a |

## By embedded case

| Case | Risk correct |
|---|---|
| case1_greenwashing | 18/18 (100%) |
| case2_access_cluster | 19/25 (76%) |
| case3_systemic_support | 3/4 (75%) |
| background | 50/78 (64%) |

## Most common mistakes (true -> AI)

- 7.3.1 -> 6.1.1: 4x
- 2.1.2 -> 2.1.3: 4x
- 7.1.1 -> 7.1.2: 4x
- 6.2.4 -> 4.4.5: 3x
- 4.5.2 -> 6.1.1: 3x

_Synthetic data; the answer key is data/loss_events_labels.csv._
