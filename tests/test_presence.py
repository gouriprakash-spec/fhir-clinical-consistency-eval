"""Independent presence semantics, protocol checks and one-call integration."""
import json
import tempfile
import unittest
from pathlib import Path
from inspect_ai import eval as inspect_eval
from inspect_ai.model import get_model, ModelOutput
from evals.data import TASK_IDS,load_task as load_versioned_task

def load_task(task_id):
    return load_versioned_task(task_id,prompt_version='v2')
from evals.tasks import make_task as build_task

def make_task(task_id):
    """Offline fixtures explicitly bypass the live-study cooldown."""
    return build_task(task_id,trial_gap_seconds=0,prompt_version='v2')
from calibration.grok.run import parse

class PresenceProtocol(unittest.TestCase):
    def test_presence_uses_literal_candidate_span(self):
        text='The units conflict. Verify the recorded unit.'
        data={'rating':'Correct','rationale':'Identifies the conflict.','corrective_action_recommended':True,'corrective_action_evidence':'Verify the recorded unit.'}
        self.assertTrue(parse(json.dumps(data),text)['corrective_action_recommended'])
        data['corrective_action_evidence']='An invented quote'
        result=parse(json.dumps(data),text)
        self.assertIsNone(result['corrective_action_recommended'])
        self.assertEqual(result['rating'],'Correct')
        self.assertIn('corrective_action_error',result)

    def test_absent_invalid_and_missing_presence_are_distinct(self):
        base={'rating':'Incorrect','rationale':'Wrong reasoning.'}
        no={**base,'corrective_action_recommended':False,'corrective_action_evidence':''}
        self.assertIs(parse(json.dumps(no),'No recommendation.')['corrective_action_recommended'],False)
        for bad in [base,{**no,'corrective_action_recommended':0},{**no,'corrective_action_recommended':'No'}]:
            with self.subTest(bad=bad):
                result=parse(json.dumps(bad),'No recommendation.')
                self.assertIsNone(result['corrective_action_recommended'])
                self.assertEqual(result['rating'],'Incorrect')

class PresenceIntegration(unittest.TestCase):
    def test_bad_presence_preserves_explanation_without_retry(self):
        from scripts.run_evaluation import mock_answer
        model=get_model('mockllm/presence-error-panel',custom_outputs=mock_answer,memoize=False)
        calls=[]
        def judge(*args):
            calls.append(1)
            return ModelOutput.from_content('mock',json.dumps({'rating':'Correct','rationale':'Explains the ratio/unit conflict.','corrective_action_recommended':True,'corrective_action_evidence':'This quotation is not in the candidate.'}))
        grader=get_model('mockllm/presence-error-judge',custom_outputs=judge,memoize=False)
        import math
        with tempfile.TemporaryDirectory() as directory:
            sample=inspect_eval([make_task(TASK_IDS[0])],model=model,model_roles={'grader':grader},epochs=1,log_dir=directory,display='none')[0].samples[0]
        self.assertEqual(len(calls),1)
        self.assertEqual(sample.scores['explanation_correctness'].value,'Correct')
        self.assertTrue(math.isnan(sample.scores['corrective_action_recommended'].value))
        self.assertEqual(sample.metadata['corrective_action_status'],'error')

    def test_joint_judgment_is_shared_and_quality_independent(self):
        t=load_task('T07_ldl_mass_molar_json')
        explanation='The code is mass concentration but the record says mmol/L. Change only the label to mg/dL and retain 3.6.'
        finding={'resource_id':t['resource_id'],'dimension':t['dimension'],'certainty':'supported','explanation':explanation,'evidence':t['required_evidence']}
        model=get_model('mockllm/presence-example',custom_outputs=[ModelOutput.from_content('mock',json.dumps({'findings':[finding]}))],memoize=False)
        calls=[]
        def judge(messages,*args):
            calls.append(messages)
            return ModelOutput.from_content('mock',json.dumps({'rating':'Incorrect','rationale':'Unconverted relabeling is wrong.','corrective_action_recommended':True,'corrective_action_evidence':'Change only the label to mg/dL and retain 3.6.'}))
        grader=get_model('mockllm/presence-judge',custom_outputs=judge,memoize=False)
        from scripts.report_results import write_report
        from scripts.prepare_inspect_view import prepare
        from inspect_ai.log import read_eval_log
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);logs=root/'logs'
            log=inspect_eval([make_task(t['task_id'])],model=model,model_roles={'grader':grader},epochs=1,log_dir=str(logs),display='none')[0]
            sample=log.samples[0]
            self.assertEqual(len(calls),1)
            self.assertEqual(sample.scores['explanation_correctness'].value,'Incorrect')
            self.assertEqual(sample.metadata['explanation_score'],3)
            self.assertEqual(sample.scores['corrective_action_recommended'].value,1)
            rows=write_report(logs,root/'reports')
            self.assertEqual(rows[0]['corrective_action_recommended'],1)
            self.assertEqual(rows[0]['corrective_action_text'],'Change only the label to mg/dL and retain 3.6.')
            self.assertEqual(rows[0]['corrective_action_text_source'],'judge_excerpt_from_explanation')
            prepare(logs,root/'view')
            view=read_eval_log(str(root/'view'/next(logs.glob('*.eval')).name))
            self.assertEqual(view.eval.metadata['micro1_view']['corrective_action_recommended'],'Yes (1)')
            self.assertEqual(view.eval.metadata['micro1_view']['corrective_action_text'],'Change only the label to mg/dL and retain 3.6.')

if __name__=='__main__':unittest.main()
