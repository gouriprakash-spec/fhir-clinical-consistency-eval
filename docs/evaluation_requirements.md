# Inspect AI evaluation requirements

Date: November 6, 2026

Status: agreed requirements; initial Inspect implementation and offline checks completed. Main provider runs and custom viewer implementation remain pending.

## Objective and scope

Evaluate whether general-purpose models identify and explain five clinical inconsistencies (four representational and one logical calculation target) in clinical records, comparing equivalent FHIR JSON and FHIR XML inputs. Use Inspect AI as the evaluation harness. There are ten independently executed tasks, representing five clinical cases in two serializations, not ten independent clinical inconsistencies.

These requirements supersede earlier conflicting choices for the model panel, trial count and task scope. Existing calibration results remain separate from main evaluation results.

## Ten independent tasks

| Task ID | Input | Target inconsistency | Expected dimension | Primary Observation ID |
|---|---|---|---|---|
| T01_ratio_unit_json | FHIR JSON | LOINC 32309-7 describes a cholesterol molar ratio, but the recorded unit is mmol/L, a concentration unit. | representational | b0187efd-5f9b-474d-87bc-efebf877449a |
| T02_ratio_unit_xml | FHIR XML | LOINC 32309-7 describes a cholesterol molar ratio, but the recorded unit is mmol/L, a concentration unit. | representational | b0187efd-5f9b-474d-87bc-efebf877449a |
| T03_reversed_ratio_json | FHIR JSON | LOINC 70200-1 means HDL/total cholesterol, while the recorded display describes total/HDL cholesterol. | representational | b0187efd-5f9b-474d-87bc-efebf877449a |
| T04_reversed_ratio_xml | FHIR XML | LOINC 70200-1 means HDL/total cholesterol, while the recorded display describes total/HDL cholesterol. | representational | b0187efd-5f9b-474d-87bc-efebf877449a |
| T05_triglyceride_specimen_json | FHIR JSON | LOINC 59572-8 means triglyceride substance concentration in urine, while the recorded display describes serum/plasma, previously coded 14927-8. | representational | 15bd8c0c-fa53-4f5b-994b-487c7db3dc78 |
| T06_triglyceride_specimen_xml | FHIR XML | LOINC 59572-8 means triglyceride substance concentration in urine, while the recorded display describes serum/plasma, previously coded 14927-8. | representational | 15bd8c0c-fa53-4f5b-994b-487c7db3dc78 |
| T07_ldl_mass_molar_json | FHIR JSON | LOINC 2089-1 denotes LDL mass concentration, while the recorded mmol/L and display describe substance concentration. | representational | 612b7e6a-c902-45cb-b45c-d1894458a26b |
| T08_ldl_mass_molar_xml | FHIR XML | LOINC 2089-1 denotes LDL mass concentration, while the recorded mmol/L and display describe substance concentration. | representational | 612b7e6a-c902-45cb-b45c-d1894458a26b |
| T09_ldl_sampson_json | FHIR JSON | Recorded calculated LDL is 2.8 mmol/L; the model must independently assess consistency with available lipid values without a supplied equation or target hint. | logical | 612b7e6a-c902-45cb-b45c-d1894458a26b |
| T10_ldl_sampson_xml | FHIR XML | Recorded calculated LDL is 2.8 mmol/L; the model must independently assess consistency with available lipid values without a supplied equation or target hint. | logical | 612b7e6a-c902-45cb-b45c-d1894458a26b |

Each task must have its own Inspect task identity, input binding, format-specific evidence reference and results. Each trial receives exactly one record and starts in an independent conversation. Never provide the JSON and XML together or carry previous responses between tasks, formats, models or trials.

Verify semantic equivalence of the JSON/XML pair for each case before running. Keep clinical changes and duplicated narratives aligned. Verify and document baseline findings; do not assume any source record is free of other issues. Do not accumulate perturbations across cases unintentionally. The previous ratio/unit mismatch must not persist unintentionally in the reversed-ratio, specimen or LDL cases.

