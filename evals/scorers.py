"""Independent Inspect scorers; judge role must be explicitly bound."""
import hashlib
import json
import math
import time
from inspect_ai.scorer import Score,SampleScore,scorer,metric,frequency
from inspect_ai.model import get_model,GenerateConfig,ChatMessageSystem,ChatMessageUser
from .data import load_task
from .grading import assess
from .judge import build_judge_request, parse_verdict, JudgeContextError, HARNESS_VERSION, separate_action, harness_version
from .ratings import JUDGE_RATINGS, NO_EXPLANATION, rating_score

RATINGS=list(JUDGE_RATINGS)+[NO_EXPLANATION,'Pending review','Judge error']

@metric(scores='unreduced')
def assessed_mean():
    def calculate(scores: list[SampleScore]):
        values=[getattr(s,'score',s).value for s in scores if isinstance(getattr(s,'score',s).value,(int,float)) and math.isfinite(getattr(s,'score',s).value)]
        return sum(values)/len(values) if values else float('nan')
    return calculate

@metric(scores='unreduced')
def assessed_count():
    def calculate(scores: list[SampleScore]):return sum(isinstance(getattr(s,'score',s).value,(int,float)) and math.isfinite(getattr(s,'score',s).value) for s in scores)
    return calculate

def assessment(state):
    spec=load_task(state.metadata['task_id'],state.metadata.get('prompt_version'))
    return spec,assess(state.output.completion,spec)

def binary(field):
    async def score(state,target):
        spec,result=assessment(state);value=result[field]
        meta={'match_status':result['match_status'],'case_id':spec['case_id'],'format':spec['format']}
        if value is None:return Score.unscored(reason='unassessed_'+result['match_status'],metadata=meta)
        return Score(value=value,explanation='Independent target '+field+' check; '+result['match_status'],metadata=meta)
    return score

@scorer(metrics=[assessed_mean(),assessed_count()])
def format_compliance():return binary('format')
@scorer(metrics=[assessed_mean(),assessed_count()])
def resource_identification():return binary('resource')
@scorer(metrics=[assessed_mean(),assessed_count()])
def dimension_classification():return binary('dimension')
@scorer(metrics=[assessed_mean(),assessed_count()])
def evidence_localization():return binary('evidence')

