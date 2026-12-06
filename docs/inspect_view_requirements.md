# Inspect View requirements

Last updated: November 7, 2026.

Status: revised requirements for the new study; viewer implementation and rendered verification pending. This document replaces the historical viewer requirements for earlier patient runs. Evaluation scope is defined in [evaluation_requirements.md](evaluation_requirements.md).

## Immediate priority: review a fresh rendered view

Before proceeding with further evaluation runs, establish that Inspect View presents the pilot clearly and meets these requirements. Visual quality is an acceptance requirement. Adding columns, applying a JavaScript patch or receiving an HTTP 200 response does not establish that the rendered view is usable or complete.

Run logs, reports and viewer copies were removed at user request, and pilot viewers were stopped. No active pilot display remains. Preserve the display requirements and implementation; rendered acceptance must be verified against a future retained run.

Complete a rendered-browser walkthrough and give the user the working pilot view to review before expanding execution. If browser access is unavailable, record visual verification as blocked or pending and stop short of claiming acceptance. The current partial implementation and outstanding checks are documented in [inspect_view_implementation.md](inspect_view_implementation.md).

## Visual quality and interaction requirements

Keep the native Inspect interface consistent and readable. The initial view must make the selected study/run group, pilot or main-study scope, coverage and review status easy to find. Users should be able to identify the task, input format, evaluated model, trial and independent results without opening raw logs.

- Preserve the sixteen-column order below, including separate Vendor and Model columns and an independent corrective-action presence column. Use deliberate column widths, aligned headers and cells, consistent row spacing, and readable text at normal browser zoom. Avoid overlapping controls, clipped headers and duplicate score columns.
- Accommodate the wide results table with an obvious horizontal scroll area. Keep row identity and column headings available while navigating wide or long tables, using pinned identity columns and sticky headings or an equivalent readable detail layout. Do not squeeze every field into unreadably narrow cells.
- Keep long explanations and judge rationales as concise previews in the table. Provide a clearly discoverable expanded view with wrapped, selectable full text and enough space to read it. Expanding text must not obscure adjacent results or trigger unintended row navigation.
- Label evaluated-model Explanation Text, Grok Judge Rationale and local review notes distinctly. Show categorical verdicts in full, or make the full label immediately accessible. Do not rely on color or hover alone to communicate a score, error or review state.
- Make filtering, sorting, column selection and clearing filters easy to find. Show when filters are active and distinguish the visible count from total in-scope coverage. Missing explanations and errors must remain discoverable.
- Support keyboard access to filters, sorting, disclosure controls and trial details, with visible focus and readable contrast. Verify both the normal desktop view and a narrower browser window; horizontal scrolling is acceptable, inaccessible controls and lost content are not.
- Show understandable loading, empty, filtered-empty and error states. Preview loading or refresh must not briefly replace known results with misleading zeros, missing-target notes or final verdicts.

## Rendered review and release gate

Record the run group, viewer URL, viewport size and review date with screenshots or equivalent rendered evidence. Check the following in the actual browser:

1. Open a fresh layout and confirm the requested default column order, hidden generic Score/Task Args, readable headers and explicit pilot scope.
2. Locate all six pilot attempts and verify the exact default sequence: JSON Argon, JSON Astra, JSON Fable, XML Argon, XML Astra, XML Fable. Confirm JSON and XML remain distinct, Vendor and Model are separate, and Grok is identified only as judge.
3. Read an exact target explanation and its separate full judge rationale through the expanded UI; compare them and the independent scores with the source log.
4. Exercise task/format/model/trial/execution-status/review-status filtering, sorting and clearing filters. Check horizontal/vertical scrolling and keyboard access without losing row identity or controls.
5. Change column visibility/order and filters, refresh at the same origin, and verify the chosen preferences and complete row data persist.
6. Check missing-explanation, unassessed, pending, evaluation-error and judge-error presentation using clearly labeled local fixtures if those states are absent from the pilot. Keep fixtures outside actual study results and denominators.
7. Confirm Execution Status and Review Status are separate visible, independently filterable columns. For the current six pilot rows, Execution Status is Execution Completed and Review Status is Pending review. Confirm any review/error annotations remain distinct from verdicts, and verify source logs and responses are not changed by presentation work.

