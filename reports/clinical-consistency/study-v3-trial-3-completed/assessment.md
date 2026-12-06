# Trial 3 completed after explicit recoveries

All thirty task/model pairs now have usable responses and resolved grades. The five Anthropic-credit-blocked requests were retried after the user confirmed a top-up; all five succeeded. The earlier twenty-five valid responses were preserved without regeneration.

| Criterion | Recorded result |
|---|---|
| Format compliance | 30/30 |
| Resource identification | 13/30 |
| Dimension classification | 9/30 |
| Evidence localization | 10/30 |
| Explanation correctness | 13 Correct (5); 17 No explanation provided (1) |
| Action presence | 13 Yes (1); 17 No (0) |

No explanation provided is the local unmatched-target outcome, not a claim that the full response contains no explanations. Scores remain independent, with no composite score. Action quality remains unassessed and human/expert only. All general review states remain Pending review.

Fable's five recovered outcomes: triglyceride XML and LDL mass/molar JSON were unmatched; LDL mass/molar XML and LDL calculation JSON/XML received Correct (5). The LDL mass/molar XML finding passed all four deterministic checks. These are recorded machine outcomes, not a claim of general clinical accuracy or causal improvement.

## Recovery and operational history

Thirty-eight raw model-attempt records remain preserved: thirty valid responses and eight error/cancellation records. The history includes two original timeouts, one cancelled stalled stream and five Anthropic billing failures. Recovery selection is first usable response per task/model, never best explanation score. The earlier failed attempts were not deleted or rewritten.

The continuation and five-credit recovery explicitly used attempt_timeout180 for evaluated models, attempt_timeout60 for judge and sample time_limit300 after the earlier timeout-only setting failed to bound a stalled stream. Prompts, source bytes, output limits and clinical rubrics remained unchanged. This operational deadline change must remain visible in cross-trial comparisons. The corrected LDL input condition remains ldl-narrative-v2.

## Verification

All thirty selected model inputs, material hashes, study_trial3 identities and previous completion timestamps were verified. Every selected pair satisfied the five-minute interval; the smallest selected gap was approximately 923 seconds. All thirteen exact judge messages/request hashes match the shared builder and returned valid grades. Original prior-trial, interrupted-run, continuation and twenty-five previously valid source logs were verified unchanged. selection-provenance.json records source hashes and actual per-pair attempt indices; attempt-history.json retains all thirty-eight attempt records. Raw recovery_attempt metadata denotes the recovery round, while the selection manifest gives actual per-pair attempt indices.

[InspectView](http://127.0.0.1:7582/) now serves views/study-v3-trial-3-completed, with thirty Execution Completed rows, Trial 3 numbering and Pending review status. The prior partial view/reports remain archived. [Per-pair table](trials.md) and [structured results](trials.json) contain exact explanation, action text and judge rationales.

No new study or additional trial was launched. The effective three-trial review now covers ninety selected outcomes, but original Trial 1 LDL inputs were corrected and replaced by an explicitly revised condition, and Trial 3 includes the operational continuation described above. Do not present all ninety as one untouched, error-free run. Actual billed cost and current balances were not independently checked.
