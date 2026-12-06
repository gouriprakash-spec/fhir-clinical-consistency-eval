# Current evaluation implementation

Earlier run history was cleared. The newly authorized ratio/unit calibration and its previews are now retained; see the assessment linked from `calibration/grok/cases/ratio_unit/case.json`. No new evaluated-model run or viewer result is recorded. This document describes the current implementation, not measured evaluated-model performance.

`evals/data.py` loads ten hash-bound tasks from `input/study/manifest.json` and verifies JSON/XML equivalence. Each evaluated-model input is the shared `evals/prompt.txt` plus one full record; no private reference, formula, target hint or rubric is included. Source-only controls are not tasks.

`evals/grading.py` deterministically checks format, target resource, dimension and primary-relative evidence. Checks refer to the same finding. Duplicate target findings are ambiguous; unreadable output remains unresolved. Extra findings do not substitute for the target.

`evals/judge.py` constructs `full_source_presence_v2` requests using the exact source serialization, reviewed reference, common instructions and case rubric. The scorer uses explicit Grok 4.7/xAI credentials and endpoint binding. One call returns explanation rating/rationale and recommendation presence with literal supporting evidence. `evals/scorers.py` attaches explanation points and a second ordered presence scorer reads the same verdict without making another call.

Explanation points: Correct 5, Partially correct 4, Incorrect 3, Explanation is insufficient 2, No explanation provided 1. Presence: Yes 1, No 0, unassessed for unresolved matching/errors. A wrong recommended repair can retain Incorrect (3) and presence Yes (1). A missing explanation is handled locally; valid explanation grades survive invalid presence fields. No combined score is defined.

`scripts/run_evaluation.py` prints a plan by default. `--offline` creates fresh mock artifacts; `--live` uses providers only after current calibration gates pass. `--pilot` selects Perturbation 1 JSON/XML, three models, one trial each. Full scope is five cases × two formats × three models × three trials = 90 planned attempts. Live calibration and evaluation require reviewed, authorized payload scope. `evals/config.py` sets three trials and a 300-second gap. `evals/scheduling.py` measures the gap from prior model-attempt completion for the same task/model, including failed attempts; judge time counts toward elapsed time. The runner uses `max_tasks=1` and `max_samples=1`. The first attempt has no delay; offline rehearsals explicitly set the gap to zero. Trial timing metadata is included in logs and JSON reports.

`scripts/report_results.py` exports exact explanation/rationale text, source links, separate explanation points and action-presence counts, and explicit unassessed denominators. Viewer display copies preserve original source samples and provenance; the local patch adds the required columns. Visual acceptance remains pending under `inspect_view_requirements.md`.

Fresh verification can use the test suite and source-equivalence checks. Tests use temporary log directories and fake-clock pacing, preserving the cleared workspace run history.