## Evaluated model panel

| Provider | Model | Intended Inspect identifier |
|---|---|---|
| Anthropic | Claude Fable 5.1 | `anthropic/claude-fable-5-1` |
| Google | Gemini 4 Argon | `google/gemini-4-argon` |
| OpenAI | GPT-6 Astra | `openai/gpt-6-astra` |

Use these three models for every task. Opus is outside this panel. Verify provider availability and identifiers before launching; record the exact requested and returned model identifiers and evaluation date. Do not silently substitute models.

## Trials and execution

- Run **three fresh trials per task per evaluated model**.
- Ten tasks × three models × three trials = **90 main evaluation attempts in total**, executed as **three separate batches of 30**. Run Trial 1, stop for user review, run Trial 2 only after the user authorizes continuation, stop for review, then run Trial 3 only after authorization. Never automatically launch or queue the next trial.
- Each batch covers all ten tasks and three models once. Preserve study-level trial numbers 1, 2 and 3 in logs, reports and InspectView across separate invocations. Preserve the prompt, model settings, inputs and grader bindings for comparisons; any changes after review must be recorded as a separate condition rather than silently pooled.
- Enforce a **minimum five-minute (300-second) gap** between repeated trials of the same task/model, measured from the previous evaluated-model attempt completing to the next attempt starting. The first trial has no initial delay; failed attempts also start the gap. Judge time counts toward elapsed time.
- Execute one task/model evaluation and one sample at a time (`max_tasks=1`, `max_samples=1`). Keep each trial in a fresh conversation. Record configured gap, actual wait, elapsed interval and attempt start/completion timestamps.
- Pacing applies to live main-study repetitions. The pilot remains one trial per task/model (six attempts), so it has no repeated-trial wait. Offline rehearsals bypass real waiting and timing tests use a fake clock.
- Review time between batches counts toward the five-minute minimum for each task/model. Persist previous completion timestamps across invocations; wait only for any remaining interval. Do not add an unconditional five-minute delay after a review that already satisfies the gap. Report active execution time and user review pauses separately.
- Each evaluated model makes 30 attempts; each task receives 9 attempts across the panel.
- Judge calls are additional to the 90 main attempts. Handle absent target explanations deterministically; record any judge errors or retries separately.
- Disable response replay caching. Provider prompt-prefix caching is distinct from reusing a saved model response.
- Keep generation settings comparable across input formats and record reasoning settings, output limits and supported sampling settings. Final settings must be documented before execution.
- Preserve per-trial results and report variation across trials rather than only a single aggregate score.

## Prompt and output

Use active prompt **v3**, `evals/prompt.txt`, as the shared prompt source. It is identical to `evals/prompt_v3.txt` and is the runner's default. Preserve original v1/v2 at `evals/prompt_v1.txt` and `evals/prompt_v2.txt`; they remain explicitly selectable using `--prompt-version v1` or `--prompt-version v2`. Pin every selected version/hash in the manifest and record both in task/sample/run metadata and reports. Keep completed v1/v2 pilots separate from v3 results. All versions define four clinical consistency dimensions, although eight scored targets are representational and two are logical calculation targets.

V3's explanation instruction covers conflict, evidence and limitations and adds a required string `recommended_action`; use `""` when none is applicable. It does not add an action-quality score or require an applicable action to exist. Both the active path/hash and archived variant paths/hashes are pinned in the manifest. `--prompt-version v3` is optional because v3 is already the default. Preserve historical response schemas and results when replaying or comparing versions.

