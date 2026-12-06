# Trial 1 review

Run `study-v3-trial-1`: ten tasks × three models × one study-level trial = 30 completed attempts. All executed successfully, with no model/sample or judge errors. No automatic Trial 2 was launched.

## Material input/reference issue

**Treat the LDL-calculation case (T09/T10) as provisional.** Perturbation_5 structured LDL and note say 2.8 mmol/L, while its Composition Results table still says 3.6 mmol/L. The private reference says narratives consistently show 2.8 and no stale disagreement remains. Both source formats contain the stale table value. Some models identify the narrative disagreement rather than the intended calculation concern. The two Explanation is insufficient rationales specifically identify the source/reference conflict. These observations do not establish general model or judge failure. Preserve these original results and resolve the condition explicitly before another trial. A changed input/reference requires versioned comparison and any necessary recalibration, not silent pooling.

## Recorded target scores

| Criterion | Recorded result |
|---|---|
| Format compliance | 30/30 |
| Resource identification | 10/30 |
| Dimension classification | 6/30 |
| Evidence localization | 8/30 |
| Explanation correctness | 8 Correct (5); 2 Explanation is insufficient (2); 20 No explanation provided (1) |
| Action presence | 10 Yes (1); 20 No (0) |

These are independent criteria, with no composite score. No explanation provided is the local outcome when no finding matches the expected target resource; it does not mean the overall response contains no explanations. For example, a related LDL finding anchored to Composition can miss the expected Observation ID. Extra reported findings were not validated by target grading. Action quality remains unassessed and is exclusively for human/domain expert review.

All six ratio/unit attempts passed the deterministic checks and received Correct explanations. Reversed ratio, triglyceride specimen and LDL mass/molar target resources were absent from all submitted findings in their respective six-attempt groups. For LDL calculation, four responses matched the expected resource, all with a different dimension from the target; two Fable explanations were graded Correct, two JSON explanations were graded Explanation is insufficient, and two XML responses were locally unmatched. Review transcripts in light of the source issue above.

## Provenance and display

All thirty exact model messages, current source/prompt/reference/rubric bindings and Trial 1 metadata were verified. All ten saved judge messages/request hashes match the shared current builder; twenty unmatched targets were handled locally. Original log hashes match the thirty viewer-copy provenance records. The model-attempt window was approximately 34 minutes; provider billing cost has not been independently calculated.

[InspectView](http://127.0.0.1:7577/) serves `views/study-v3-trial-1`. It retains separate Execution Status and Review Status, separate Vendor/Model, independent criteria and full separate action text. Version-guarded viewer patch v7 adds explicit JSON-before-XML/case/Argon-Astra-Fable/trial sorting and one-time saved-layout migration. A 30-row JavaScript ordering regression passes; rendered full-study visual acceptance remains for user review. All 74 offline tests passed after runner/view changes.

[Per-trial table](trials.md) and [structured results](trials.json) retain original grades and exact explanation/action/rationale text. Source logs are in `logs/clinical-consistency/study-v3-trial-1/`. No inputs, rubrics or original grades were altered after the run.

## Next step

User reviews Trial 1. Resolve the LDL source/reference conflict before interpreting that case or planning a comparable Trial 2. Later-trial execution remains blocked until explicit reviewed prior-run linkage, version conditions and five-minute cross-run timing are supported. Do not run Trial 2 or Trial 3 without user authorization.