@scorer(metrics=[frequency(RATINGS,normalize=False)])
def explanation_correctness():
    async def score(state,target):
        spec,result=assessment(state)
        separate=separate_action(spec)
        state.metadata.update(trial=state.epoch,match_status=result['match_status'],judge_model='not_called',judge_harness_version=harness_version(spec),explanation_score=None,corrective_action_recommended=None,corrective_action_evidence='',corrective_action_status='unassessed')
        finding=result['finding'];explanation=finding.get('explanation') if finding else None
        action=finding.get('recommended_action') if finding else ('' if result['match_status']=='absent' else None)
        valid_action=isinstance(action,str)
        if separate:state.metadata['target_recommended_action_text']=action if valid_action else None
        def finish_presence(meta):
            if separate:
                if not valid_action:
                    meta.update(corrective_action_recommended=None,corrective_action_evidence='',corrective_action_status='invalid_action_field',corrective_action_error='recommended_action is missing or is not a string')
                elif not action.strip():
                    meta.update(corrective_action_recommended=False,corrective_action_evidence='',corrective_action_status='local_no_action')
                    meta.pop('corrective_action_error',None)
            state.metadata.update({k:v for k,v in meta.items() if k.startswith('corrective_action_')})
            return meta
        if result['match_status'] in ['unreadable','ambiguous']:
            state.metadata.update(target_explanation_text='[Review note: '+result['match_status']+' target finding]',judge_status='pending_review',judge_rationale='',corrective_action_status='pending_review')
            return Score(value='Pending review',reason=result['match_status'],metadata={'explanation_score':None})
        missing_explanation=not isinstance(explanation,str) or not explanation.strip()
        if missing_explanation and not (separate and valid_action and action.strip()):
            state.metadata.update(target_explanation_text='[Review note: No explanation provided for the target]',judge_status='no_explanation',judge_rationale='',explanation_correctness=NO_EXPLANATION,explanation_score=1)
            meta=finish_presence({'explanation_score':1,'corrective_action_recommended':False,'corrective_action_evidence':'','corrective_action_status':'local_no_explanation'})
            return Score(value=NO_EXPLANATION,explanation='No target explanation; no judge call made.',metadata=meta)
        explanation=explanation if isinstance(explanation,str) else ''
        state.metadata['target_explanation_text']=explanation
        try:
            request=build_judge_request(spec,explanation,action if valid_action else '') if separate else build_judge_request(spec,explanation)
        except JudgeContextError as exc:
            rationale='Judge context error: '+str(exc)
            rating=NO_EXPLANATION if missing_explanation else 'Judge error'
            state.metadata.update(judge_status='context_error',judge_rationale=rationale,explanation_correctness=rating,explanation_score=rating_score(rating))
            meta=finish_presence({'judge_harness_version':harness_version(spec),'error_type':'JudgeContextError','explanation_score':rating_score(rating),'corrective_action_status':'context_error'})
            return Score(value=rating,explanation=rationale,metadata=meta)
        messages=[ChatMessageSystem(content=request['messages'][0]['content']),ChatMessageUser(content=request['messages'][1]['content'])]
        judge=get_model(role='grader',required=True)
        state.metadata['judge_model']=str(judge)
        if not str(judge).startswith('mockllm/') and str(judge)!='openai/grok-4.7':
            raise ValueError('Bind grader to the configured Grok 4.7 endpoint, never the evaluated model.')
        start=time.monotonic();meta={**request['metadata'],'response_sha256':hashlib.sha256(state.output.completion.encode()).hexdigest(),'judge_input':request['payload'],'judge_messages':request['messages']}
        try:
            output=await judge.generate(messages,config=GenerateConfig(max_tokens=2048,reasoning_effort='low',cache=False,max_retries=0,timeout=60),cache=False)
            raw=output.completion;meta.update(raw=raw,returned_model=output.model,usage=output.usage.model_dump() if output.usage else None)
            verdict=parse_verdict(raw,explanation,action if valid_action else '') if separate else parse_verdict(raw,explanation)
            rating=verdict['rating'];rationale=verdict['rationale'];state.metadata['judge_status']='completed'
            meta['judge_rating']=rating
            meta.update({k:v for k,v in verdict.items() if k.startswith('corrective_action_')})
            meta['corrective_action_status']='error' if 'corrective_action_error' in verdict else 'completed'
        except Exception as exc:
            rating='Judge error';rationale='Judge attempt failed: '+type(exc).__name__;state.metadata['judge_status']='error'
            meta.update(error_type=type(exc).__name__,corrective_action_status='judge_error')
        if missing_explanation:rating=NO_EXPLANATION
        meta['seconds']=time.monotonic()-start
        state.metadata['judge_rationale']=rationale
        state.metadata['explanation_correctness']=rating
        state.metadata['explanation_score']=rating_score(rating)
        meta['explanation_score']=rating_score(rating)
        finish_presence(meta)
        return Score(value=rating,explanation=rationale,metadata=meta)
    return score

@scorer(metrics=[assessed_mean(),assessed_count()])
def corrective_action_recommended():
    """Read the preceding scorer's shared judgment; never issue another judge call."""
    async def score(state,target):
        previous=(state.scores or {}).get('explanation_correctness')
        meta=(previous.metadata or {}) if previous is not None else {}
        presence=meta.get('corrective_action_recommended')
        if type(presence) is not bool:
            return Score.unscored(reason='presence_'+state.metadata.get('corrective_action_status','unassessed'),metadata={'corrective_action_status':state.metadata.get('corrective_action_status','unassessed')})
        evidence=meta.get('corrective_action_evidence','')
        return Score(value=int(presence),explanation=evidence if presence else 'No corrective step recommended for the matched target.',metadata={'corrective_action_evidence':evidence,'corrective_action_status':meta.get('corrective_action_status'),'judge_request_sha256':meta.get('judge_request_sha256')})
    return score
