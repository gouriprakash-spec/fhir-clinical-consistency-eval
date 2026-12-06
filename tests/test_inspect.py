import json
import unittest
from inspect_ai import eval as inspect_eval
from inspect_ai.model import get_model,ModelOutput
from evals.data import TASK_IDS,load_task as load_versioned_task

def load_task(task_id):
    return load_versioned_task(task_id,prompt_version='v2')
from evals.tasks import make_task as build_task

def make_task(task_id):
    """Offline fixtures explicitly bypass the live-study cooldown."""
    return build_task(task_id,trial_gap_seconds=0,prompt_version='v2')

class MetricHandling(unittest.TestCase):
    def test_unassessed_values_excluded(self):
        from evals.scorers import assessed_mean,assessed_count
        from inspect_ai.scorer import Score
        values=[Score(value=1),Score(value=0),Score.unscored(reason='unreadable')]
        self.assertEqual(assessed_mean()(values),0.5)
        self.assertEqual(assessed_count()(values),2)

class InspectIntegration(unittest.TestCase):
    def test_ten_tasks_with_mock_grader(self):
        def respond(messages,*args):
            text=messages[-1].text
            t=next(load_task(tid) for tid in TASK_IDS if text.endswith(load_task(tid)['input_text']))
            finding={'resource_id':t['resource_id'],'dimension':t['dimension'],'certainty':'supported','explanation':t['reference_explanation'],'evidence':t['required_evidence']}
            # No private judge rubric is embedded in the evaluated-model message.
            self.assertNotIn('Return only JSON with exactly two string fields',text)
            return ModelOutput.from_content('mock',json.dumps({'findings':[finding]}))
        def judge(messages,*args):
            data=json.loads(messages[-1].text)
            self.assertEqual(set(data),{'source_format','source_record','reference','candidate_explanation'})
            t=next(load_task(tid) for tid in TASK_IDS if load_task(tid)['input_text']==data['source_record'])
            self.assertEqual(data['source_format'],t['format'])
            self.assertEqual(data['reference'],t['reference_data'])
            self.assertIn(t['rubric_text'],messages[0].text)
            return ModelOutput.from_content('mock-judge','{"rating":"Correct","rationale":"Matches the supplied reference.","corrective_action_recommended":false,"corrective_action_evidence":""}')
        model=get_model('mockllm/panel',custom_outputs=respond,memoize=False)
        grader=get_model('mockllm/judge',custom_outputs=judge,memoize=False)
        import tempfile
        with tempfile.TemporaryDirectory(prefix='micro1-offline-') as directory:
            logs=inspect_eval([make_task(tid) for tid in TASK_IDS],model=model,model_roles={'grader':grader},epochs=1,log_dir=directory,display='none')
            # Inspect loads samples lazily; materialize them before removing temporary logs.
            for log in logs:log.samples=list(log.samples)
        self.assertEqual(len(logs),10)
        for log in logs:
            self.assertEqual(log.status,'success')
            self.assertEqual(len(log.samples),1)
            s=log.samples[0]
            self.assertEqual(s.scores['explanation_correctness'].value,'Correct')
            for name in ['format_compliance','resource_identification','dimension_classification','evidence_localization']:
                self.assertEqual(s.scores[name].value,1)
            self.assertTrue(s.metadata['target_explanation_text'])
            self.assertEqual(s.metadata['judge_status'],'completed')
            self.assertEqual(s.metadata['explanation_score'],5)
            self.assertEqual(s.scores['corrective_action_recommended'].value,0)
            self.assertEqual(s.metadata['judge_harness_version'],'full_source_presence_v2')
            meta=s.scores['explanation_correctness'].metadata
            self.assertEqual(meta['input_sha256'],s.metadata['input_sha256'])
            self.assertEqual(meta['judge_input']['source_record'],load_task(s.metadata['task_id'])['input_text'])

    def test_pilot_runs_exactly_six_mock_attempts(self):
        import tempfile
        from scripts.run_evaluation import select_tasks,mock_answer
        ids,trials=select_tasks(True)
        models=[get_model('mockllm/'+n,custom_outputs=mock_answer,memoize=False) for n in ['fable','argon','astra']]
        grader=get_model('mockllm/judge',custom_outputs=lambda *args:ModelOutput.from_content('mock-judge','{"rating":"Correct","rationale":"Matches reference.","corrective_action_recommended":false,"corrective_action_evidence":""}'),memoize=False)
        with tempfile.TemporaryDirectory(prefix='micro1-pilot-') as tmp:
            logs=inspect_eval([make_task(t) for t in ids],model=models,model_roles={'grader':grader},epochs=trials,log_dir=tmp,display='none')
            self.assertEqual(len(logs),6)
            self.assertTrue(all(l.status=='success' and len(l.samples)==1 for l in logs))
            self.assertEqual({l.samples[0].metadata['format'] for l in logs},{'json','xml'})
            for l in logs:
                sample=l.samples[0]
                t=load_task(sample.metadata['task_id'])
                self.assertEqual(sample.input,t['prompt_text']+t['input_text'])
                self.assertEqual(sample.scores['explanation_correctness'].value,'Correct')

    def test_missing_ambiguous_and_judge_error_not_clinical_failure(self):
        import tempfile
        from pathlib import Path
        from scripts.report_results import write_report
        t=load_task(TASK_IDS[0])
        finding={'resource_id':t['resource_id'],'dimension':'representational','certainty':'supported','explanation':'A supplied explanation.','evidence':t['required_evidence']}
        outputs=['{"findings":[]}','invalid JSON',json.dumps({'findings':[finding,finding]}),json.dumps({'findings':[finding]})]
        model=get_model('mockllm/edge-cases',custom_outputs=[ModelOutput.from_content('mock',o) for o in outputs],memoize=False)
        judge=get_model('mockllm/invalid-judge',custom_outputs=[ModelOutput.from_content('mock','invalid verdict')],memoize=False)
        with tempfile.TemporaryDirectory(prefix='micro1-inspect-') as tmp:
            logs=inspect_eval([make_task(TASK_IDS[0])],model=model,model_roles={'grader':judge},epochs=4,log_dir=tmp,display='none')
            self.assertEqual(logs[0].status,'success')
            values=[s.scores['explanation_correctness'].value for s in logs[0].samples]
            self.assertCountEqual(values,['No explanation provided','Pending review','Pending review','Judge error'])
            points=[s.metadata['explanation_score'] for s in logs[0].samples]
            self.assertCountEqual(points,[1,None,None,None])
            import math
            presence=[s.scores['corrective_action_recommended'].value for s in logs[0].samples]
            self.assertEqual(sum(v==0 for v in presence),1)
            self.assertEqual(sum(isinstance(v,float) and math.isnan(v) for v in presence),3)
            rows=write_report(Path(tmp),Path(tmp)/'report')
            self.assertEqual(len(rows),4)
            self.assertTrue(any(r['scores']['resource_identification'] is None for r in rows))
            json.loads((Path(tmp)/'report/trials.json').read_text())

    def test_invalid_judge_context_makes_no_judge_call(self):
        import tempfile
        from unittest.mock import patch
        from evals.judge import JudgeContextError
        from scripts.run_evaluation import mock_answer
        model=get_model('mockllm/context-test',custom_outputs=mock_answer,memoize=False)
        def unexpected_call(*args):
            self.fail('Invalid full-source context must not reach the judge')
        judge=get_model('mockllm/unused-judge',custom_outputs=unexpected_call,memoize=False)
        with tempfile.TemporaryDirectory(prefix='micro1-context-') as tmp,patch('evals.scorers.build_judge_request',side_effect=JudgeContextError('Source hash mismatch')):
            logs=inspect_eval([make_task(TASK_IDS[0])],model=model,model_roles={'grader':judge},epochs=1,log_dir=tmp,display='none')
            sample=logs[0].samples[0]
        self.assertEqual(sample.scores['explanation_correctness'].value,'Judge error')
        self.assertEqual(sample.metadata['judge_status'],'context_error')
        self.assertEqual(sample.metadata['judge_model'],'not_called')
        self.assertIsNone(sample.metadata['explanation_score'])
        for name in ['format_compliance','resource_identification','dimension_classification','evidence_localization']:
            self.assertEqual(sample.scores[name].value,1)

    def test_insufficient_label_scoring_and_legacy_display(self):
        import tempfile
        from pathlib import Path
        from inspect_ai.log import write_eval_log,read_eval_log
        from scripts.run_evaluation import mock_answer
        from scripts.report_results import write_report
        from scripts.prepare_inspect_view import prepare
        model=get_model('mockllm/insufficient',custom_outputs=mock_answer,memoize=False)
        judge=get_model('mockllm/insufficient-judge',custom_outputs=lambda *args:ModelOutput.from_content('mock','{"rating":"Explanation is insufficient","rationale":"Only restates values.","corrective_action_recommended":false,"corrective_action_evidence":""}'),memoize=False)
        with tempfile.TemporaryDirectory(prefix='micro1-label-') as directory:
            root=Path(directory);logs=root/'logs'
            result=inspect_eval([make_task(TASK_IDS[0])],model=model,model_roles={'grader':judge},epochs=1,log_dir=str(logs),display='none')[0]
            sample=result.samples[0]
            self.assertEqual(sample.scores['explanation_correctness'].value,'Explanation is insufficient')
            self.assertEqual(sample.scores['explanation_correctness'].metadata['explanation_score'],2)
            # Simulate a legacy log: display the new name and preserve stored source values.
            sample.scores['explanation_correctness'].value='Insufficient to assess'
            sample.scores.pop('corrective_action_recommended')
            legacy=result.model_copy(deep=True);legacy.samples=[sample]
            source=root/'legacy';source.mkdir();path=source/'legacy.eval';write_eval_log(legacy,str(path))
            original=path.read_bytes()
            rows=write_report(source,root/'report')
            self.assertEqual(rows[0]['scores']['explanation_correctness'],'Explanation is insufficient')
            self.assertEqual(rows[0]['source_explanation_correctness'],'Insufficient to assess')
            self.assertEqual(rows[0]['explanation_score'],2)
            self.assertIsNone(rows[0]['corrective_action_recommended'])
            summary=json.loads((root/'report/summary.json').read_text())
            self.assertEqual(summary[0]['explanation_categories'],{'Explanation is insufficient':1})
            prepare(source,root/'view')
            view=read_eval_log(str(root/'view/legacy.eval'))
            self.assertEqual(view.eval.metadata['micro1_view']['explanation_correctness'],'Explanation is insufficient (2)')
            self.assertEqual(view.eval.metadata['micro1_view']['corrective_action_recommended'],'Not assessed')
            self.assertEqual(view.eval.metadata['micro1_view']['view_status'],'Execution Completed')
            self.assertEqual(view.eval.metadata['micro1_view']['review_status'],'Pending review')
            self.assertEqual(view.samples[0].scores['explanation_correctness'].value,'Insufficient to assess')
            self.assertEqual(path.read_bytes(),original)

    def test_all_judge_labels_save_assigned_points(self):
        import tempfile
        from scripts.run_evaluation import mock_answer
        expected={'Correct':5,'Partially correct':4,'Incorrect':3,'Explanation is insufficient':2}
        model=get_model('mockllm/score-scale',custom_outputs=mock_answer,memoize=False)
        judge=get_model('mockllm/scale-judge',custom_outputs=[ModelOutput.from_content('mock',json.dumps({'rating':label,'rationale':'Offline label fixture.','corrective_action_recommended':False,'corrective_action_evidence':''})) for label in expected],memoize=False)
        with tempfile.TemporaryDirectory(prefix='micro1-points-') as tmp:
            log=inspect_eval([make_task(TASK_IDS[0])],model=model,model_roles={'grader':judge},epochs=4,log_dir=tmp,display='none')[0]
            samples=list(log.samples)
        self.assertEqual(len(samples),4)
        self.assertCountEqual([s.scores['explanation_correctness'].value for s in samples],expected)
        for sample in samples:
            score=sample.scores['explanation_correctness']
            self.assertEqual(score.metadata['explanation_score'],expected[score.value])
            self.assertEqual(sample.metadata['explanation_score'],expected[score.value])

if __name__=='__main__':unittest.main()