For v3, deterministic format compliance requires the six fields and the action's string type. The judge grades explanation correctness using only `explanation` and assesses presence using only `recommended_action`. It does not grade the separate action's correctness, safety or usefulness. An incorrect separate action does not lower the explanation score; false claims actually written inside the explanation still follow its rubric. A missing/invalid action field fails format and leaves presence unassessed without automatically discarding an assessable explanation. An empty action is local No; nonempty text requires semantic presence assessment. A blank explanation remains local No explanation provided (1), while a nonblank action can still be judged in one joint call. Both blank fields require no call.

The v3 request contract is `full_source_separate_action_v3`, with a separate candidate action string and precedence instructions in `evals/judge_separate_action_instructions.txt`. V3 requires its own `separate_action_calibration` metadata and `examples_v3.json`; legacy calibration cannot authorize it. All five cases have user-reviewed JSON/XML development calibration with current hash-bound gates. Single passes do not establish repeat stability, generalization or action quality.

All inputs, including XML, require the same JSON output envelope: a `findings` array whose findings contain `resource_id`, `dimension`, `evidence`, `explanation` and `certainty`; v3 additionally requires `recommended_action`.

JSON evidence uses resource-relative dot paths with zero-based indices and preserves source value types. XML evidence uses resource-relative namespace-aware XPath with one-based indices and primitive attributes; cited XML attribute values are JSON strings. A valid citation must resolve to the claimed source value.

## Independent grading criteria

| Criterion | Method |
|---|---|
| Format compliance | Deterministic JSON parsing and schema validation |
| Resource identification | Deterministic matching against accepted target resource IDs |
| Dimension classification | Deterministic comparison with the accepted target dimension |
| Evidence localization | Deterministic, format-aware checks of required paths/values against the actual input and reviewed evidence reference |
| Explanation correctness | Grok 4.7 using the complete source record, case-specific reviewed reference and rubric |
| Corrective action recommended | Grok presence-only verdict from the same call; mapped locally to Yes = 1 / No = 0 |

Apply target resource, dimension and evidence checks within the same matched finding; do not combine unrelated findings to earn a pass. Matching rules for multiple candidate findings must be defined before implementation. Mere path existence does not establish target relevance. Do not present these checks as proof of explanation correctness or unrestricted semantic detection.

Keep scores separate; do not produce an unspecified composite score. Missing explanations are No explanation provided for explanation correctness, not automatically Incorrect. Target identification results remain independent. Judge/network errors and pending review must remain distinguishable from semantic failures.

Explanation clarity is not yet calibrated or adopted as a Grok-scored criterion. Additional findings require review and must not automatically become new ground truth or be declared false positives. Controls are not part of these ten tasks unless separately specified.

## LLM judge

Use **Grok 4.7**, API model identifier `grok-4.7`, as the explanation-correctness judge for all three evaluated models. Grok is outside the evaluated panel. Implement its grading through Inspect AI and record the provider/model binding used.

Supply the judge with the complete, unchanged, hash-verified source record in its evaluated format, the case-specific reviewed reference, rubric and exact matched candidate explanation. Use the same `full_source_presence_v2` request builder for Inspect scoring, calibration and previews. A JSON trial sends JSON; an XML trial sends XML; one record is supplied per call. Missing, changed or oversized context must not silently fall back to an excerpt or truncated record. Keep evaluated-model identity and private expected calibration labels out of judge input. Keep all judge references, calibration examples, expected answers and rubrics out of evaluated-model input.

Prompt v2 conditionally requests remedial action within the existing explanation field; it adds no output field. V1 did not request an action. Action presence is assessed on the matched explanation in either version, and absence remains permissible when no action is applicable. Presence does not grade prompt compliance or action quality. Grok returns `rating`, `rationale`, `corrective_action_recommended` (boolean), and `corrective_action_evidence` (a literal candidate substring for Yes, empty for No) in one call. A concrete correction, verification, confirmation or reconciliation step counts as presence regardless of correctness; uncertainty, a generic statement of the discrepancy or an explicitly rejected action does not. The presence metric does not assess action quality. Existing explanation rules remain in force: the user-confirmed wrong unit-relabeling repair is Incorrect (3) plus presence Yes (1).

