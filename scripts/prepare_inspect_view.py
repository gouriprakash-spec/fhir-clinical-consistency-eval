"""Create traceable per-trial viewer copies; never modify source evaluation logs."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inspect_ai.log import read_eval_log, write_eval_log
from evals.ratings import display_rating, rating_score, rating_display
from evals.action_text import action_text

COLUMNS = [
    ('view_status','Execution Status'),('review_status','Review Status'),
    ('input_format','Input Format'),('trial','Trial'),
    ('resource_identification','Resource Identification'),
    ('dimension_classification','Dimension Classification'),
    ('evidence_localization','Evidence Localization'),('format_compliance','Format Compliance'),
    ('explanation_correctness','Explanation Correctness'),
    ('corrective_action_recommended','Corrective action recommended'),
    ('corrective_action_text','Corrective Action Text'),
    ('target_explanation','Explanation Text'),('judge_rationale','Judge Rationale'),
]

def prepare(source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    manifest=[]
    labels=['Ratio/unit mismatch','Reversed cholesterol ratio','Triglyceride specimen mismatch','LDL mass/molar mismatch','Sampson LDL calculation mismatch']
    for path in sorted(source.glob('*.eval')):
        log=read_eval_log(str(path))
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        for index,sample in enumerate(log.samples or []):
            copy=log.model_copy(deep=True)
            meta=sample.metadata or {}
            task=meta.get('task_id',log.eval.task)
            number=int(task[1:3]); fmt=meta.get('format','').upper()
            data={key:(sample.scores[key].value if sample.scores and key in sample.scores else 'Not assessed') for key,_ in COLUMNS}
            raw_rating=data['explanation_correctness']
            data['explanation_rating']=display_rating(raw_rating)
            data['explanation_score']=rating_score(raw_rating)
            data['explanation_correctness']=rating_display(raw_rating)
            value=data.get('corrective_action_recommended')
            points=int(value) if type(value) in [int,float] and value in [0,1] else None
            data['corrective_action_score']=points
            data['corrective_action_recommended']={1:'Yes (1)',0:'No (0)',None:'Not assessed'}[points]
            data['corrective_action_evidence']=meta.get('corrective_action_evidence','')
            text,origin=action_text(meta,sample.scores)
            data['corrective_action_text']=text or ('No action provided' if origin in {'recommended_action','no_action'} else 'Not assessed')
            data['corrective_action_text_source']=origin
            review_state=(log.eval.metadata or {}).get('viewer_review_status','pending_review')
            review_label={'pending_review':'Pending review','user_review_pending':'Pending review','reviewed':'Reviewed','changes_requested':'Changes requested'}.get(review_state,'Not recorded')
            data.update(view_status='Error' if sample.error else 'Execution Completed' if log.status=='success' else log.status.capitalize(),review_status=review_label,input_format=fmt,trial=meta.get('study_trial',sample.epoch),target_explanation=meta.get('target_explanation_text','[Review note: Target explanation unavailable]') or '[Review note: No explanation provided for the target]',judge_rationale=meta.get('judge_rationale','[Review note: Judge rationale unavailable]'))
            copy.samples=[sample.model_copy(deep=True)]
            copy.eval.task_display_name=labels[(number-1)//2]+' — '+fmt
            copy.eval.metadata={**(copy.eval.metadata or {}),'micro1_view':data,'viewer_source_log':str(path.resolve()),'viewer_source_sha256':digest,'viewer_review_status':review_state,'viewer_note':'Per-trial display copy. Execution and human review status are independent; source verdicts are unchanged. Action text provenance: '+origin+'. Older logs show a saved verbatim judge excerpt; their full original explanation is retained.'}
            # Pilot logs each have one sample. Reject grouped logs until aggregate metadata is rebuilt.
            if len(log.samples)!=1: raise ValueError('Grouped logs require rebuilding per-trial results before projection')
            target=destination/path.name
            write_eval_log(copy,str(target))
            manifest.append({'source':str(path.resolve()),'source_sha256':digest,'snapshot':target.name,'trial':meta.get('study_trial',sample.epoch)})
        if not log.samples: raise ValueError(f'Log without samples needs an explicit error row: {path}')
    (destination/'provenance.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('destination',type=Path);a=p.parse_args();print(f'{len(prepare(a.source,a.destination))} trial snapshots prepared')