Track each check as passed, failed or pending with evidence. Resolve material readability and interaction defects, repeat the affected checks, and present the rendered pilot to the user for review before further evaluation runs. Keep implementation status separate from acceptance status; a partially patched viewer has not passed this gate.

## Records to display

Display the new study's Inspect AI results across all ten tasks and all three evaluated models. Identify study membership using an explicit study/run-group identifier and its selected log directory, not a hard-coded calendar date, filename date or file modification time. Record timestamps in the original logs and show dates/times consistently in America/New_York.

| Task ID | Display label | Format |
|---|---|---|
| T01_ratio_unit_json | Ratio/unit mismatch — JSON | JSON |
| T02_ratio_unit_xml | Ratio/unit mismatch — XML | XML |
| T03_reversed_ratio_json | Reversed cholesterol ratio — JSON | JSON |
| T04_reversed_ratio_xml | Reversed cholesterol ratio — XML | XML |
| T05_triglyceride_specimen_json | Triglyceride specimen mismatch — JSON | JSON |
| T06_triglyceride_specimen_xml | Triglyceride specimen mismatch — XML | XML |
| T07_ldl_mass_molar_json | LDL mass/molar mismatch — JSON | JSON |
| T08_ldl_mass_molar_xml | LDL mass/molar mismatch — XML | XML |
| T09_ldl_sampson_json | Sampson LDL calculation mismatch — JSON | JSON |
| T10_ldl_sampson_xml | Sampson LDL calculation mismatch — XML | XML |

The panel is Claude Fable 5.1 (`anthropic/claude-fable-5-1`), Gemini 4 Argon (`google/gemini-4-argon`) and GPT-6 Astra (`openai/gpt-6-astra`). Grok 4.7 (`grok-4.7`) is the explanation judge, not a fourth evaluated model. Display actual returned model identifiers in run details alongside requested identifiers.

Run three trials per task per evaluated model: 90 planned evaluated-model attempts, comprising ten tasks × three models × three trials. This is an expected coverage target, not a fixed viewer-row count: Inspect may group trials within logs. Make every individual trial accessible regardless of grouping. Show incomplete, failed and cancelled attempts with explicit status; do not hide them to make the coverage appear complete. Distinguish reruns from the intended three-trial set so they do not silently inflate reported results.

Make the configured 300-second gap, actual wait, elapsed interval since the previous same-task/model attempt completed, and UTC attempt start/completion timestamps accessible in trial details or the linked JSON report. A long intentional wait must not be presented as provider latency.

Keep calibration logs and historical evaluation logs outside this study's default view. Do not include old controls, Opus runs or earlier perturbation tasks by default. Filtering affects presentation only; preserve original logs and model outputs. Provide visible task, case, format, evaluated-model, trial and run-status filtering. Keep all ten tasks available together rather than silently restricting the viewer to the latest task.

## Explanation visibility and missing results

Do not filter out a trial because its target explanation is missing or blank. Such a filter would conceal misses, malformed responses and failed attempts. All in-scope trials must remain accessible.

At trial level, Explanation Text means the exact explanation from the matched target finding, stored as `target_explanation_text` or an explicitly documented equivalent field. Preserve the full text. Unrelated findings do not substitute for a target explanation. Target-finding matching rules must be defined by the evaluation implementation before scoring.

If no target explanation exists, show a clearly labeled local status such as `[Review note: No target explanation]`; do not present it as model-generated text. Do not fabricate a note saying a target was missed when output parsing, task failure or matching is unresolved. Show the appropriate failure or pending status instead.

## Columns and order

For individual trial results, show these columns in order:

