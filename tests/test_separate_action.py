"""Separate response fields, independent grading, and legacy display provenance."""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest

from evals.data import TASK_IDS,load_task
from evals.grading import assess


def finding(task,explanation='The coded ratio conflicts with its concentration unit.',action='Verify the recorded unit.'):
    return {'resource_id':task['resource_id'],'dimension':task['dimension'],
            'evidence':copy.deepcopy(task['required_evidence']),'certainty':'supported',
            'explanation':explanation,'recommended_action':action}


class SeparateActionContract(unittest.TestCase):
    def test_v3_requires_a_string_action_without_relaxing_legacy_schema(self):
        task=load_task(TASK_IDS[0]);task['prompt_version']='v3'
        response={'findings':[finding(task)]}
        self.assertEqual(assess(json.dumps(response),task)['format'],1)
        for value in ['', 'No action is recommended.']:
            response['findings'][0]['recommended_action']=value
            self.assertEqual(assess(json.dumps(response),task)['format'],1)
        for value in [None,[],1]:
            response['findings'][0]['recommended_action']=value
            self.assertEqual(assess(json.dumps(response),task)['format'],0)
        del response['findings'][0]['recommended_action']
        self.assertEqual(assess(json.dumps(response),task)['format'],0)
        task['prompt_version']='v2'
        self.assertEqual(assess(json.dumps(response),task)['format'],1)
        response['findings'][0]['recommended_action']='Verify the unit.'
        self.assertEqual(assess(json.dumps(response),task)['format'],0)

    def test_v3_is_default_and_legacy_selection_is_hash_bound(self):
        default=load_task(TASK_IDS[0],prompt_version='v2');new=load_task(TASK_IDS[0])
        self.assertEqual(default['prompt_version'],'v2')
        self.assertEqual(new['prompt_version'],'v3')
        self.assertNotEqual(new['prompt_sha256'],default['prompt_sha256'])
        self.assertEqual(new['input_sha256'],default['input_sha256'])
        self.assertIn('- "recommended_action":',new['prompt_text'])

    def test_judge_keeps_the_fields_separate_and_binds_evidence_to_action(self):
        from evals.judge import build_judge_request,parse_verdict
        task=load_task(TASK_IDS[0]);task['prompt_version']='v3'
        explanation='The coded ratio conflicts with its concentration unit.'
        action='Verify the recorded unit.'
        request=build_judge_request(task,explanation,action)
        self.assertEqual(request['payload']['candidate_explanation'],explanation)
        self.assertEqual(request['payload']['candidate_recommended_action'],action)
        self.assertEqual(request['metadata']['judge_harness_version'],'full_source_separate_action_v3')
        verdict={'rating':'Correct','rationale':'Identifies the conflict.','corrective_action_recommended':True,'corrective_action_evidence':action}
        self.assertTrue(parse_verdict(json.dumps(verdict),explanation,action)['corrective_action_recommended'])
        verdict['corrective_action_evidence']=explanation
        self.assertIsNone(parse_verdict(json.dumps(verdict),explanation,action)['corrective_action_recommended'])
        self.assertEqual(build_judge_request(task,'',action)['payload']['candidate_explanation'],'')

    def test_old_joint_calibration_does_not_approve_v3(self):
        from evals.judge import require_calibrated
        from unittest.mock import patch
        task=load_task(TASK_IDS[0]);task['prompt_version']='v3'
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);case=root/'calibration/grok/cases/ratio_unit';case.mkdir(parents=True)
            (case/'case.json').write_text(json.dumps({'full_source_calibration':{'version':'full_source_presence_v2','status':'calibrated'}}))
            with patch('evals.judge.ROOT',root),self.assertRaisesRegex(ValueError,'calibration pending'):
                require_calibrated(task)

    def test_v3_calibration_preview_has_both_fields_without_credentials(self):
        from calibration.grok.run import main
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/'preview.json'
            args=['run.py','--case','ratio_unit','--format','xml','--prompt-version','v3','--trials','1','--preview',str(target)]
            with patch('sys.argv',args),patch('calibration.grok.run.key',side_effect=AssertionError('preview read credentials')):
                main()
            preview=json.loads(target.read_text())
            self.assertEqual(preview['judge_harness_version'],'full_source_separate_action_v3')
            self.assertEqual(preview['planned_llm_calls'],10)
            self.assertIn('missing_explanation_action',[r['example_id'] for r in preview['requests']])
            for row in preview['requests']:
                payload=json.loads(row['request']['input'][1]['content'])
                self.assertIn('candidate_recommended_action',payload)
                self.assertNotIn('expected',payload)

    def test_v3_calibration_requires_review_before_credentials_or_network(self):
        from calibration.grok import run
        from unittest.mock import patch
        import shutil
        task=load_task(TASK_IDS[0],prompt_version='v3')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);case=root/'cases/ratio_unit';case.mkdir(parents=True)
            (root/'config.json').write_text('{"model":"grok-4.7"}')
            (case/'case.json').write_text(json.dumps({'separate_action_calibration':{'status':'pending_review'}}))
            shutil.copyfile('calibration/grok/cases/ratio_unit/examples_v3.json',case/'examples_v3.json')
            target=root/'not-created.jsonl'
            args=['run.py','--case','ratio_unit','--format','json','--prompt-version','v3','--trials','1','--output',str(target)]
            with patch.object(run,'ROOT',root),patch.object(run,'calibration_task',return_value=task),patch('sys.argv',args),patch('calibration.grok.run.key',side_effect=AssertionError('read credentials')),patch('urllib.request.urlopen',side_effect=AssertionError('network called')),self.assertRaises(SystemExit) as exc:
                run.main()
            self.assertEqual(exc.exception.code,2)
            self.assertFalse(target.exists())


