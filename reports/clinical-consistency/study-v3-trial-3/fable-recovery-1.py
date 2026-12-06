"""Resume unresolved Trial 3 pairs with explicit operational deadlines.

Original successful responses are never rerun. Original timeouts/cancellation
remain preserved. Model inputs, output budget and judging rubric are unchanged.
"""
import json,os,sys,time,hashlib
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from dotenv import load_dotenv
from inspect_ai import eval as inspect_eval
from inspect_ai.log import read_eval_log
from inspect_ai.model import get_model,GenerateConfig
from evals.data import TASK_IDS,load_task,verify_inputs
from evals.tasks import make_task
from evals.judge import require_calibrated
from evals.batches import previous_bindings
from scripts.run_evaluation import PANEL
from scripts.report_results import write_report

verify_inputs('v3')
parent='study-v3-trial-3';run=parent+'-fable-recovery-1'
out=Path('reports/clinical-consistency')/run;out.mkdir(parents=True,exist_ok=False)
destination=Path('logs/clinical-consistency')/run
prior=previous_bindings('views/study-v3-trial-2',TASK_IDS,PANEL,3,'v3')
completed={};latest={};original_hashes={}
for path in [p for folder in [parent,parent+'-continuation-1'] for p in (Path('logs/clinical-consistency')/folder).glob('*.eval')]:
 original_hashes[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
 log=read_eval_log(str(path))
 for sample in log.samples or []:
  key=(log.eval.task,log.eval.model)
  if not sample.error and (sample.metadata or {}).get('judge_status') in ['completed','no_explanation']:
   completed[key]=str(path)
  when=(sample.metadata or {}).get('model_attempt_completed_at') or log.stats.completed_at
  if when:latest[key]=when
pending=[(tid,model) for tid in TASK_IDS for model in PANEL if (tid,model) not in completed]
assert len(completed)==25 and len(pending)==5,(len(completed),len(pending))
assert all(model=='anthropic/claude-fable-5-1' for tid,model in pending)
expected=json.loads(Path('reports/clinical-consistency/study-v3-trial-3-review/assessment.json').read_text())['unresolved']
assert set(pending)=={(r['task_id'],r['model']) for r in expected}
plan={'parent':parent,'study_trial':3,'completed_pairs_preserved':completed and [{'task_id':k[0],'model':k[1],'source':v} for k,v in completed.items()],'pending_pairs':[{'task_id':t,'model':m} for t,m in pending],'operational_change':'Explicit attempt_timeout=180 seconds for evaluated models, 60 for judge, plus sample time_limit=300. Earlier timeout=180 alone did not bound a stalled streaming call. No changes to prompts, inputs, output limits or clinical rubrics.','original_hashes':original_hashes}
(out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
load_dotenv(ROOT/'.env',override=False)
if not os.environ.get('GOOGLE_API_KEY') and os.environ.get('GEMINI_API_KEY'):os.environ['GOOGLE_API_KEY']=os.environ['GEMINI_API_KEY']
judge=get_model('openai/grok-4.7',base_url='https://api.x.ai/v1',api_key=os.environ['XAI_API_KEY'],responses_api=True,responses_store=False,config=GenerateConfig(max_retries=0,timeout=60,attempt_timeout=60),memoize=False)
for index,(tid,name) in enumerate(pending,1):
 spec=load_task(tid,'v3');require_calibrated(spec)
 previous=latest.get((tid,name),prior[(tid,name)]['completed_at'])
 while (remaining:=300-(datetime.now(timezone.utc)-datetime.fromisoformat(previous)).total_seconds())>0:
  print('COOLDOWN',tid,name,round(remaining),flush=True);time.sleep(min(remaining,30))
 model=get_model(name,config=GenerateConfig(max_retries=0,timeout=180,attempt_timeout=180),memoize=False)
 task=make_task(tid,trial_gap_seconds=300,prompt_version='v3',previous_completed_at={name:previous})
 task.config.max_retries=0;task.config.timeout=180;task.config.attempt_timeout=180;task.time_limit=300
 metadata={'study_trial':3,'condition':spec.get('input_revision'),'previous_view':'views/study-v3-trial-2','previous_attempt_bindings':{name:prior[(tid,name)]},'continuation_of':parent,'recovery_attempt':2,'explicit_attempt_timeout_seconds':180,'sample_time_limit_seconds':300}
 task.metadata.update(metadata)
 for sample in task.dataset:sample.metadata.update(metadata)
 print('START',index,len(pending),tid,name,flush=True)
 logs=inspect_eval([task],model=[model],model_roles={'grader':judge},epochs=1,log_dir=str(destination),display='none',retry_on_error=0,fail_on_error=False,max_samples=1,max_tasks=1,metadata={'run_group':run,**metadata})
 sample=logs[0].samples[0]
 print('DONE',tid,name,'error',bool(sample.error),'judge',sample.metadata.get('judge_status'),flush=True)
 write_report(destination,out)
 if sample.error and 'credit balance is too low' in sample.error.message:
  print('CREDIT_ERROR_STOP: top-up not reflected for this API account; no further requests sent.',flush=True)
  break
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in original_hashes.items())
print('RECOVERY_FINISHED',flush=True)
