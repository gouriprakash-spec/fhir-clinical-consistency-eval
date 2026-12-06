"""Label-blind, full-source Grok calibration. --preview never reads credentials."""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
from evals.judge import build_judge_request, parse_verdict, calibration_task, HARNESS_VERSION, JudgeContextError, separate_action, harness_version, calibration_key, example_filename
from evals.ratings import JUDGE_RATINGS, NO_EXPLANATION, RATING_SCORES, rating_score
LABELS = set(JUDGE_RATINGS)

def messages(task, row):
    return (build_judge_request(task,row['explanation'],row.get('recommended_action','')) if separate_action(task) else build_judge_request(task,row['explanation']))['messages']

def parse(raw, explanation=None, recommended_action=None):
    return parse_verdict(raw,explanation,recommended_action)

def key():
    values = {}
    for line in (ROOT.parents[1] / '.env').read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            k, v = line.split('=', 1)
            values[k.strip().removeprefix('export ')] = v.strip().strip('\"').strip("'")
    token = os.environ.get('XAI_API_KEY') or values.get('XAI_API_KEY')
    if not token:
        raise SystemExit('XAI_API_KEY is missing.')
    return token

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--case', required=True, choices=['ratio_unit', 'reversed_ratio', 'triglyceride_specimen', 'ldl_mass_molar', 'ldl_sampson'])
    p.add_argument('--format', required=True, choices=['json', 'xml'], dest='source_format')
    p.add_argument('--split', choices=['development', 'held_out'], default='development')
    p.add_argument('--trials', type=int, default=3)
    p.add_argument('--prompt-version',choices=['v1','v2','v3'])
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path, help='Execute calibration into a fresh results file')
    mode.add_argument('--preview', type=Path, help='Write credential-free requests without API calls')
    a = p.parse_args()
    if a.trials < 1: p.error('trials must be positive')
    target = a.preview or a.output
    if target.exists() or (a.output and a.output.with_suffix('.summary.json').exists()):
        p.error('output already exists; use a fresh filename')
    case_dir = ROOT / 'cases' / a.case
    case_meta = json.loads((case_dir / 'case.json').read_text())
    task = calibration_task(a.case, a.source_format,a.prompt_version)
    separate=separate_action(task)
    version=harness_version(task)
    source = case_dir / example_filename(task)
    if not source.exists():p.error('Prepare and review '+source.name+' for the selected prompt version before calibration')
    examples = json.loads(source.read_text())['examples']
    model = json.loads((ROOT / 'config.json').read_text())['model']
    selected = [row for row in examples if row['split'] == a.split]
    if not selected: p.error('No examples in selected split')
    for row in selected:
        if separate and not isinstance(row.get('recommended_action'),str):p.error('V3 example requires a string recommended_action: '+row['id'])
        action_text=row['recommended_action'] if separate else row['explanation']
        presence=row.get('expected_corrective_action_recommended')
        evidence=row.get('expected_corrective_action_evidence','')
        if type(presence) is not bool or not isinstance(evidence,str) or (presence and (not evidence.strip() or evidence not in action_text)) or (not presence and evidence!=''):
            p.error('Example needs a valid reviewed/draft presence label and literal evidence: '+row['id'])
    requests = []
    for row in selected:
        if not row['explanation'].strip() and not (separate and row['recommended_action'].strip()): continue
        try: built = build_judge_request(task,row['explanation'],row['recommended_action']) if separate else build_judge_request(task,row['explanation'])
        except JudgeContextError as exc: p.error(str(exc))
        payload = {'model': model, 'input': built['messages'], 'reasoning': {'effort': 'low'}, 'max_output_tokens': 2048, 'store': False}
        requests.append({'example_id': row['id'], 'request': payload, 'provenance': built['metadata']})
    if a.preview:
        target.parent.mkdir(parents=True, exist_ok=True)
        preview = {'judge_harness_version': version, 'score_mapping':RATING_SCORES, 'task_id': task['task_id'], 'destination': 'https://api.x.ai/v1/responses', 'split': a.split, 'trials_per_example': a.trials, 'planned_llm_calls': len(requests) * a.trials, 'local_no_explanation': [r['id'] for r in selected if not r['explanation'].strip()], 'requests': requests}
        with target.open('x') as out: json.dump(preview, out, indent=2)
        print('Credential-free calibration preview:', target)
        return
    # Old excerpt calibration does not approve the new full-source payload/materials.
    if case_meta.get('status') == 'draft_pending_user_review' or case_meta.get(calibration_key(task), {}).get('status', 'pending_review') not in {'reviewed_pending_calibration', 'calibrated'}:
        p.error('Full-source case materials and export scope need review; no API calls made')
    token = key()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    results = []
    by_id = {r['example_id']: r for r in requests}
    with a.output.open('x') as out:
        for row in selected:
            for trial in range(a.trials):
                start = time.monotonic()
                r = {'case_id': a.case, 'task_id': task['task_id'], 'source_format': a.source_format, 'id': row['id'], 'trial': trial + 1, 'expected': row['expected'], 'requested_model': model, 'started_utc': datetime.now(timezone.utc).isoformat(), 'judge_harness_version': version, 'dataset_hash': hashlib.sha256(source.read_bytes()).hexdigest(), 'runner_hash': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
                if not row['explanation'].strip() and not (separate and row['recommended_action'].strip()):
                    r.update(rating=NO_EXPLANATION, method='deterministic_missing',corrective_action_recommended=False,corrective_action_evidence='')
                else:
                    prepared = by_id[row['id']]
                    r.update(prepared['provenance'])
                    r['request'] = prepared['request']
                    r['method'] = 'llm'
                    req = urllib.request.Request('https://api.x.ai/v1/responses', data=json.dumps(r['request']).encode(), headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
                    try:
                        with urllib.request.urlopen(req, timeout=60) as response: body = json.load(response)
                    except urllib.error.HTTPError as exc:
                        r['error'] = 'http_' + str(exc.code)
                    except (urllib.error.URLError, TimeoutError):
                        r['error'] = 'network_or_timeout'
                    else:
                        r.update(returned_model=body.get('model'), response_id=body.get('id'), usage=body.get('usage'), status=body.get('status'))
                        text = ''.join(c.get('text', '') for item in body.get('output', []) if item.get('type') == 'message' for c in item.get('content', []) if c.get('type') == 'output_text')
                        r['raw'] = text
                        try: r.update(parse(text,row['explanation'],row['recommended_action'] if separate else None))
                        except (ValueError, TypeError): r['error'] = 'invalid_output'
                if separate and not row['explanation'].strip():
                    r['judge_rating']=r.get('rating');r['rating']=NO_EXPLANATION
                if separate and not row['recommended_action'].strip():
                    r.update(corrective_action_recommended=False,corrective_action_evidence='')
                    r.pop('corrective_action_error',None)
                r['seconds'] = time.monotonic() - start
                r['score']=rating_score(r.get('rating'))
                r['expected_score']=rating_score(r['expected'])
                presence=r.get('corrective_action_recommended')
                r['corrective_action_score']=int(presence) if type(presence) is bool else None
                r['expected_corrective_action_recommended']=row.get('expected_corrective_action_recommended')
                r['presence_matches_reference']=(presence==row['expected_corrective_action_recommended']) if type(presence) is bool and type(row.get('expected_corrective_action_recommended')) is bool else None
                r['matches_reference'] = r.get('rating') == row['expected']
                out.write(json.dumps(r) + '\n'); out.flush(); results.append(r)
                print(row['id'], trial + 1, r.get('rating', r.get('error')), flush=True)
                if r.get('error', '').startswith(('http_', 'network_')):
                    raise SystemExit('API call failed; stopped without retries. Status recorded in output.')
    llm = [r for r in results if r['method'] == 'llm']
    summary = {'judge_harness_version': version, 'source_format': a.source_format, 'input_sha256': task['input_sha256'], 'attempts': len(results), 'llm_attempts': len(llm), 'matching_labels': sum(r['matches_reference'] for r in llm), 'grader_errors': sum('error' in r for r in llm), 'confusion': {}, 'repeat_agreement': {}}
    summary['score_counts']={str(points):sum(r.get('score')==points for r in results) for points in [5,4,3,2,1]}
    summary['unscored_attempts']=sum(r.get('score') is None for r in results)
    summary['corrective_action_presence']={'assessed':sum(type(r.get('corrective_action_recommended')) is bool for r in results),'yes':sum(r.get('corrective_action_score')==1 for r in results),'no':sum(r.get('corrective_action_score')==0 for r in results),'unassessed':sum(r.get('corrective_action_score') is None for r in results),'matches_reference':sum(r.get('presence_matches_reference') is True for r in results),'errors':sum('corrective_action_error' in r for r in results)}
    for r in llm:
        k = r['expected'] + ' -> ' + r.get('rating', 'GRADER_ERROR')
        summary['confusion'][k] = summary['confusion'].get(k, 0) + 1
    for i in {r['id'] for r in results}:
        sample = [r for r in results if r['id'] == i]
        summary['repeat_agreement'][i] = (len({r.get('rating', 'GRADER_ERROR') for r in sample}) == 1) if len(sample) > 1 else None
    a.output.with_suffix('.summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))
if __name__ == '__main__': main()
