"""Plan by default. --offline uses mocks; --live is the only provider-call mode."""
import argparse
import json
import os
import sys
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evals.data import ROOT,TASK_IDS,load_task,verify_inputs
from evals.judge import build_judge_request, require_calibrated, HARNESS_VERSION, harness_version, separate_action
from evals.config import TRIALS,TRIAL_GAP_SECONDS
PANEL=['anthropic/claude-fable-5-1','google/gemini-4-argon','openai/gpt-6-astra']

def batch_counts(logs):
    samples=[sample for log in logs for sample in log.samples or []]
    return {'logs':len(logs),'samples':len(samples),'successful_logs':sum(log.status=='success' for log in logs),
            'sample_errors':sum(sample.error is not None for sample in samples),
            'successful_samples':sum(sample.error is None for sample in samples)}

def select_tasks(pilot=False,trial=None,case=None,previous_view=None):
    if case is not None:
        if case!='ldl_sampson' or trial!=1 or pilot:
            raise ValueError('The revised-case selector supports only LDL with explicit --trial 1')
        return [tid for tid in TASK_IDS if load_task(tid)['case_id']==case],1
    if trial is not None:
        if pilot:raise ValueError('Choose a pilot or a main trial, not both')
        if trial not in [1,2,3,4] or (trial>1 and not previous_view):raise ValueError('Later trials require an explicit previous review view')
        return list(TASK_IDS),1
    return (TASK_IDS[:2],1) if pilot else (list(TASK_IDS),TRIALS)

def mock_answer(messages,*args,prompt_version=None):
    from inspect_ai.model import ModelOutput
    text=messages[-1].text
    # Match the actual request, so legacy offline checks keep their own schema
    # even after a newer prompt becomes the default.
    versions=[prompt_version] if prompt_version else [None,'v1','v2','v3']
    t=next(task for version in versions for tid in TASK_IDS
           if (task:=load_task(tid,version)) and text==task['prompt_text']+task['input_text'])
    finding={'resource_id':t['resource_id'],'dimension':t['dimension'],'certainty':'supported','explanation':t['reference_explanation'],'evidence':t['required_evidence']}
    if separate_action(t):finding['recommended_action']=''
    return ModelOutput.from_content('mock-reference',json.dumps({'findings':[finding]}))

def evaluation_preview(task_ids,trials,pilot=False,prompt_version=None):
    preview={'scope':'pilot' if pilot else 'full','prompt_version':load_task(task_ids[0],prompt_version)['prompt_version'],'judge_harness_version':harness_version(load_task(task_ids[0],prompt_version)),'trial_gap_seconds':TRIAL_GAP_SECONDS,'gap_reference':'previous model attempt completion for the same task/model','max_samples':1,'evaluated_requests':[],'judge_requests':[]}
    for tid in task_ids:
        t=load_task(tid,prompt_version)
        for model in PANEL:
            preview['evaluated_requests'].append({'task_id_for_review':tid,'prompt_version':t['prompt_version'],'model':model,'messages':[{'role':'user','content':t['task_prompt_text']+t['input_text']}],'max_tokens':16000,'trials':trials,'trial_gap_seconds':TRIAL_GAP_SECONDS,'cache':False})
        candidate='Selected from the matched target finding after model completion; this is a preview placeholder.'
        built=build_judge_request(t,candidate,'Selected from recommended_action after completion; preview placeholder.') if separate_action(t) else build_judge_request(t,candidate)
        preview['judge_requests'].append({'task_id_for_review':tid,'model':'grok-4.7','destination':'https://api.x.ai/v1/responses','messages':built['messages'],'provenance':built['metadata'],'max_tokens':2048,'reasoning_effort':'low','calls_per_matching_explanation':1})
    return preview

