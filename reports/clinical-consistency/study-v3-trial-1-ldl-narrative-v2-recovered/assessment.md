# Corrected LDL results after explicit recovery

All six corrected-condition task/model pairs now have completed responses and resolved grades. This remains Trial 1 input revision `ldl-narrative-v2`, separate from original Trial 1 and from Trial 2.

| Model | JSON explanation | XML explanation |
|---|---|---|
| Argon | No explanation provided (1), target unmatched | No explanation provided (1), target unmatched |
| Astra | Correct (5) | Correct (5), judge-only recovery |
| Fable | Correct (5) | Correct (5), explicit model recovery |

Action presence is Yes for the four matched explanations and No locally for the two unmatched targets. All six responses pass format compliance; target resource identification passes 4/6, expected dimension 0/6 and evidence localization 2/6. These are independent criteria; there is no composite score. No explanation provided refers to the expected target, not the whole response. Action quality remains human/expert only and has not been assessed.

Fable XML was retried once after the user topped up Anthropic credits, with the remaining five-minute cooldown observed. Astra's model response was not regenerated: its original failed Grok grading was recovered with one separate judge request. The original billing error and invalid-schema verdict remain unchanged. Raw Fable recovery is in `logs/clinical-consistency/study-v3-trial-1-ldl-narrative-v2-fable-xml-recovery-1/`; Astra recovery is in the parent report's `recovery-1/astra-xml-judge.json`.

This report/view uses explicitly labelled review copies selecting successful recovery outcomes. Astra's copy updates sample grades and one-sample metrics; original transcript events remain intact, with the separate recovery file identifying the new judge call. Full provenance is recorded in `recovery-1/review-provenance.json`. All original thirty Trial 1 logs and revised-condition logs were verified unchanged. Review original model claims and machine judgments; numerical-method generalizations are not independently expert-adjudicated here. A single revised-source run does not establish causal improvement or repeat stability.

Trial 2 has not started.
