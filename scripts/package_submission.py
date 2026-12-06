"""Create a local submission draft without changing source files or calling APIs."""
import hashlib
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inspect_ai.log import read_eval_log

OUT = ROOT / 'outputs/submission-20261108'
STAGE = OUT / 'micro1-clinical-consistency'
if STAGE.exists():
    raise SystemExit('Draft already exists; choose a new output directory before rebuilding.')
STAGE.mkdir(parents=True)
SKIP = {'__pycache__', '.DS_Store', 'node_modules'}

def copy(relative):
    source = ROOT / relative
    target = STAGE / relative
    if source.is_dir():
        shutil.copytree(source, target, ignore=shutil.ignore_patterns(*SKIP, '*.pyc'))
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

for name in ['README.md', 'requirements.txt', '.env.example', '.gitignore',
             'session_handoff.md', 'evals', 'scripts', 'tests', 'docs', 'input']:
    copy(name)
for name in ['README.md', 'config.json', 'run.py', 'presence-review.md', 'cases']:
    copy('calibration/grok/' + name)
for path in (ROOT / 'calibration/grok/cases').glob('*/case.json'):
    case = json.loads(path.read_text())
    current = case['separate_action_calibration']['results_directory']
    copy(current)

# Historical attempts remain in their original directories for audit; only the
# explicitly named consolidated reports/views are the main analysis set.
copy('logs/clinical-consistency')
copy('reports/clinical-consistency')
groups = ['study-v3-trial-1-consolidated', 'study-v3-trial-2',
          'study-v3-trial-3-completed', 'study-v3-trial-4-cost']
for group in groups:
    copy('views/' + group)
copy('outputs/three-trial-excel-20261108/Consolidated_Trials_1_2_3.xlsx')
paper = 'Assessing Semantic Data Quality of Interoperable Clinical Entities Using Artificial Intelligence copy.pdf'
copy(paper)

transcripts = STAGE / 'transcripts'
transcripts.mkdir()
index = ['# Main-study transcript index', '',
         'All 90 selected main-study outcomes are included. Trial 4 is excluded from this index.', '',
         '| Trial | Task | Model | Resource | Dimension | Evidence | Explanation grade | Transcript |',
         '|---|---|---|---:|---:|---:|---|---|']
portable = []
for trial, group in enumerate(groups[:3], 1):
    rows = json.loads((ROOT / 'reports/clinical-consistency' / group / 'trials.json').read_text())
    assert len(rows) == 30
    for row in rows:
        source = Path(row['log'])
        log = read_eval_log(str(source))
        sample = log.samples[0]
        assert not sample.error and sample.metadata['study_trial'] == trial
        name = f"trial-{trial}_{row['task_id']}_{row['model'].split('/')[-1]}.md"
        body = [f"# Trial {trial}: {row['task_id']} / {row['model']}", '',
                'Selected consolidated outcome. Model response below is verbatim.', '',
                '## Independent scores', '', '```json', json.dumps(row['scores'], indent=2), '```', '',
                '## Model response', '', '```json', sample.output.completion, '```', '',
                '## Judge rationale', '', row['judge_rationale'], '',
                '## Source', '', f"`{source.relative_to(ROOT)}`", '']
        (transcripts / name).write_text('\n'.join(body))
        scores = row['scores']
        index.append(f"| {trial} | {row['task_id']} | {row['model'].split('/')[-1]} | {scores['resource_identification']} | {scores['dimension_classification']} | {scores['evidence_localization']} | {scores['explanation_correctness']} | [Response]({name}) |")
        portable.append({'trial': trial, 'task_id': row['task_id'], 'model': row['model'],
                         'log': str(source.relative_to(ROOT)),
                         'log_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                         'transcript': 'transcripts/' + name})
(transcripts / 'README.md').write_text('\n'.join(index) + '\n')
(STAGE / 'selected-results-index.json').write_text(json.dumps(portable, indent=2) + '\n')

notes = '''# Submission draft and reproduction

This draft preserves the author's README unchanged. The main analysis is the 90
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

All preceding outcomes must be resolved before later-trial linkage succeeds.
Preserve failed calls and document any recovery. The runtime/cost estimate comes
from Trial 4; it is not a historical billing reconciliation of the main trials.

## Remaining author checks before upload

- Add the public video URL (at most five minutes) and verify access/audio.
- Supply the short written submission description on HackerRank.
- Confirm licences/redistribution permissions and the pre-event contribution timeline.
- Finish author review of README wording and any human action-quality assessment.
- Check the live event Instructions tab for any submission-format updates.

The participant guide specifies a ZIP under 50 MB, code and small supporting
files, and no video file inside the ZIP. This is a local draft, not an upload.
'''
(STAGE / 'SUBMISSION_NOTES.md').write_text(notes)

# Scan exact local credential values without printing them. Also inspect ZIP
# members inside Inspect/XLSX files, where secrets could otherwise be compressed.
from dotenv import dotenv_values
secrets = [str(v).encode() for k, v in dotenv_values(ROOT / '.env').items()
           if v and ('KEY' in k or 'TOKEN' in k or 'SECRET' in k) and len(str(v)) >= 12]
def scan(data, path):
    if any(secret in data for secret in secrets):
        raise ValueError('Credential content detected in ' + path)
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as nested:
            for name in nested.namelist():
                member = nested.read(name)
                if any(secret in member for secret in secrets):
                    raise ValueError('Credential content detected in nested member: ' + path)

manifest = []
for path in sorted(STAGE.rglob('*')):
    if not path.is_file():
        continue
    assert not path.is_symlink()
    assert path.name != '.env' and '.git' not in path.parts and '.venv' not in path.parts
    data = path.read_bytes()
    scan(data, str(path.relative_to(STAGE)))
    manifest.append({'path': str(path.relative_to(STAGE)), 'bytes': len(data),
                     'sha256': hashlib.sha256(data).hexdigest()})
(STAGE / 'PACKAGE_MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
archive = OUT / 'micro1-clinical-consistency-draft.zip'
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for path in sorted(STAGE.rglob('*')):
        if path.is_file():
            z.write(path, path.relative_to(OUT))
assert archive.stat().st_size < 50_000_000
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
print(json.dumps({'archive': str(archive), 'zip_bytes': archive.stat().st_size,
                  'files': len(manifest) + 1, 'main_transcripts': len(portable),
                  'credential_value_scan': 'passed', 'zip_integrity': 'passed'}, indent=2))