def main():
    p=argparse.ArgumentParser();mode=p.add_mutually_exclusive_group();mode.add_argument('--offline',action='store_true');mode.add_argument('--live',action='store_true');p.add_argument('--run-id');p.add_argument('--pilot',action='store_true');p.add_argument('--preview',type=Path);p.add_argument('--prompt-version',choices=['v1','v2','v3']);p.add_argument('--trial',type=int,choices=[1,2,3,4]);p.add_argument('--case',choices=['ldl_sampson']);p.add_argument('--revised-from');p.add_argument('--previous-view');a=p.parse_args()
    # An explicit batch selector prevents an accidental full-study live run.
    # Later batches stay blocked until reviewed prior-run linkage is implemented.
    # Keep select_tasks()'s full-study default for legacy offline checks only.
    verify_inputs(a.prompt_version)
    try:task_ids,trials=select_tasks(a.pilot,a.trial,a.case,a.previous_view)
    except ValueError as exc:p.error(str(exc))
    if a.live and not a.pilot and a.trial is None:p.error('Select --trial explicitly; automatic full-study execution is disabled')
    if bool(a.case)!=bool(a.revised_from):p.error('--case and --revised-from must be supplied together')
    if a.previous_view and (a.trial not in [2,3,4] or a.case or a.pilot):p.error('--previous-view requires a complete later trial')
    from evals.batches import previous_bindings
    try:prior=previous_bindings(a.previous_view,task_ids,PANEL,a.trial,a.prompt_version) if a.previous_view else {}
    except (ValueError,OSError) as exc:p.error(str(exc))
    condition=load_task(task_ids[0],a.prompt_version).get('input_revision') if a.case else None
    if a.case and not condition:p.error('Revised source must have an explicit input_revision')
    print(json.dumps({'tasks':task_ids,'panel':PANEL,'trials_per_task_model':trials,'prompt_version':load_task(task_ids[0],a.prompt_version)['prompt_version'],'planned_attempts':len(task_ids)*len(PANEL)*trials,'study_trial':a.trial,'trial_gap_seconds':TRIAL_GAP_SECONDS,'applied_trial_gap_seconds':0 if a.offline else TRIAL_GAP_SECONDS,'judge':'grok-4.7','mode':'live' if a.live else 'offline' if a.offline else 'plan'},indent=2),flush=True)
    if a.preview:
        preview=evaluation_preview(task_ids,trials,a.pilot,a.prompt_version)
        preview.update(study_trial=a.trial,condition=condition,revised_from=a.revised_from,previous_view=a.previous_view,previous_bindings=[{'task_id':tid,'model':model,**binding} for (tid,model),binding in prior.items()], scope='trial' if a.trial else preview['scope'])
        a.preview.parent.mkdir(parents=True,exist_ok=True)
        with a.preview.open('x') as f:json.dump(preview,f,indent=2)
        print('Credential-free request preview:',a.preview)
        if a.live:p.error('Preview and live execution must be separate commands')
    if not a.live and not a.offline:return
    from inspect_ai import eval as inspect_eval
    from inspect_ai.model import get_model,ModelOutput,GenerateConfig
    from evals.tasks import make_task
    runid=a.run_id or datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    if not runid or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in runid):p.error('run-id must be URL-safe')
    log_dir=ROOT/'logs'/(('clinical-consistency-pilot' if a.pilot else 'clinical-consistency') if a.live else 'offline')/runid
    if log_dir.exists():p.error('Run directory exists; choose a new run ID')
    if a.live and a.case:
        if not a.revised_from or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in a.revised_from):p.error('Invalid parent run ID')
        parent=ROOT/'logs/clinical-consistency'/a.revised_from
        from inspect_ai.log import read_eval_log
        parents={}
        for path in parent.glob('*.eval'):
            log=read_eval_log(str(path))
            if log.eval.task not in task_ids:continue
            for sample in log.samples or []:
                finished=(sample.metadata or {}).get('model_attempt_completed_at')
                if not finished:p.error('Parent attempt lacks completion time')
                if (datetime.now(timezone.utc)-datetime.fromisoformat(finished)).total_seconds()<TRIAL_GAP_SECONDS:p.error('Parent attempt is still inside the five-minute gap; wait before this revised run')
                if (sample.metadata or {}).get('input_sha256')==load_task(log.eval.task,a.prompt_version)['input_sha256']:p.error('Revised run input must differ from its parent')
                parents[(log.eval.task,log.eval.model)]=True
        if set(parents)!={(tid,model) for tid in task_ids for model in PANEL}:p.error('Parent run must contain the six original task/model attempts')
    if a.live:
        for tid in task_ids:
            try: require_calibrated(load_task(tid,a.prompt_version))
            except ValueError as exc: p.error(str(exc))
            case_meta=json.loads((ROOT/'calibration/grok/cases'/load_task(tid,a.prompt_version)['case_id']/'case.json').read_text())
            if case_meta.get('calibration_status')=='needs_revision_after_prompt_change':
                p.error('Judge rubric/calibration needs revision for '+case_meta['case_id']+' before live execution.')
        from dotenv import load_dotenv
        load_dotenv(ROOT/'.env',override=False)
        if not os.environ.get('GOOGLE_API_KEY') and os.environ.get('GEMINI_API_KEY'):os.environ['GOOGLE_API_KEY']=os.environ['GEMINI_API_KEY']
        missing=[k for k in ['ANTHROPIC_API_KEY','GOOGLE_API_KEY','OPENAI_API_KEY','XAI_API_KEY'] if not os.environ.get(k)]
        if missing:p.error('Missing credential variables: '+', '.join(missing))
        # Explicit xAI key and base URL: never send the OpenAI key to xAI.
        judge=get_model('openai/grok-4.7',base_url='https://api.x.ai/v1',api_key=os.environ['XAI_API_KEY'],responses_api=True,responses_store=False,config=GenerateConfig(max_retries=0,timeout=60,attempt_timeout=60),memoize=False)
        models=[get_model(name,config=GenerateConfig(max_retries=0,timeout=180,attempt_timeout=180),memoize=False) for name in PANEL]
    else:
        judge=get_model('mockllm/judge',custom_outputs=lambda *args:ModelOutput.from_content('mock-judge','{"rating":"Correct","rationale":"Offline fixture matches reference.","corrective_action_recommended":false,"corrective_action_evidence":""}'),memoize=False)
        models=[get_model('mockllm/'+name,custom_outputs=lambda messages,*args:mock_answer(messages,*args,prompt_version=a.prompt_version),memoize=False) for name in ['fable','argon','astra']]
    gap=0 if a.offline else TRIAL_GAP_SECONDS
    tasks=[make_task(tid,trial_gap_seconds=gap,prompt_version=a.prompt_version,previous_completed_at={model:prior[(tid,model)]['completed_at'] for model in PANEL} if prior and a.live else None) for tid in task_ids]
    if a.live and a.trial==4:
        for task in tasks:
            task.config.attempt_timeout=180
            task.time_limit=300
            task.metadata.update(explicit_attempt_timeout_seconds=180,sample_time_limit_seconds=300,cost_measurement_trial=True)
    if a.trial is not None:
        for task in tasks:
            binding={model:prior[(task.name,model)] for model in PANEL} if prior else {}
            task_condition=load_task(task.name,a.prompt_version).get('input_revision',condition)
            task.metadata.update(study_trial=a.trial,condition=task_condition,revised_from=a.revised_from,previous_view=a.previous_view,previous_attempt_bindings=binding)
            for sample in task.dataset:sample.metadata.update(study_trial=a.trial,condition=task_condition,revised_from=a.revised_from,previous_view=a.previous_view,previous_attempt_bindings=binding)
    logs=inspect_eval(tasks,model=models,model_roles={'grader':judge},epochs=trials,log_dir=str(log_dir),display='plain',retry_on_error=0,fail_on_error=False,max_samples=1,max_tasks=1,metadata={'study':'clinical-consistency-json-xml-v4','run_group':runid,'offline':a.offline,'pilot':a.pilot,'prompt_version':load_task(task_ids[0],a.prompt_version)['prompt_version'],'trials_per_task_model':trials,'study_trial':a.trial,'condition':condition,'revised_from':a.revised_from,'previous_view':a.previous_view,'continuation_authorized_by_user':bool(a.previous_view),'review_after_batch':True,'configured_trial_gap_seconds':TRIAL_GAP_SECONDS,'applied_trial_gap_seconds':gap})
    summary={'run_group':runid,'offline':a.offline,**batch_counts(logs)}
    print(json.dumps(summary,indent=2))
    expected_logs=len(task_ids)*len(PANEL)
    from scripts.report_results import write_report
    write_report(log_dir,ROOT/'reports'/('offline' if a.offline else 'clinical-consistency-pilot' if a.pilot else 'clinical-consistency')/runid)
    if len(logs)!=expected_logs or summary['samples']!=expected_logs*trials or summary['successful_logs']!=expected_logs or summary['sample_errors']:raise SystemExit('Incomplete evaluation; inspect failures before interpreting results.')
if __name__=='__main__':main()