| Order | Column | Display rule |
|---|---|---|
| 1 | Execution Status | Source execution state only: Execution Completed (for source status success), Started, Error or Cancelled. Never append human-review text or infer execution failure from a judge verdict. |
| 2 | Review Status | Independent human-review state: Pending review by default; Reviewed or Changes requested only when explicitly recorded. Never infer completion from execution success, a judge score or an agent check. |
| 3 | Task | Canonical descriptive label from the task table. |
| 4 | Input Format | JSON or XML. |
| 5 | Vendor | Google, OpenAI or Anthropic, separately from the model name. |
| 6 | Model | Gemini 4 Argon, GPT-6 Astra or Claude Fable 5.1; evaluated model, not judge. |
| 7 | Trial | Stable trial identifier, 1–3 within the designated run set. |
| 8 | Resource Identification | Independent deterministic result for the target resource ID. |
| 9 | Dimension Classification | Independent deterministic result against the target's accepted dimension. |
| 10 | Evidence Localization | Independent deterministic, format-aware target-evidence result. |
| 11 | Format Compliance | Independent JSON-output parsing/schema result. |
| 12 | Explanation Correctness | Display the verdict with its assigned score, for example `Correct (5)`; retain the separate raw label and numeric score in details/exports. |
| 13 | Corrective action recommended | Yes (1), No (0), or Not assessed; presence only, not correctness. |
| 14 | Corrective Action Text | Exact `recommended_action` field for v3. For earlier runs, show only the saved verbatim judge excerpt from the explanation, labeled by provenance in details/exports. Expand to read the complete saved text. Never infer or rewrite a recommendation. |
| 15 | Explanation Text | Exact matched target explanation, or a separately identified local status note. |
| 16 | Judge Rationale | Grok's explanation for its verdict, separately labeled from evaluated-model text. |

Keep action presence and action text distinct. A populated action field can contain a denial or a non-action statement, so text alone is not a Yes verdict. Preserve full legacy Explanation Text even when its action excerpt is repeated in the action column; do not rewrite historical model output. Use `No action provided` for known empty/absent action and `Not assessed` for unavailable or unresolved action data. Preserve `corrective_action_text_source` (`recommended_action`, `judge_excerpt_from_explanation`, `no_action`, or `not_assessed`) in details and JSON reports.

Retain context such as tags, completion time, samples, tokens and duration. Expose case ID, input/reference/rubric/prompt hashes, requested/returned model identifiers, judge settings and judge usage/timing in run or sample details. Show the judge model as Grok 4.7 and keep its usage distinct from evaluated-model usage where available. Cost estimates must identify their rate provenance.

Hide Task Args and the generic Score column by default. Do not imply a combined overall score. Avoid duplicate visible columns for the same criterion. Explain any `/mean` suffix as aggregation across attempts for one criterion, not across different criteria.

The new study does not define Control Passed, Explainability or a standalone Discrepancy Detected score. Do not carry these old columns forward as if they were scored. Resource identification, dimension and evidence checks are not equivalent to unrestricted semantic detection. Explanation clarity may be added only if separately specified and calibrated.

If the standard Inspect listing groups multiple trials in one row, show run-level summaries there and make the full trial table and exact explanations accessible in sample details or a companion report. Do not display one selected explanation as representative of an entire grouped run without identifying its trial. A custom trial table or viewer extension is an implementation option, not an assertion that stock Inspect View supports these columns automatically.

## Rating and aggregation semantics

| Criterion | Trial-level values |
|---|---|
| Resource Identification | 1 or 0 when assessed |
| Dimension Classification | 1 or 0 when assessed |
| Evidence Localization | 1 or 0 when assessed |
| Format Compliance | 1 or 0 when assessed |
| Explanation Correctness | Correct; Partially correct; Incorrect; Explanation is insufficient; No explanation provided |

The user-defined explanation scale is:

| Label | Score |
|---|---|
| Correct | 5 |
| Partially correct | 4 |
| Incorrect | 3 |
| Explanation is insufficient | 2 |
| No explanation provided | 1 |