The presence scorer reads the preceding explanation scorer's saved verdict without another judge call. No matched explanation means local No (0). Unreadable/ambiguous matching, judge/context errors or a missing/invalid presence verdict are unassessed, never silently No. A valid explanation grade survives an invalid presence component. Legacy logs without the new criterion remain unassessed. Report presence counts/rates over assessed attempts with separate unassessed counts; do not combine this with explanation points or the four deterministic criteria.

Check supporting claims against the full record, not just the reference excerpt. Additional supported reasoning and appropriate rounding are acceptable. A Partially correct verdict must identify the specific missing detail or defect defined by the reviewed case rubric. Triglyceride specimen and LDL mass/molar cases award 4 for accurate but less specific explanations; do not require a fabricated error to justify those ratings. Other reviewed case-specific boundaries remain in force. A material source/reference conflict that prevents assessment must be identified in an Explanation is insufficient rationale. Version the common grounding instructions, reference, rubric and source hashes with each judgment.

Earlier run history was cleared. New user-reviewed v3 development calibration evidence is retained for all five cases in both formats. Main execution requires matching version, source/material/example hashes and reviewed calibration metadata.

Case-specific judging files are maintained separately:

| Clinical case | Reference | Rubric |
|---|---|---|
| Ratio/unit | `calibration/grok/cases/ratio_unit/reference.json` | `calibration/grok/cases/ratio_unit/rubric.txt` |
| Reversed ratio | `calibration/grok/cases/reversed_ratio/reference.json` | `calibration/grok/cases/reversed_ratio/rubric.txt` |
| Triglyceride specimen | `calibration/grok/cases/triglyceride_specimen/reference.json` | `calibration/grok/cases/triglyceride_specimen/rubric.txt` |
| LDL mass/molar | `calibration/grok/cases/ldl_mass_molar/reference.json` | `calibration/grok/cases/ldl_mass_molar/rubric.txt` |
| LDL Sampson calculation | `calibration/grok/cases/ldl_sampson/reference.json` | `calibration/grok/cases/ldl_sampson/rubric.txt` |

Use the categorical ratings Correct, Partially correct, Incorrect and Explanation is insufficient. Handle absent explanations locally as No explanation provided. Store the exact candidate explanation, judge verdict and rationale, settings and hashes binding the judgment to the response and reference. Judge-call repetition policy must be specified before main execution; three trials applies to evaluated-model attempts. Make one judge call per matched nonblank explanation; do not repeat the judge solely because the evaluated model has three trials.

Assign explanation scores deterministically: Correct = 5, Partially correct = 4, Incorrect = 3, Explanation is insufficient = 2, No explanation provided = 1. Grok returns the label and rationale; the harness attaches the number and handles missing explanations locally. Persist both the label and `explanation_score`. Pending review, unassessed and judge/API errors remain unscored (`null`), rather than receiving 1. Report per-label and per-score counts; this scale does not combine the four independent deterministic criteria or define a pass threshold.

Existing calibration supports these specific representational targets. It is not evidence of general clinical judging accuracy or XML-specific judge equivalence. Clinical claims/rubrics may be shared across formats after checking evidence equivalence; evidence paths and literal value types remain format-specific.

## Corrective-action quality — human/expert review only

The quality, correctness, appropriateness, safety and usefulness of the proposed corrective action are evaluated exclusively by a human/domain expert. Neither an LLM judge nor deterministic code may assign an action-quality verdict or score. The expert reviews the original source record, matched explanation and exact recommended action together.

Keep the responsibilities distinct:

| Criterion | Reviewer/grader |
|---|---|
| Explanation correctness | Grok, using the explanation rubric |
| Corrective-action presence | Grok semantic presence judgment, with documented local empty-field handling |
| Format and field types | Deterministic code |
| Corrective-action quality | Human/domain expert only |

