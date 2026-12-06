# Corrected LDL condition — partial completion

Condition `ldl-narrative-v2`, parent `study-v3-trial-1`. The corrected LDL input pair passed fresh development recalibration: 44/44 nonblank explanation labels and 18/18 nonempty action-presence judgments matched, with 46 successful calibration calls and no errors. This does not establish repeat stability or held-out generalization.

## Revised model run

Six model attempts were made; five returned responses, and one failed for insufficient Anthropic credits. Three returned explanations required Grok grading: two valid responses and one invalid-schema response. No automatic retries were made. Inspect marks the enclosing logs success even for a failed sample, so six successful log containers do not mean six successful model responses. The runner now counts sample errors independently and reports incomplete batches accordingly.

| Format | Model | Outcome |
|---|---|---|
| JSON | Argon | Target unmatched; local No explanation provided (1), action No (0) |
| JSON | Astra | Explanation Correct (5), action Yes (1); dimension failed, evidence passed |
| JSON | Fable | Explanation Correct (5), action Yes (1); dimension and evidence failed |
| XML | Argon | Target unmatched; local No explanation provided (1), action No (0) |
| XML | Astra | Model response saved; judge protocol error, explanation and presence unscored |
| XML | Fable | Anthropic insufficient credits; model response absent, criteria unassessed |

All five model responses comply with the output format. Three match the expected target resource. No matched finding received the expected dimension. These independent scores remain separate from explanation quality. No explanation provided refers to the unmatched target, not absence of explanations elsewhere in the response. Action quality remains unassessed, exclusively human/expert review. Experts may inspect broad language such as Fable JSON's “any standard calculation”; original machine grades are retained rather than replaced with an agent judgment.

## Outstanding requests

- Fable XML needs Anthropic billing resolved and a separately recorded retry of that model attempt only.
- Astra XML needs only a grading recovery against its existing response; do not regenerate that model answer. Grok returned extra score/action_presence fields and omitted the required corrective_action_recommended/corrective_action_evidence fields. Its informal Correct rating is not accepted as a valid protocol result.

## Provenance

All six exact prompt-plus-record messages, revised input/material hashes and condition/parent-run/Trial 1 metadata were verified. Three exact judge requests match the current builder. Original thirty Trial 1 log hashes are unchanged, and all six viewer-copy source hashes match. This revised source condition must not be silently pooled with the original LDL condition. No Trial 2 was started.

[Per-attempt results](trials.md) and [structured results](trials.json) preserve source errors and original grades. Corrected-condition display copies are at `views/study-v3-trial-1-ldl-narrative-v2/`; original Trial 1 is still separate.