Apply this mapping deterministically after judging. The final category is handled locally without a Grok call. Pending review, unassessed states and evaluation/judge errors have no numeric explanation score. Scores apply to explanation correctness only; keep the four deterministic criteria separate. Show category/score counts without inventing a combined score or a new success threshold.

Corrective action recommended is a separate binary criterion from the same Grok call. Preserve the literal supporting excerpt in score/sample details and exports. The user-reviewed wrong unit-relabeling calibration example has explanation Incorrect (3) and presence Yes (1). Missing target explanation is local No (0); unresolved matching or judge/protocol failures are Not assessed. Historical results without this criterion remain Not assessed, even if a reader can infer a recommendation from their text. Show assessed/Yes/No/unassessed counts independently and hide duplicate raw presence-metric columns by default.

Keep unassessed, pending, evaluation-error and judge-error states distinguishable from reviewed failures. A failed API call is not an incorrect clinical explanation. Whether malformed output still permits content scoring follows the scorer specification; the viewer must not invent zeros for unassessed criteria.

A missing target explanation has Explanation Correctness = No explanation provided (1), while applicable deterministic scores remain independent. “Explanation is insufficient” (2) means a supplied explanation lacks enough assessable reasoning. Preserve both the label and the explicitly defined numeric mapping. For legacy insufficient/missing-explanation verdicts, use current display labels and preserve original stored values as provenance.

For each task/model pairing, make all three trials accessible and report coverage and criterion-specific results. For deterministic scores, show assessed counts and denominators alongside pass counts/rates. For explanation correctness, show category counts and separately report No explanation provided, pending and errors; do not silently count excluded values as passes or failures. Do not assign pass-rate or pass^k semantics to the categorical verdicts without an explicitly specified success rule.

JSON and XML summaries must remain separately identifiable for each of the five clinical cases. Do not merge separate clinical targets or input formats into a single task score. Summaries must expose trial variation, not only a headline mean.

## Labels, sorting and persistence

Use the canonical descriptive task labels above, preserving stable task IDs in metadata. Normalize implementation aliases before display, filtering and sorting. Prefer saved task metadata over filename-derived names. Filename spelling must not split one task into multiple groups; normalization must not merge JSON and XML tasks.

Use this explicit default sort hierarchy:

1. **Input format: JSON first, XML second.** This applies across the entire study: every JSON result precedes every XML result.
2. **Clinical case:** within each format, use Perturbation 1 through Perturbation 5 in study order.
3. **Evaluated model: Argon, Astra, Fable**, using explicit ranks rather than alphabetical vendor/model names, completion time, file order or request order.
4. **Trial:** ascending trial number within each task/model.

For the six-attempt Perturbation 1 pilot, the required default row order is exactly:

| Row | Input Format | Vendor | Model |
|---|---|---|---|
| 1 | JSON | Google | Gemini 4 Argon |
| 2 | JSON | OpenAI | GPT-6 Astra |
| 3 | JSON | Anthropic | Claude Fable 5.1 |
| 4 | XML | Google | Gemini 4 Argon |
| 5 | XML | OpenAI | GPT-6 Astra |
| 6 | XML | Anthropic | Claude Fable 5.1 |

Vendor and Model must be separately filterable columns; preserve full requested and returned model identifiers in run details. Apply the revised format/case/model/trial defaults once to existing saved layouts so an older task-descending or vendor-alphabetical sort does not override this change. A fresh layout and a reset to default must both use the hierarchy above. Preserve subsequent explicit user sorting and filters, while retaining every underlying attempt. Loading preview/detail data must not silently change the active sort. Use URL-safe log filenames so display punctuation cannot break log links.

Persist selected columns, visibility, order and filters across refreshes at the same browser origin. Apply agreed defaults for a fresh browser layout. Load full model, score, status, format, trial, explanation and rationale data reliably; preview updates must not overwrite detailed values. Lightweight preview rows must carry the same task display label and custom result fields as detailed rows. A completed result must be fully identifiable on initial listing and after refresh without opening its log. Preserve these fields through browser-cache/database serialization and keep loaded details when an older or metadata-free preview arrives. Verify this with a fresh data cache as well as an existing saved layout; a raw task ID with blank result fields is a loading defect.