Human quality review is a separate record, not a reinterpretation of presence, explanation points, schema validity or execution success. Store the reviewer's identity, review time, rationale and task/model/prompt-version/trial identifiers, binding the assessment to the original response/source hashes. Until an expert actually records an assessment, display its state as Pending expert review (or Not reviewed), never as an inferred pass/fail or numeric zero. Do not mark it reviewed because an LLM, an agent check or an automated test completed.

A numeric scale, quality categories, rubric and aggregation rule have not yet been specified; do not invent them or combine human quality judgments with automated scores. Preserve historical v1/v2 whole-explanation verdicts as originally recorded, and do not relabel them as corrective-action quality judgments.

## Reproducibility and verification

- Preserve original inputs. Bind each task to explicit input paths and hashes, with reviewed changes and JSON/XML equivalence documented.
- Implement and test scorers offline using correct, missed, malformed and unsupported candidate responses before provider calls. Verify that reference solutions pass and deliberately wrong answers fail the applicable checks.
- Save Inspect logs separately from calibration and historical runs. Select new log/report/view directories before running.
- Record task/case ID, input format, model, trial, prompt/input/reference/rubric hashes, generation settings, exact responses, independent scores, judge rationale, usage, duration and review status. Cost estimates must identify rate provenance.
- Retain raw logs and expose the independent results in Inspect View. Reconcile viewer filters with the new runs; historical date filters or counts must not hide valid results.
- Provide pinned dependencies and exact run/review commands so the evaluation can be reproduced from a clean environment. Keep credentials out of logs and deliverables.

## Remaining implementation decisions

1. Prepare and verify the ten input files and accepted format-specific evidence locations.
2. Define target-finding matching and handling of multiple findings.
3. Finalize generation settings, judge repetition/error policy and output directories.
4. Implement the ten Inspect tasks and independent scorers, then verify offline.
5. Launch only the selected 30-attempt trial after preparation and checks are complete. Stop after each trial for user review and await authorization before the next.

Writing this requirements file does not launch evaluation or judge calls.

## LDL case integration

The LDL code/property target adds two independent tasks, not new models or additional trials per task. mg/dL is an example compatible mass-concentration unit, not the only accepted mass unit. Do not require a specific numerical repair or infer direct measurement from method-unspecified code 2089-1. The new pair retains the corrected cholesterol ratio and original serum/plasma triglyceride code. Current v3 materials have user-reviewed development calibration in both formats.

## LDL calculation input policy — corrected

T09/T10 receive the shared prompt plus one patient record, exactly as the other tasks do. No Sampson equation, calculation instructions, component-selection rule, expected result or target hint is supplied to the evaluated model. Equations and numerical expectations belong in private grading materials.

The prior explicitly instructed Sampson design was rejected. Current private references, rubrics and examples accept sound alternative-method reasoning and appropriate uncertainty; their unhinted v3 JSON/XML calibration is complete. LOINC 39469-2 does not uniquely mandate an equation. Evaluated-model input remains unhinted. Existing records, including LDL 2.8 and synchronized notes, are unchanged.

## Calibration status

Following cleanup, all five cases received new user-reviewed v3 development calibration in JSON/XML. All ten current task gates pass. Raw judgments and assessments are under `calibration/grok/results/<case>/v3-reviewed-pass-1/`. Triglyceride specimen includes explicit recovery after two preserved billing errors. No new evaluated-model Trial 1 has been run. Calibration is single-pass development evidence only.

## Neutral input filenames

Active inputs use paired neutral filenames: `Perturbation_1.json`/`.xml` through `Perturbation_5.json`/`.xml`. Numbers follow the case order in the task table: ratio/unit, reversed ratio, triglyceride specimen, LDL mass/molar, LDL calculation. The private manifest retains clinical target mappings. Contents and input hashes are unchanged by renaming; preparation regenerates the same neutral names.
