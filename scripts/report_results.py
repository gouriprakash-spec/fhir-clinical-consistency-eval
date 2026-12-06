"""Export original Inspect trials without hiding missing explanations or errors."""
import argparse
import json
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from collections import Counter,defaultdict
from inspect_ai.log import read_eval_log
from evals.ratings import display_rating, rating_score, rating_display
from evals.action_text import action_text
NAMES=['resource_identification','dimension_classification','evidence_localization','format_compliance','explanation_correctness']

def write_report(log_dir,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True);rows=[]
    for path in sorted(Path(log_dir).glob('*.eval')):
        log=read_eval_log(str(path))
        for sample in log.samples or []:
            meta=sample.metadata or {};scores=sample.scores or {}
            def value(name):
                v=scores[name].value if name in scores else None
                if name=='explanation_correctness':return display_rating(v)
                return None if isinstance(v,float) and not math.isfinite(v) else v
            row={'log':str(path.resolve()),'status':'error' if sample.error else log.status,'task_id':meta.get('task_id',log.eval.task),'case_id':meta.get('case_id'),'format':meta.get('format'),'model':log.eval.model,'returned_model':sample.output.model if sample.output else None,'trial':meta.get('study_trial',sample.epoch),'explanation':meta.get('target_explanation_text','[Review note: Explanation unavailable]'),'judge_rationale':meta.get('judge_rationale',''),'judge_status':meta.get('judge_status','unassessed'),'scores':{n:value(n) for n in NAMES},'score_reasons':{n:scores[n].reason if n in scores else None for n in NAMES}}
            row['prompt_version']=meta.get('prompt_version','Not recorded')
            row['condition']=meta.get('condition')
            row['revised_from']=meta.get('revised_from')
            row['study_trial']=meta.get('study_trial',sample.epoch)
            row['prompt_sha256']=meta.get('prompt_sha256')
            row['source_explanation_correctness']=scores['explanation_correctness'].value if 'explanation_correctness' in scores else None
            row['explanation_score']=rating_score(row['scores']['explanation_correctness'])
            presence=scores.get('corrective_action_recommended')
            pv=presence.value if presence is not None else None
            row['corrective_action_recommended']=int(pv) if type(pv) in [int,float] and pv in [0,1] else None
            row['corrective_action_evidence']=(presence.metadata or {}).get('corrective_action_evidence','') if presence is not None else ''
            row['corrective_action_status']=meta.get('corrective_action_status','not_assessed')
            row['corrective_action_text'],row['corrective_action_text_source']=action_text(meta,scores)
            row['recommended_action']=meta.get('target_recommended_action_text')
            row['trial_timing']={key:meta.get(key) for key in ['trial_gap_seconds','trial_wait_seconds','since_previous_model_completion_seconds','model_attempt_started_at','model_attempt_completed_at']}
            rows.append(row)
    rows.sort(key=lambda r:(r['task_id'],r['model'],r['trial']))
    (output/'trials.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
    def escape(x):return str(x).replace('|','\\|').replace('\r','').replace('\n','<br>')
    lines=['# Per-trial Inspect results','','Offline mock models are labeled mockllm; they are harness checks, not model-performance results.','Legacy insufficient-explanation ratings use the current display label; trials.json preserves the original value as source_explanation_correctness.','','| Task | Format | Model | Trial | Status | Resource | Dimension | Evidence | Format compliance | Explanation correctness | Corrective action recommended | Corrective Action Text | Explanation Text | Judge Rationale | Source log |','|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        action={1:'Yes (1)',0:'No (0)',None:'Not assessed'}[r['corrective_action_recommended']]
        text=r['corrective_action_text'] or ('No action provided' if r['corrective_action_text_source'] in {'recommended_action','no_action'} else 'Not assessed')
        values=[r['task_id'],r['format'],r['model'],r['trial'],r['status']]+[rating_display(r['scores'][n]) if n=='explanation_correctness' and r['scores'][n] is not None else r['scores'][n] if r['scores'][n] is not None else 'Not assessed' for n in NAMES]+[action,text,r['explanation'],r['judge_rationale'],'[log]('+r['log']+')']
        lines.append('| '+' | '.join(escape(v) for v in values)+' |')
    (output/'trials.md').write_text('\n'.join(lines)+'\n')
    groups=defaultdict(list)
    for r in rows:groups[(r['task_id'],r['model'])].append(r)
    aggregates=[]
    for (task,model),group in sorted(groups.items()):
        d={'task_id':task,'model':model,'attempts':len(group),'criteria':{}}
        for name in NAMES[:-1]:
            values=[r['scores'][name] for r in group if type(r['scores'][name]) in [int,float]]
            d['criteria'][name]={'assessed':len(values),'passes':sum(v==1 for v in values),'rate':sum(values)/len(values) if values else None}
        d['explanation_categories']=dict(Counter(r['scores']['explanation_correctness'] or 'Unassessed' for r in group))
        d['explanation_score_counts']={str(points):sum(r['explanation_score']==points for r in group) for points in [5,4,3,2,1]}
        d['explanation_unscored']=sum(r['explanation_score'] is None for r in group)
        present=[r['corrective_action_recommended'] for r in group if r['corrective_action_recommended'] is not None]
        d['corrective_action_presence']={'assessed':len(present),'yes':sum(present),'no':len(present)-sum(present),'unassessed':len(group)-len(present),'rate':sum(present)/len(present) if present else None}
        aggregates.append(d)
    (output/'summary.json').write_text(json.dumps(aggregates,indent=2)+'\n')
    print('Per-trial report:',output/'trials.md')
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('log_dir',type=Path);p.add_argument('output',type=Path);a=p.parse_args();write_report(a.log_dir,a.output)
