"""Bind a separately authorized trial to its reviewed preceding outcomes."""
import hashlib
from datetime import datetime
from pathlib import Path
from inspect_ai.log import read_eval_log
from evals.data import ROOT,load_task

BINDINGS=['input_sha256','prompt_sha256','reference_sha256','rubric_sha256','effective_prompt_sha256']

def validate_prior_binding(current,prior,trial):
    if prior.get('study_trial')!=trial-1:raise ValueError('Previous sample has the wrong study trial')
    for key in BINDINGS:
        if not current.get(key) or prior.get(key)!=current[key]:raise ValueError('Previous condition differs: '+key)
    completed=datetime.fromisoformat(prior.get('model_attempt_completed_at',''))
    if completed.tzinfo is None:raise ValueError('Previous completion time must include timezone')

def previous_bindings(view,task_ids,panel,trial,prompt_version=None):
    path=(ROOT/view).resolve()
    if not path.is_relative_to((ROOT/'views').resolve()):raise ValueError('Previous review must be under views/')
    result={}
    for file in path.glob('*.eval'):
        log=read_eval_log(str(file))
        if len(log.samples or [])!=1:raise ValueError('Previous view needs one sample per row')
        sample=log.samples[0];meta=sample.metadata or {};key=(meta.get('task_id'),log.eval.model)
        if key in result:raise ValueError('Duplicate previous task/model')
        if sample.error or meta.get('judge_status') not in ['completed','no_explanation']:raise ValueError('Previous outcome is unresolved')
        validate_prior_binding(load_task(key[0],prompt_version),meta,trial)
        source=(log.eval.metadata or {}).get('viewer_source_log');digest=(log.eval.metadata or {}).get('viewer_source_sha256')
        if not source or hashlib.sha256(Path(source).read_bytes()).hexdigest()!=digest:raise ValueError('Previous review source hash changed')
        result[key]={'completed_at':meta['model_attempt_completed_at'],'previous_view_log':str(file),'previous_view_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'input_sha256':meta['input_sha256']}
    if set(result)!={(tid,model) for tid in task_ids for model in panel}:raise ValueError('Previous review must contain exactly thirty expected task/model outcomes')
    return result
