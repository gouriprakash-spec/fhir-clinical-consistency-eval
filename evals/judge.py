"""Shared, source-grounded Grok request contract; no provider or key access."""
import hashlib
import json
from .data import ROOT, TASK_IDS, load_task
from .ratings import JUDGE_RATINGS

HARNESS_VERSION = 'full_source_presence_v2'
SEPARATE_ACTION_VERSION = 'full_source_separate_action_v3'
# Local transport guard, not a claim about a model's token/context capacity.
MAX_REQUEST_BYTES = 2_000_000

class JudgeContextError(ValueError):
    """A full, verified judge context could not be constructed."""

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def separate_action(task):return bool(task and task.get('prompt_version')=='v3')
def harness_version(task):return SEPARATE_ACTION_VERSION if separate_action(task) else HARNESS_VERSION
def calibration_key(task):return 'separate_action_calibration' if separate_action(task) else 'full_source_calibration'
def example_filename(task):return 'examples_v3.json' if separate_action(task) else 'examples.json'

def instructions(task=None):
    text=(ROOT / 'evals/judge_instructions.txt').read_text()
    if separate_action(task):text+='\n\n'+(ROOT/'evals/judge_separate_action_instructions.txt').read_text()
    return text

def parse_verdict(raw, explanation=None, recommended_action=None):
    """Validate explanation and presence independently; never turn an error into No."""
    data=json.loads(raw)
    fields={'rating','rationale','corrective_action_recommended','corrective_action_evidence'}
    if (not isinstance(data,dict) or not set(data)<=fields or
            data.get('rating') not in JUDGE_RATINGS or
            not isinstance(data.get('rationale'),str) or not data['rationale'].strip()):
        raise ValueError('Invalid explanation verdict schema')
    presence=data.get('corrective_action_recommended')
    evidence=data.get('corrective_action_evidence')
    candidate=recommended_action if recommended_action is not None else explanation
    valid=(type(presence) is bool and isinstance(evidence,str) and
           ((presence and bool(evidence.strip()) and isinstance(candidate,str) and evidence in candidate) or
            (presence is False and evidence=='')))
    if not valid:
        data.update(corrective_action_recommended=None,corrective_action_evidence='',corrective_action_error='Missing or invalid presence verdict/evidence')
    return data

def build_judge_request(task, explanation, recommended_action=None):
    """Return common messages, parsed payload and immutable-content provenance."""
    source = task.get('input_text')
    if not isinstance(source, str) or not source:
        raise JudgeContextError('Complete source record is missing')
    if task.get('format') not in {'json', 'xml'}:
        raise JudgeContextError('Unsupported source format')
    if digest(source.encode('utf-8')) != task.get('input_sha256'):
        raise JudgeContextError('Source hash mismatch')
    for field in ['reference', 'rubric']:
        text = task.get(field + '_text')
        if not isinstance(text, str) or not text or digest(text.encode()) != task.get(field + '_sha256'):
            raise JudgeContextError(field + ' hash mismatch')
    try:
        if json.loads(task['reference_text']) != task.get('reference_data'):
            raise JudgeContextError('Reference object differs from reviewed text')
    except (ValueError, TypeError) as exc:
        raise JudgeContextError('Invalid reviewed reference') from exc
    separate=separate_action(task)
    if separate and not isinstance(recommended_action,str):
        raise JudgeContextError('Separate recommended_action must be a string')
    if not isinstance(explanation, str) or (not explanation.strip() and not (separate and recommended_action.strip())):
        raise JudgeContextError('No assessable candidate explanation')
    grounding = instructions(task)
    payload = {'source_format': task['format'], 'source_record': source,
               'reference': task['reference_data'], 'candidate_explanation': explanation}
    system=instructions()+'\n\nCASE RUBRIC\n'+task['rubric_text']
    if separate:
        payload['candidate_recommended_action']=recommended_action
        system+='\n\n'+(ROOT/'evals/judge_separate_action_instructions.txt').read_text()
    messages = [{'role': 'system', 'content': system},
                {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}]
    encoded = json.dumps(messages, ensure_ascii=False, sort_keys=True).encode()
    if len(encoded) > MAX_REQUEST_BYTES:
        raise JudgeContextError('Judge request exceeds local size limit; no truncation permitted')
    metadata = {'judge_harness_version': harness_version(task), 'judge_source_format': task['format'],
                'input_sha256': task['input_sha256'], 'reference_sha256': task['reference_sha256'],
                'rubric_sha256': task['rubric_sha256'], 'judge_instructions_sha256': digest(grounding.encode()),
                'judge_request_sha256': digest(encoded), 'judge_request_bytes': len(encoded)}
    return {'messages': messages, 'payload': payload, 'metadata': metadata}

def calibration_task(case_id, source_format, prompt_version=None):
    if source_format not in {'json', 'xml'}:
        raise ValueError('Select json or xml explicitly')
    matches = [tid for tid in TASK_IDS if tid.endswith('_' + case_id + '_' + source_format)]
    if len(matches) != 1:
        raise ValueError('Unknown calibration case/format binding')
    return load_task(matches[0],prompt_version)

def require_calibrated(task):
    """Main execution needs reviewed calibration of the actual current contract."""
    case = json.loads((ROOT / 'calibration/grok/cases' / task['case_id'] / 'case.json').read_text())
    status = case.get(calibration_key(task), {})
    pending='Full-source judge calibration pending for '+task['task_id']+' ('+task.get('prompt_version','legacy')+')'
    if status.get('status')!='calibrated':raise ValueError(pending)
    examples=ROOT/'calibration/grok/cases'/task['case_id']/example_filename(task)
    if not examples.exists():raise ValueError(pending)
    expected = {'version': harness_version(task), 'status': 'calibrated',
                'reference_sha256': task['reference_sha256'], 'rubric_sha256': task['rubric_sha256'],
                'judge_instructions_sha256': digest(instructions(task).encode()),
                'examples_sha256': digest(examples.read_bytes())}
    if (any(status.get(k) != v for k, v in expected.items()) or task['format'] not in status.get('formats', [])
            or status.get('input_sha256_by_format', {}).get(task['format']) != task['input_sha256']):
        raise ValueError(pending)