class SeparateActionIntegration(unittest.TestCase):
    def evaluate(self,explanation,action,verdict=None,fail=False):
        from inspect_ai import eval as inspect_eval
        from inspect_ai.model import get_model,ModelOutput
        from evals.tasks import make_task
        task=load_task(TASK_IDS[0],prompt_version='v3')
        calls=[]
        def judge(messages,*args):
            calls.append(messages)
            payload=json.loads(messages[-1].text)
            self.assertEqual(payload['candidate_explanation'],explanation)
            self.assertEqual(payload['candidate_recommended_action'],action if isinstance(action,str) else '')
            if fail:raise RuntimeError('offline transport fixture')
            return ModelOutput.from_content('mock',json.dumps(verdict or {'rating':'Correct','rationale':'Explanation identifies the conflict.','corrective_action_recommended':bool(action),'corrective_action_evidence':action or ''}))
        model=get_model('mockllm/separate-panel',custom_outputs=lambda *args:ModelOutput.from_content('mock',json.dumps({'findings':[finding(task,explanation,action)]})),memoize=False)
        grader=get_model('mockllm/separate-judge',custom_outputs=judge,memoize=False)
        self.directory=tempfile.TemporaryDirectory(prefix='micro1-separate-')
        self.addCleanup(self.directory.cleanup)
        self.logs=Path(self.directory.name)/'logs'
        log=inspect_eval([make_task(TASK_IDS[0],trial_gap_seconds=0,prompt_version='v3')],model=model,model_roles={'grader':grader},epochs=1,log_dir=str(self.logs),display='none')[0]
        self.assertEqual(log.status,'success')
        return log.samples[0],calls

    def test_action_text_is_separate_and_wrong_action_is_presence_only(self):
        explanation='The coded ratio conflicts with its concentration unit.'
        action='Replace the recorded ratio with 999.'
        sample,calls=self.evaluate(explanation,action)
        self.assertEqual(len(calls),1)
        self.assertEqual(sample.scores['format_compliance'].value,1)
        self.assertEqual(sample.scores['explanation_correctness'].value,'Correct')
        self.assertEqual(sample.scores['corrective_action_recommended'].value,1)
        self.assertEqual(sample.metadata['target_explanation_text'],explanation)
        self.assertEqual(sample.metadata['target_recommended_action_text'],action)
        from scripts.report_results import write_report
        from scripts.prepare_inspect_view import prepare
        from inspect_ai.log import read_eval_log
        root=Path(self.directory.name)
        rows=write_report(self.logs,root/'report')
        self.assertEqual(rows[0]['corrective_action_text'],action)
        self.assertEqual(rows[0]['corrective_action_text_source'],'recommended_action')
        prepare(self.logs,root/'view')
        view=read_eval_log(str(next((root/'view').glob('*.eval'))))
        self.assertEqual(view.eval.metadata['micro1_view']['corrective_action_text'],action)
        self.assertEqual(view.eval.metadata['micro1_view']['target_explanation'],explanation)

    def test_blank_explanation_keeps_local_score_but_action_is_judged(self):
        sample,calls=self.evaluate('','Verify the unit.')
        self.assertEqual(len(calls),1)
        self.assertEqual(sample.scores['explanation_correctness'].value,'No explanation provided')
        self.assertEqual(sample.metadata['explanation_score'],1)
        self.assertEqual(sample.scores['corrective_action_recommended'].value,1)

    def test_both_blank_are_local_without_a_judge_call(self):
        sample,calls=self.evaluate('','')
        self.assertEqual(calls,[])
        self.assertEqual(sample.scores['explanation_correctness'].value,'No explanation provided')
        self.assertEqual(sample.scores['corrective_action_recommended'].value,0)

    def test_nonempty_negation_is_not_automatically_presence_yes(self):
        action='No remedial action is recommended.'
        verdict={'rating':'Correct','rationale':'Explanation identifies the conflict.','corrective_action_recommended':False,'corrective_action_evidence':''}
        sample,calls=self.evaluate('The ratio conflicts with the unit.',action,verdict)
        self.assertEqual(len(calls),1)
        self.assertEqual(sample.scores['corrective_action_recommended'].value,0)
        self.assertEqual(sample.metadata['target_recommended_action_text'],action)

    def test_empty_action_is_known_absent_even_when_explanation_judge_fails(self):
        sample,calls=self.evaluate('The ratio conflicts with the unit.','',fail=True)
        self.assertEqual(len(calls),1)
        self.assertEqual(sample.scores['explanation_correctness'].value,'Judge error')
        self.assertEqual(sample.scores['corrective_action_recommended'].value,0)

    def test_invalid_action_type_is_unassessed_without_discarding_explanation(self):
        verdict={'rating':'Correct','rationale':'Explanation identifies the conflict.','corrective_action_recommended':False,'corrective_action_evidence':''}
        sample,calls=self.evaluate('The ratio conflicts with the unit.',None,verdict)
        self.assertEqual(len(calls),1)
        self.assertEqual(sample.scores['format_compliance'].value,0)
        self.assertEqual(sample.scores['explanation_correctness'].value,'Correct')
        self.assertTrue(math.isnan(sample.scores['corrective_action_recommended'].value))