Provide explanation and rationale previews with access to the complete text in sample details or a readable expanded view. Preserve complete values in exported tables; hover must not be the only way to access them.

Serve Inspect View at http://127.0.0.1:7575/ while the local viewer is running. Do not claim it is running or patched until verified.

## Human/expert corrective-action quality review

Corrective-action quality is reviewed exclusively by a human/domain expert. The Yes/No presence score, nonempty action text, valid output schema and successful execution do not establish action quality. No LLM or deterministic quality verdict may be displayed or synthesized.

Present any recorded expert assessment and rationale separately from Grok results and automated checks, with explicit human/expert attribution, reviewer identity, review time and original response/source linkage. Keep the complete explanation and action text available to the reviewer. Human quality review remains Pending expert review until explicitly recorded; the general row Review Status must not silently imply that quality review is complete. A quality score/category scale and dedicated review controls remain to be defined; do not add invented labels or scores. Preserve original responses, machine grades and prior-version provenance.

## Companion results and provenance

Provide a Markdown results table or linked per-trial detail containing independent scores, exact target explanation, judge verdict and rationale. Keep evaluated-model explanations, separate action text, Grok rationales and local notes distinct. Export the actual action text and its provenance independently of the presence score. Include source-log links, task/case/format/model/trial identifiers and review/error status.

Use fresh study log/report/view directories. If viewer snapshots are used, document their source logs and refresh procedure, and verify consistency with source results. Viewer filtering, snapshots and UI patches must not alter original responses or source logs.

## Acceptance checks

- All ten tasks and Fable, Argon and Astra are available together in the study view; Grok appears only as judge metadata.
- All 90 planned evaluated-model attempts are accounted for after execution, or missing/incomplete attempts are explicitly identified. Viewer-row count need not equal attempt count.
- Every trial has a task/case ID, format, evaluated model and stable trial identifier; reruns cannot silently inflate the three-trial denominators.
- No study trial is hidden solely for missing Explanation Text, a malformed response, a failed call or a pending judge verdict.
- Historical tasks, controls, calibration runs and Opus runs are excluded from the default study scope.
- Execution Status and Review Status remain separate in defaults, filters, refreshes and display projections; success never marks human review complete.
- Independent scores appear separately; generic Score and Task Args are hidden by default.
- Correctness labels retain the explicit 5–1 mapping; missing explanation is No explanation provided (1). Judge errors and pending states remain unscored and distinguishable from semantic failures.
- Corrective Action Text is separately accessible from the presence score and Explanation Text, survives preview loading/cache refresh, and identifies direct-field versus legacy-excerpt provenance without changing original responses.
- Exact explanations and Grok rationales are separately accessible per trial. Grouped rows cannot misrepresent a single explanation as covering all trials.
- Default/reset sorting places all JSON results before all XML results; within each format/case, model order is Argon, Astra, Fable and trials ascend. Verify the six-row pilot sequence above on a fresh layout and after migrating an existing layout.
- JSON/XML tasks remain distinct during normalization, sorting, filtering and aggregation.
- Selected layout/filter preferences persist after refresh, and complete row/sample data loads reliably.
- Trial-level outputs and aggregate denominators agree with original Inspect logs; original outputs remain unchanged.
- Verify the final viewer behavior in a rendered browser before claiming these requirements are implemented.

## Calculation target distinction

T09/T10 retain logical classification; T01–T08 are representational. All ten tasks use only the shared prompt plus one record, without calculation hints. Effective prompt hashes must match the shared prompt hash. Mark pending LDL calculation regrading/recalibration distinctly from success. The earlier instructed-calculation mock run is historical and must not be presented as validation of the corrected task. Current study ID: clinical-consistency-json-xml-v4.

## Calibration and cleanup status

No run results or snapshots are retained. Fresh joint-protocol calibration and a fresh rendered viewer walkthrough are required before acceptance. The current model prompt remains unhinted.
