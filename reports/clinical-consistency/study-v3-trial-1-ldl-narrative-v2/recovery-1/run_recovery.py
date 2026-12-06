"""Explicit, separately recorded recovery; never regenerate Astra's response."""
import json, os, sys, time, hashlib, urllib.request
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from dotenv import load_dotenv
from inspect_ai.log import read_eval_log
from inspect_ai.model import get_model, GenerateConfig
from inspect_ai import eval as inspect_eval
from evals.data import load_task
from evals.tasks import make_task
from evals.judge import require_calibrated,build_judge_request,parse_verdict
from scripts.report_results import write_report

parent='study-v3-trial-1-ldl-narrative-v2'
out=Path(__file__).parent
logs=[read_eval_log(str(p)) for p in (ROOT/'logs/clinical-consistency'/parent).glob('*.eval')]
astra=next(l for l in logs if l.eval.task=='T10_ldl_sampson_xml' and l.eval.model=='openai/gpt-6-astra')
fable=next(l for l in logs if l.eval.task=='T10_ldl_sampson_xml' and l.eval.model=='anthropic/claude-fable-5-1')
assert astra.samples[0].metadata['judge_status']=='error' and fable.samples[0].error
task=load_task('T10_ldl_sampson_xml','v3');require_calibrated(task)
load_dotenv(ROOT/'.env',override=False)
s=astra.samples[0];m=s.metadata
built=build_judge_request(task,m['target_explanation_text'],m['target_recommended_action_text'])
assert built['messages']==s.scores['explanation_correctness'].metadata['judge_messages']
payload={'model':'grok-4.7','input':built['messages'],'reasoning':{'effort':'low'},'max_output_tokens':2048,'store':False}
record={'recovery_kind':'judge_only','parent_run':parent,'task_id':task['task_id'],'model':astra.eval.model,'started_at_utc':datetime.now(timezone.utc).isoformat(),'candidate_response_sha256':hashlib.sha256(s.output.completion.encode()).hexdigest(),'request':payload,**built['metadata']}
try:
 request=urllib.request.Request('https://api.x.ai/v1/responses',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+os.environ['XAI_API_KEY'],'Content-Type':'application/json'})
 with urllib.request.urlopen(request,timeout=60) as response:body=json.load(response)
 raw=''.join(c.get('text','') for item in body.get('output',[]) if item.get('type')=='message' for c in item.get('content',[]) if c.get('type')=='output_text')
 record.update(raw=raw,returned_model=body.get('model'),response_id=body.get('id'),usage=body.get('usage'))
 record.update(parse_verdict(raw,m['target_explanation_text'],m['target_recommended_action_text']))
 if record.get('corrective_action_error'):raise ValueError('Invalid action-presence schema')
except Exception as exc:
 record['error_type']=type(exc).__name__
with (out/'astra-xml-judge.json').open('x') as f:json.dump(record,f,indent=2)
print('Astra grading recovery:',record.get('error_type',record.get('rating')),flush=True)

finished=datetime.fromisoformat(fable.samples[0].metadata['model_attempt_completed_at'])
while (remaining:=300-(datetime.now(timezone.utc)-finished).total_seconds())>0:
 print('Waiting for prior failed Fable attempt cooldown:',round(remaining),'seconds',flush=True)
 time.sleep(min(remaining,30))
judge=get_model('openai/grok-4.7',base_url='https://api.x.ai/v1',api_key=os.environ['XAI_API_KEY'],responses_api=True,responses_store=False,config=GenerateConfig(max_retries=0,timeout=60),memoize=False)
model=get_model('anthropic/claude-fable-5-1',config=GenerateConfig(max_retries=0,timeout=180),memoize=False)
t=make_task(task['task_id'],trial_gap_seconds=300,prompt_version='v3')
provenance={'study_trial':1,'condition':'ldl-narrative-v2','revised_from':'study-v3-trial-1','recovery_of':parent,'recovery_kind':'model_attempt'}
t.metadata.update(provenance)
for sample in t.dataset:sample.metadata.update(provenance)
run='study-v3-trial-1-ldl-narrative-v2-fable-xml-recovery-1';destination=ROOT/'logs/clinical-consistency'/run
if destination.exists():raise SystemExit('Fresh recovery directory required')
result=inspect_eval([t],model=[model],model_roles={'grader':judge},epochs=1,log_dir=str(destination),display='none',retry_on_error=0,fail_on_error=False,max_samples=1,max_tasks=1,metadata={'run_group':run,**provenance})
write_report(destination,ROOT/'reports/clinical-consistency'/run)
sample=result[0].samples[0]
print('Fable XML sample error:',bool(sample.error),'judge:',sample.metadata.get('judge_status'),flush=True)
