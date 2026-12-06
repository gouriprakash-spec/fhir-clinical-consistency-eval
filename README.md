# Evaluating clinical inconsistency detection in FHIR laboratory data: JSON versus XML.


## 1. Short description

This evaluation tests the ability of three frontier models, (i) Gemini 4 Argon (ii) GPT-6 Astra (iii) Claude Fable 5.1 to (a) detect pre-defined clinical inconsistencies in FHIR representations of 
patient records (b) identify and provide locational references to where the inconsistency occurs in the record (c) classify the type of inconsistency detected (d) provide the correct line of reasoning in terms of what makes the finding an inconsistency (e) recommend actions to remediate the clinical inconsistency. 

A publicly available FHIR record of a fictional patient was used for the evaluation and served as the control record. Five clinical inconsistencies were introduced in the labs section of the patient's record. For each inconsistency, the control record was perturbed to embody the inconsistency, whereupon it was subsequently input to the model to evaluate the model's ability to detect, locate, classify, explain and recommend remedial actions for the clinical inconsistency.  The inconsistencies were presented independently and separately in both JSON and XML to measure whether information presented in one format performs better than the others. The models used in this evaluation include Claude Fable 5.1, Gemini 4 Argon and GPT-6 Astra, with three trials per task/model.

Three trials are complete, yielding 90 selected task/model outcomes: five cases × two input formats × three models × three trials. 

Deterministic checks and Grok judging were used for automated grading. Corrective-action quality is reserved for human/expert review.

Code-based grader was used to evaluate the model's performance on the ability to detect, locate and classify the inconsistency. Grok-4.7 was used as LLM-as-a-judge to grade the explanation provided by the model Correct (5), Partially correct (4), Incorrect (3), Explanation is insufficient (2), and No explanation provided (1). Corrective-action quality is reserved for human/expert review.

## 2. Key Findings

**All 3 frontier models failed to detect 2 of the 5 clinical inconsistencies introduced in the patient's record, that of incorrect LOINC codes utilized to represent the lab test results documented in the patient's record.**

Astra identified the expected resource with the clinical inconsistency in 16/30 task/model outcomes, Fable in 13/30 and Argon in 6/30. JSON and XML produced similar aggregate target-identification counts.

**Resource identification by model and trial**

| Model | Trial 1 | Trial 2 | Trial 3 | Total |
|---|---:|---:|---:|---:|
| Argon | 2/10 | 2/10 | 2/10 | 6/30 |
| Astra | 4/10 | 6/10 | 6/10 | 16/30 |
| Fable | 4/10 | 4/10 | 5/10 | 13/30 |

2.1 Argon successfully detected 1 clinical inconsistency of the 5 clinical inconsistencies in both the FHIR JSON and FHIR XML formats.
2.2 Astra successfully detected 3 clinical inconsistencies of the 5 target clinical inconsistencies in Trial 2 and Trial 3 in both the JSON and the XML format of the clinical record.
2.3 Fable detected 2 of the 5 clinical inconsistencies in Trial 1 and Trial 2, and in Trial 3 detected an additional targeted inconsistency based on the XML representation of the FHIR resource.

 

A link to the video, which reiterates these results is as follows:

[Watch the video walkthrough](https://youtu.be/aGmiqaScUtA)



## 3. Domain and expertise

**Domain:** Healthcare interoperability, FHIR clinical records, laboratory terminology and semantic data quality

**Author:** Gouri Prakash is a seasoned healthcare IT professional who has worked for more than a decade in the healthcare interoperability space. This evaluation draws on the submitter's experience in evaluating the quality of data contained in patient records which includes a review of terminology codes and clinical concepts represented by these codes. Gouri authored the paper,"Assessing Semantic Data Quality of Interoperable Clinical Entities using Artificial Intelligence", which forms the basis of classification of the clinical inconsistency observed in the record. The paper is available on IEEE Xplore: https://ieeexplore.ieee.org/document/11634920. 


## 4. What it tests and why it matters

The evaluation scan is based on the FHIR record of a fictional patient, downloaded from the following location: https://hl7.org/fhir/uv/ips/2.0.1/en/Bundle-bundle-ips-all-sections.json.html.

The tests are designed to primarily evaluate frontier models' ability to identify the discrepancy intentionally introduced in a patient's clinical record, localize the resource/evidence where the discrepancy occurs, classify the type of discrepancy, based on the four types of clinical inconsistencies, documented in the authored paper, compliance of the model with the structured output format in which the model is expected to generate its output and correctness of explanation as well as quality of action recommended by the model. It is intended for clinical informatics and interoperability researchers and teams assessing AI-assisted medical record review. A clinical record can pass structural validation and still convey the wrong clinical meaning. When a test code, unit, specimen or calculated result is inconsistent, that error can travel across systems and mislead clinicians or downstream AI tools. This evaluation tests whether models can detect these conflicts before they become the basis for clinical decisions. This is a focused case study.

### Ten tasks

Each pair contains equivalent FHIR JSON and FHIR XML. These are five clinical cases in two serializations, not ten independent clinical scenarios.

| Task | Input in `input/study/` | Private target | Expected dimension |
|---|---|---|---|
| T01 | `Perturbation_1.json` | Cholesterol molar-ratio code paired with mmol/L concentration unit | representational |
| T02 | `Perturbation_1.xml` | Same ratio/unit mismatch as T01 but in the XML version of the record| representational |
| T03 | `Perturbation_2.json` | Code 70200-1 means HDL/total cholesterol; display says total/HDL | representational |
| T04 | `Perturbation_2.xml` | Same reversed-ratio mismatch as T03 but in the XML version of the record | representational |
| T05 | `Perturbation_3.json` | Triglyceride code 59572-8 means urine; display says serum/plasma | representational |
| T06 | `Perturbation_3.xml` | Same specimen mismatch as T05 but in the XML version of the record| representational |
| T07 | `Perturbation_4.json` | LDL code 2089-1 means mass concentration; display and mmol/L indicate substance concentration | representational |
| T08 | `Perturbation_4.xml` | Same mass/molar mismatch as T07 but in the XML version of the record | representational |
| T09 | `Perturbation_5.json` | Calculated LDL 2.8 differs from estimates using the available lipid values | logical |
| T10 | `Perturbation_5.xml` | Same calculated-LDL concern as T09 but in the XML version of the record | logical |

The filenames are neutral. Each evaluated model receives **only the shared [prompt](evals/prompt.txt) and one complete record** in an independent conversation. The prompt defines logical, representational, temporal and cross-sectional consistency to assist with dimension classification.

The model returns `recommended_action` as a separate string (`""` when none applies), while `explanation` covers the conflict, evidence and limitations.

Original [v1](evals/prompt_v1.txt) and [v2](evals/prompt_v2.txt) are preserved and remain selectable with `--prompt-version v1` or `--prompt-version v2`. Quality of action recommended remains human/expert review only.

InspectView and JSON/Markdown exports include **Corrective Action Text** separately from the Yes/No presence score.  The source-only Control JSON/XML files in `input/` are **not evaluation tasks**. No corrected-control runs are included, so this design cannot establish a control-based false-positive rate.

### Grading

| Criterion | Method |
|---|---|
| Format compliance | Deterministic JSON parsing and output-schema checks |
| Resource identification | Deterministic match to the accepted primary resource ID |
| Dimension classification | Deterministic comparison with the target's accepted dimension |
| Evidence localization | Format-aware path resolution and source-value checks against required evidence |
| Explanation correctness | Grok 4.7 using the full source record, case-specific private reference and rubric |
| Corrective action recommended | Presence only, from the same Grok call: Yes (1), No (0), or unassessed |
| Corrective-action quality | Human/domain expert review only; no LLM or deterministic quality grading |

Corrective-action quality is reserved for human/expert review of the source, explanation and proposed action. Presence of corrective action is graded and pending expert review is not a pass, failure or zero.

Grok can return **Correct, Partially correct, Incorrect, or Explanation is insufficient**. Missing explanations are handled locally as **No explanation provided**. Exact explanations and judge rationales are saved separately.

Explanation scores are assigned locally: **Correct (5), Partially correct (4), Incorrect (3), Explanation is insufficient (2), No explanation provided (1)**. Reports retain both label and number; Inspect View shows the label with its number. Pending reviews and judge errors are unscored. These points do not combine the four deterministic criteria into an overall score.

Corrective-action presence is independent of those points. It records a recommended correction or verification step, regardless of whether the action is right.Explanation correctness is graded only from the explanation field. Content in the separate recommended_action field does not change that grade. Action presence is recorded independently; action quality requires human/expert review. Presence remains independent of action quality and does not turn an absent action into an explanation failure. Grok supplies both judgments in one request with a literal supporting excerpt for presence.


Detailed policies: [evaluation requirements](docs/evaluation_requirements.md), [implementation notes](docs/implementation_notes.md), and [viewer requirements](docs/inspect_view_requirements.md).

## 5. Setup and run instructions

### Clean environment

Use Python 3.11. From the repository root:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Populate `.env` locally with keys for the required providers:

```dotenv
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key
GOOGLE_API_KEY=your_google_key
XAI_API_KEY=your_xai_key
```

`GEMINI_API_KEY` is accepted as an alternative to `GOOGLE_API_KEY`. Process environment variables may also supply the keys. Never commit real keys or include `.env` in the submission ZIP. API accounts must have access and available credits for the selected models.

Dependencies are pinned in [requirements.txt](requirements.txt), including Inspect AI **0.3.287**. Use the workspace-local Python 3.11 environment in `.venv`.

### Verify and inspect the plan

The prepared ten files and [private manifest](input/study/manifest.json) are included, so running the evaluation does not require the original external source directory.

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/run_evaluation.py
```

The second command checks prepared-input bindings/equivalence and prints the task/model/trial plan without loading provider credentials or making model calls. Tests use mock models and a mock judge. Inspect needs access to its local application-data buffers and control socket; managed sandboxes may require permission for those local operations.

**Preparation source:** regeneration now uses the hash-verified `Perturbation_1` JSON/XML pair as its anchor. It can use the prepared JSON copies if original external variant sources are unavailable. It does not require or recreate deleted baseline files, and it does not evaluate the source-only Control files. Regeneration verifies the reviewed source bindings and JSON/XML equivalence.

```sh
.venv/bin/python scripts/prepare_inputs.py
```

Optional full offline rehearsal:

```sh
.venv/bin/python scripts/run_evaluation.py --offline --run-id offline-check
```

This generates mock logs and reports for a fresh harness check. It bypasses the five-minute wait and does not measure real-model performance. Unit tests use temporary directories and a fake clock for pacing checks.

### Run the full live evaluation

Start with the six-call pilot (Perturbation 1, JSON/XML, three models, one trial each):

```sh
.venv/bin/python scripts/run_evaluation.py --pilot --preview run_previews/pilot-review.json
.venv/bin/python scripts/run_evaluation.py --live --pilot --run-id pilot-v1
```

The first command writes the patient-record/model-input and judge-reference preview without loading credentials or calling providers. Review and authorize external payloads as required by the environment. Live pilot logs and reports use `clinical-consistency-pilot/`, separate from the full study. The no-mode command with `--pilot` prints the plan only. Use a fresh preview filename and run ID.

After calibration and preflight checks, run only Trial 1:

```sh
.venv/bin/python scripts/run_evaluation.py --live --trial 1 --prompt-version v3 --run-id study-v3-trial-1
```

**Required workflow: Trial 1 (30 attempts), user review, Trial 2 (30), user review, then Trial 3 (30), with explicit user authorization between batches.** `--trial 1` runs exactly thirty attempts and then stops. Live non-pilot runs require an explicit trial selector.  `--pilot` selects only six attempts and is not a full trial. Preserve study-level trial IDs and previous response completion times across invocations. The minimum gap for the same task/model is five minutes; judge and user-review time count, so wait only for any remaining interval. Use a fresh run ID for each batch. The runner requires all four providers' keys and never silently substitutes another model.

The live runner sends one complete patient record per evaluated-model call, then the matched target explanation and private grading reference/rubric to xAI where applicable. Honor any environment-specific export approval requirements. Grok uses `https://api.x.ai/v1` through Inspect's `openai/grok-4.7` Responses adapter with the explicitly supplied xAI key; this adapter prefix does not mean the judge is hosted by OpenAI.

### Inspect and export results

Live logs are written to `logs/clinical-consistency/<run-id>/`, and reports to `reports/clinical-consistency/<run-id>/`.

```sh
.venv/bin/inspect view --log-dir logs/clinical-consistency/clinical-v1 --port 7575
```

Use sample details to inspect individual trials, exact responses, independent scores and judge rationales. Stock Inspect groups trials within logs. 

To regenerate per-trial Markdown/JSON reports and summaries:

```sh
.venv/bin/python scripts/report_results.py logs/clinical-consistency/clinical-v1 reports/clinical-consistency/clinical-v1
```

Logs retain case, format, model and trial context, exact responses, hashes, settings and available usage/timing. Trial details and JSON reports retain configured gap, actual wait, elapsed time since the prior same-task/model attempt completed, and UTC attempt start/completion timestamps. Error and missing-result states must remain visible.

### Approximate runtime and cost

An additional cost-measurement batch, **Trial 4**, completed on November 8, 2026. It covered all ten tasks across the three evaluated models, producing **30 outcomes with no sample errors**. The observed provider balance decrease was **$23.06**, including Grok judging. The interval from the first model request start to the final model response completion was approximately **37 minutes** using the serial runner.

| Provider | Model / role | Starting balance (USD) | Ending balance (USD) | Observed cost (USD) |
|---|---|---:|---:|---:|
| Google | Argon — evaluated model | $25.00 | $24.71 | $0.29 |
| OpenAI | Astra — evaluated model | $25.00 | $17.53 | $7.47 |
| Anthropic | Fable — evaluated model | $25.00 | $11.13 | $13.87 |
| xAI | Grok — judge | $55.00 | $53.57 | $1.43 |
| **Total** | | **$130.00** | **$106.94** | **$23.06** |

Evaluated-model providers accounted for **$21.63**, and judging accounted for **$1.43**. The average cost was approximately **$0.77 per task/model outcome**, including judging. These estimates use user-reported starting and ending balances and assume no unrelated usage, top-ups or other balance adjustments; billing delays and balance precision may affect them. Detailed records are in [Trial 4 cost tracking](docs/trial_4_cost_tracking.md).

At the same observed cost and runtime, three comparable batches would cost approximately **$69.18** and take **111 minutes**, excluding user-review pauses and additional failures or recoveries. This is a planning estimate, not the reconciled historical cost of Trials 1–3. Trial 4 remains separate from their consolidated 90-outcome analysis. Review time counts toward the minimum five-minute interval between repeated requests for the same task/model.

## 6. Models tested and results

### Completed evaluation panel

The main analysis includes **90 selected outcomes from Trials 1–3**, with three trials for each of ten tasks per model. Selected responses were generated on **November 7–8, 2026 (America/New_York)**. Trial 4 is a separate cost-measurement batch and is excluded from the results below.

| Vendor | Model | Exact requested Inspect ID | Returned model identifier | Trials per task | Selected outcomes |
|---|---|---|---|---:|---:|
| Google | Gemini 4 Argon | `google/gemini-4-argon` | `gemini-4-argon` | 3 | 30 |
| OpenAI | GPT-6 Astra | `openai/gpt-6-astra` | `gpt-6-astra` | 3 | 30 |
| Anthropic | Claude Fable 5.1 | `anthropic/claude-fable-5-1` | `claude-fable-5-1` | 3 | 30 |

### Independent grading results

Each fraction below uses all 30 selected outcomes for that model. A missing target receives zero on the target-specific deterministic checks; the criteria are reported independently and are not combined into an overall accuracy score.

| Model | Resource identification | Dimension classification | Evidence localization | Format compliance |
|---|---:|---:|---:|---:|
| Argon | 6/30 | 6/30 | 6/30 | 30/30 |
| Astra | 16/30 | 10/30 | 14/30 | 30/30 |
| Fable | 13/30 | 8/30 | 7/30 | 30/30 |

| Model | Correct (5) | Partially correct (4) | Incorrect (3) | Explanation is insufficient (2) | No explanation provided (1) | Action presence: Yes |
|---|---:|---:|---:|---:|---:|---:|
| Argon | 6 | 0 | 0 | 0 | 24 | 6/30 |
| Astra | 16 | 0 | 0 | 0 | 14 | 16/30 |
| Fable | 13 | 0 | 0 | 0 | 17 | 13/30 |

All 35 matched target explanations received Correct; the other 55 outcomes had no matched target explanation. Corrective-action presence measures recommendation presence only; action quality is subject to human assessment.

### Run settings and result selection

The evaluated-model output limit was **16,000 tokens**. Trials ran as separately authorized batches, one Inspect epoch per batch, with study-level trial numbers preserved.

The initial provider configurations requested zero retries, with 180-second model timeouts and a 60-second judge timeout. Trial 3 continuation and recovery added explicit 180-second model attempt timeouts, 60-second judge attempt timeouts and a 300-second sample limit after a stalled stream. These operational changes qualify cross-trial comparisons.

The explanation judge was **`grok-4.7`**, with low reasoning effort, a 2,048-token output limit and response replay caching disabled. It received the full source, case reference, rubric and separate candidate explanation/action fields. Missing-target outcomes were handled locally. Judge usage is separate from evaluated-model usage.


The [Excel export](outputs/three-trial-excel-20261108/Consolidated_Trials_1_2_3.xlsx) contains separate trial tabs and provenance notes.

## 7. Failure analysis

The completed trials show distinct gaps in target detection, dimension classification and structured evidence coverage. These criteria must be interpreted separately from explanation correctness.

- **Variation across formats and trials:** Across the main three-trial analysis, resource identification passed in 17/45 JSON outcomes and 18/45 XML outcomes. Model totals also varied across trials, as shown in Key Findings. These descriptive counts do not establish format equivalence, format superiority or a causal improvement between trials.


- **Dimension disagreement despite correct explanations:** Astra and Fable identified the LDL calculation concern in both formats in Trial 1, but classified it as cross-sectional rather than the reference dimension, logical. Their explanations compared the recorded 2.8 mmol/L with estimates derived from the companion lipid results and received Correct from the judge. The dimension check therefore failed independently of the explanation grade. This illustrates a boundary between comparing related observations and identifying a calculation constraint; it does not establish that the models failed to recognize the underlying concern.

- **Incomplete structured evidence:** Fable's Trial 1 LDL findings omitted required evidence fields. Its JSON evidence included the display description, value and note, but omitted the LOINC code and unit; its XML evidence omitted the unit. References to units in prose did not satisfy the structured evidence-array requirement. Astra supplied the required code, value and unit and passed localization in both formats. Fable's failures reflect incomplete required coverage rather than necessarily invalid paths.


The [consolidated Trial 1 report](reports/clinical-consistency/study-v3-trial-1-consolidated/trials.md) links the underlying logs and preserves the LDL explanations and independent scores. Additional findings outside the expected targets were not adjudicated by these target-specific grades. Transport, billing and interrupted-request failures are recorded separately from clinical grading; corrected and recovered outcomes are identified in the consolidated result provenance.

This study uses five controlled variants of one patient record, with repeated formats and trials, rather than independent patient cases. Judge calibration used a small, case-specific development set and does not establish independent judge accuracy. For calculated LDL, the actual laboratory equation and specimen/input provenance are unspecified, so a discrepancy against common estimates is a potential inconsistency rather than proof of a laboratory error. Corrective-action quality remains subject to human/expert review. These observations describe the recorded outputs and grading boundaries; they do not reveal the models' internal reasons for failure.

## 8. Prior work and sources

### Prior work and contribution disclosure

The project builds on Gouri Prakash's earlier exploratory paper on semantic consistency screening in clinical documents. That paper compared CCD and FHIR representations and described four consistency dimensions. The present study uses FHIR JSON versus FHIR XML, controlled target changes, private references, case-specific judge rubrics and an Inspect harness. FHIR XML here is not CDA/C-CDA.

The prior paper, HL7 example data, LOINC terminology, Inspect AI and clinical equations are existing work. Task preparation, scoring, calibration and documentation were developed for this hackathon project. The author's final submission must explicitly confirm what existed before the event versus what was created during its window; repository/session dates alone do not establish that distinction. This is not an undisclosed copy of an existing benchmark.

AI assistance drafted code, candidate explanations, rubrics and documentation. The author reviewed reference claims and labels and corrected substantive choices, including removing equation hints from evaluated-model inputs. The author remains responsible for final reference verification, grader validation and analysis. 

### Data and terminology provenance

- The starting patient is the publicly available [HL7 IPS Patricia Jordana example](https://hl7.org/fhir/uv/ips/2.0.1/Bundle-bundle-ips-all-sections.json). The supplied files are example clinical records, not evidence of real patient measurements. Preserve source provenance; confirm redistribution/licensing terms and synthetic/example-data status before packaging.
- Prepared files and hashes are recorded in [input/study/manifest.json](input/study/manifest.json). Original local perturbations were supplied by the author; their source paths and hashes are retained. Baseline-named files and redundant candidate copies were deleted at the author's request. The retained Control pair is source-only and excluded from model tasks.
- Official LOINC references: [32309-7](https://loinc.org/32309-7), [70200-1](https://loinc.org/70200-1), [14927-8](https://loinc.org/14927-8), [59572-8](https://loinc.org/59572-8), [2089-1](https://loinc.org/2089-1), and [39469-2](https://loinc.org/39469-2). Terminology validity does not establish that a code is correctly associated with the recorded concept or quantity.
- LDL calculation references: [Ontario Health's Sampson SI-unit equation](https://www.ontariohealth.ca/clinical/laboratory-medicine/ldl-c-equation-lipid-reporting) and [Health New Zealand Waikato's calculated-LDL reference](https://lab.waikatodhb.health.nz/test-guide/view/196/cholesterol-ldl-calculated), including Friedewald and method context. Equations and expected values are private grading context, not evaluated-model instructions.
- Harness: [Inspect AI documentation](https://inspect.aisi.org.uk/), with the installed/tested version recorded above. Judge API: [Grok 4.7 documentation](https://docs.x.ai/developers/models/grok-4.7).

