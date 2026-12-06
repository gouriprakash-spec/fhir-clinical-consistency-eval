# Trial 2 review

Thirty task/model attempts completed, with no model/sample or judge errors and no retries. Trial 3 has not started. This batch used the current calibrated inputs and prompt v3, including corrected LDL condition `ldl-narrative-v2`, linked to the effective consolidated Trial 1 review.

## Recorded results

| Criterion | Result |
|---|---|
| Format compliance | 30/30 |
| Resource identification | 12/30 |
| Dimension classification | 9/30 |
| Evidence localization | 9/30 |
| Explanation correctness | 12 Correct (5); 18 No explanation provided (1) |
| Action presence | 12 Yes (1); 18 No (0) |

The eighteen No explanation provided outcomes are local unmatched-target results, not assertions that the full responses contained no explanations. Twelve target explanations received one Grok call each; all twelve calls returned valid judgments. Scores remain independent, with no composite score. Additional reported findings were not validated by target grading. Corrective-action quality is still unassessed and exclusively for human/domain expert review.

## Case coverage

- Ratio/unit: all six target explanations Correct.
- Reversed ratio and triglyceride specimen: all six responses per case unmatched to the expected target.
- LDL mass/molar: Astra identified the target in both formats, with Correct explanations and all four deterministic checks passing; Fable and Argon did not match the target in either format.
- Corrected LDL calculation: Fable and Astra matched the resource and received Correct explanation ratings in both formats; Argon was unmatched in both. Dimension/evidence scores remain separate and do not automatically follow explanation ratings.

Astra's LDL mass/molar detections differ from its effective Trial 1 misses. Other criterion changes are recorded in `comparison_with_effective_trial_1.json`. This is a descriptive paired comparison across two trials; it does not establish generalization, significance or causal improvement. Machine verdicts are preserved for user review. For example, the Astra JSON mass/molar rationale acknowledges its calculated-method wording as an imprecision; the code's reviewed meaning remains method-unspecified.

## Provenance and timing

All thirty exact prompt-plus-record inputs, source/prompt/reference/rubric bindings and study-trial identities were verified. All thirty prior outcomes match current per-task conditions; their previous completion times are bound to the new samples. Every actual gap exceeded 300 seconds (smallest observed approximately 2,715 seconds). Review time counted toward the interval, with no unconditional extra wait. Twelve exact saved judge requests match the shared request builder. All prior raw log hashes and all thirty viewer source hashes remain unchanged.

Trial 2 is recorded as study_trial=2 in raw metadata, reports and InspectView. Each separate Inspect invocation has internal epoch 1; use study_trial rather than the SDK epoch or legacy trial metadata for cross-batch comparisons. The model-attempt window was about 34 minutes; final grading may extend beyond the last model response. All 84 offline tests passed before launch.

User-reported starting credits were Claude $22.79, OpenAI $25.00, Google $21.98 and Grok $36.75. Provider balances were not independently checked, and actual billed cost has not been calculated. Preserve these as the before-Trial-2 baseline rather than inferring cost from token totals or unrelated account activity.

## Review

[InspectView](http://127.0.0.1:7581/) displays thirty rows, with JSON before XML, Argon/Astra/Fable ordering, separate Vendor/Model, Execution Completed versus Pending review, independent criteria and separate corrective-action text. Rendered acceptance remains for user review.

[Per-trial results](trials.md) and [structured results](trials.json) preserve exact explanation/action/rationale text and requested/returned model IDs. Original logs are in `logs/clinical-consistency/study-v3-trial-2/`; view copies are in `views/study-v3-trial-2/`.

Stop for user review. Trial 3 requires a new explicit authorization and `--previous-view views/study-v3-trial-2` linkage; nothing launches automatically.
