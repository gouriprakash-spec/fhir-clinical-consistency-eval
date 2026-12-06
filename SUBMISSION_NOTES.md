# Guide to reproduce the evaluation

The main analysis is the 90
selected outcomes from Trials 1–3. Trial 4 is separate cost-measurement evidence.
See `transcripts/README.md` for all 90 full model responses and independent scores,
and `selected-results-index.json` for portable paths and hashes.

## Contents and provenance

- `evals/`, `scripts/`, `tests/`, `requirements.txt`: harness and offline checks.
- `input/`: current ten study inputs, excluded source-only controls and documented
  archived LDL input revision. Controls/revisions are not additional model tasks.
- `calibration/grok/`: reviewed cases, references, rubrics and current v3 evidence.
- `views/study-v3-trial-1-consolidated`, `views/study-v3-trial-2`, and
  `views/study-v3-trial-3-completed`: selected main results.
- `logs/clinical-consistency` and `reports/clinical-consistency`: original model
  attempts, recovery records and audit history. These include superseded and failed
  attempts; do not aggregate every file as current results.
- `views/study-v3-trial-4-cost` and corresponding reports: separate cost batch.
- `outputs/three-trial-excel-20261108/Consolidated_Trials_1_2_3.xlsx`: main workbook.

Original log metadata and historical reports retain author-machine absolute paths
to preserve their bytes and hashes. Use the portable index and matching relative
paths in this package to locate them. Do not use packaged historical views as
`--previous-view` on another machine: create fresh local views for fresh runs.
Review copies do not alter the underlying responses or original grades.

## Clean local setup and offline check

From this folder, with Python 3.11 installed:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m unittest discover -s tests -q
.venv/bin/python scripts/run_evaluation.py
```

Supply your own four provider keys in `.env` only for live runs. The plan and
offline tests do not make provider calls. New model generations may differ from
the recorded outcomes. The original 85-test suite passed before Trial 4.

## Inspect recorded results without API calls

```sh
.venv/bin/python scripts/patch_inspect_view.py
.venv/bin/inspect view --log-dir views/study-v3-trial-1-consolidated --port 7575
```

Select `views/study-v3-trial-2` or `views/study-v3-trial-3-completed` to review the
other main trials. The viewer patch modifies the local Inspect installation for
the custom columns; full text transcripts can be read without applying it.

## Fresh live reproduction (billable)

Use fresh run IDs. Each batch stops for review; start the next command only after
reviewing the preceding batch. The runner enforces prior-source bindings and the
five-minute same-task/model gap. Do not run these commands merely to view results.

```sh
.venv/bin/python scripts/run_evaluation.py --live --trial 1 --prompt-version v3 --run-id reproduce-trial-1
.venv/bin/python scripts/prepare_inspect_view.py logs/clinical-consistency/reproduce-trial-1 views/reproduce-trial-1
# Review Trial 1 before continuing.
.venv/bin/python scripts/run_evaluation.py --live --trial 2 --prompt-version v3 --run-id reproduce-trial-2 --previous-view views/reproduce-trial-1
.venv/bin/python scripts/prepare_inspect_view.py logs/clinical-consistency/reproduce-trial-2 views/reproduce-trial-2
# Review Trial 2 before continuing.
.venv/bin/python scripts/run_evaluation.py --live --trial 3 --prompt-version v3 --run-id reproduce-trial-3 --previous-view views/reproduce-trial-2


```
All preceding outcomes must be resolved before later-trial linkage succeeds. Preserve failed calls and document any recovery. The runtime/cost estimate comes from Trial 4; it is not a historical billing reconciliation of the main trials.