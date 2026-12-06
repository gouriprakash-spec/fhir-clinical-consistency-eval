"""Offline source-grounding, provenance and calibration contract checks."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from evals.data import TASK_IDS, load_task as load_versioned_task

def load_task(task_id):
    return load_versioned_task(task_id,prompt_version='v2')
from evals.judge import build_judge_request, calibration_task, JudgeContextError, require_calibrated

class JudgeContract(unittest.TestCase):
    def test_judge_returns_user_selected_insufficient_label(self):
        from calibration.grok.run import parse
        from evals.scorers import RATINGS
        label='Explanation is insufficient'
        self.assertEqual(parse(json.dumps({'rating':label,'rationale':'Only restates values.'}))['rating'],label)
        self.assertIn(label,RATINGS)
        with self.assertRaises(ValueError):
            parse(json.dumps({'rating':'Insufficient to assess','rationale':'Old label.'}))

    def test_legacy_display_alias_keeps_other_labels_distinct(self):
        from evals.ratings import display_rating
        self.assertEqual(display_rating('Insufficient to assess'),'Explanation is insufficient')
        self.assertEqual(display_rating('Not applicable'),'No explanation provided')
        self.assertEqual(display_rating('Not Applicable'),'No explanation provided')
        for value in ['Correct','Partially correct','Incorrect','No explanation provided','Pending review','Judge error',None]:
            self.assertEqual(display_rating(value),value)

    def test_explanation_points_follow_user_scale(self):
        from evals import ratings
        expected={'Correct':5,'Partially correct':4,'Incorrect':3,'Explanation is insufficient':2,'No explanation provided':1}
        self.assertEqual(ratings.RATING_SCORES,expected)
        for label,points in expected.items():
            self.assertEqual(ratings.rating_score(label),points)
            self.assertEqual(ratings.rating_display(label),f'{label} ({points})')
        for label in ['Pending review','Judge error','Not assessed',None]:
            self.assertIsNone(ratings.rating_score(label))
        self.assertEqual(ratings.rating_score('Not applicable'),1)

    def test_exact_source_and_hashes_for_all_tasks(self):
        for tid in TASK_IDS:
            with self.subTest(task=tid):
                task=load_task(tid)
                request=build_judge_request(task,'The supplied ratio conflicts with its unit.')
                payload=json.loads(request['messages'][1]['content'])
                self.assertEqual(payload['source_record'].encode(),task['input_path'].read_bytes())
                self.assertEqual(payload['source_format'],task['format'])
                self.assertEqual(payload['reference'],task['reference_data'])
                self.assertEqual(set(payload),{'source_format','source_record','reference','candidate_explanation'})
                self.assertEqual(request['metadata']['input_sha256'],task['input_sha256'])
                self.assertEqual(request['metadata']['judge_harness_version'],'full_source_presence_v2')
                self.assertIn(task['rubric_text'],request['messages'][0]['content'])
                self.assertIn('not evidence of absence',request['messages'][0]['content'])
                again=build_judge_request(task,payload['candidate_explanation'])
                self.assertEqual(request['metadata']['judge_request_sha256'],again['metadata']['judge_request_sha256'])
                changed=build_judge_request(task,'Different explanation')
                self.assertNotEqual(request['metadata']['judge_request_sha256'],changed['metadata']['judge_request_sha256'])

    def test_invalid_context_never_falls_back_to_excerpt(self):
        task=load_task(TASK_IDS[0])
        for field,value in [('input_text',''),('input_text',task['input_text']+' '),('format','csv'),('reference_data',{}),('rubric_text','Changed rubric')]:
            with self.subTest(field=field,value=str(value)[:12]):
                bad=copy.deepcopy(task);bad[field]=value
                with self.assertRaises(JudgeContextError):build_judge_request(bad,'Explanation')
        with patch('evals.judge.MAX_REQUEST_BYTES',100):
            with self.assertRaisesRegex(JudgeContextError,'size limit'):build_judge_request(task,'Explanation')

    def test_calibration_explicitly_selects_matching_source(self):
        for fmt,tid in [('json',TASK_IDS[0]),('xml',TASK_IDS[1])]:
            self.assertEqual(calibration_task('ratio_unit',fmt)['task_id'],tid)
        with self.assertRaises(ValueError):calibration_task('ratio_unit','csv')

    def test_calibration_and_live_messages_identical_without_labels(self):
        from calibration.grok.run import messages
        for fmt in ['json','xml']:
            task=calibration_task('ratio_unit',fmt,prompt_version='v2')
            row={'explanation':'A ratio is paired with mmol/L.','expected':'Incorrect','split':'held_out','model':'identity must not be sent'}
            self.assertEqual(messages(task,row),build_judge_request(task,row['explanation'])['messages'])
            content=json.loads(messages(task,row)[1]['content'])
            self.assertNotIn('expected',content);self.assertNotIn('model',content);self.assertNotIn('split',content)

    def test_evaluation_preview_uses_shared_judge_messages(self):
        from scripts.run_evaluation import evaluation_preview
        for version in ['v2','v3']:
            preview=evaluation_preview(TASK_IDS[:2],1,True,prompt_version=version)
            for row in preview['judge_requests']:
                task=load_versioned_task(row['task_id_for_review'],prompt_version=version)
                payload=json.loads(row['messages'][1]['content'])
                request=build_judge_request(task,payload['candidate_explanation'],payload.get('candidate_recommended_action'))
                self.assertEqual(row['messages'],request['messages'])
            for row in preview['evaluated_requests']:
                task=load_versioned_task(row['task_id_for_review'],prompt_version=version)
                self.assertEqual(row['messages'][0]['content'],task['prompt_text']+task['input_text'])

    def test_calibration_preview_requires_no_key_and_keeps_labels_local(self):
        from calibration.grok.run import main
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/'preview.json'
            args=['run.py','--case','ratio_unit','--format','xml','--split','development','--trials','1','--preview',str(target)]
            with patch('sys.argv',args),patch('calibration.grok.run.key',side_effect=AssertionError('preview read key')):
                main()
            data=json.loads(target.read_text())
            self.assertTrue(data['requests'])
            for row in data['requests']:
                user=json.loads(row['request']['input'][1]['content'])
                self.assertEqual(user['source_format'],'xml')
                self.assertEqual(user['source_record'],load_task(TASK_IDS[1])['input_text'])
                self.assertNotIn('expected',user)

    def test_calibration_scores_judged_and_missing_examples_locally(self):
        import io
        from calibration.grok import run
        task=load_task(TASK_IDS[0])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);case=root/'cases/ratio_unit';case.mkdir(parents=True)
            (root/'config.json').write_text('{"model":"grok-4.7"}')
            (case/'case.json').write_text(json.dumps({'full_source_calibration':{'status':'reviewed_pending_calibration'}}))
            (case/'examples.json').write_text(json.dumps({'examples':[
                {'id':'incorrect','split':'development','explanation':'This ratio unit is correct.','expected':'Incorrect','expected_score':3,'expected_corrective_action_recommended':False},
                {'id':'missing','split':'development','explanation':'','expected':'No explanation provided','expected_score':1,'expected_corrective_action_recommended':False}]}))
            output=root/'result.jsonl'
            response={'model':'grok-4.7','status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'rating':'Incorrect','rationale':'Denies the unit conflict.','corrective_action_recommended':False,'corrective_action_evidence':''})}]}]}
            args=['run.py','--case','ratio_unit','--format','json','--trials','1','--output',str(output)]
            with patch.object(run,'ROOT',root),patch.object(run,'calibration_task',return_value=task),patch.object(run,'key',return_value='offline-fixture'),patch('sys.argv',args),patch('urllib.request.urlopen',return_value=io.StringIO(json.dumps(response))) as transport:
                run.main()
            transport.assert_called_once()
            rows=[json.loads(line) for line in output.read_text().splitlines()]
            self.assertEqual([r['score'] for r in rows],[3,1])
            self.assertEqual([r['expected_score'] for r in rows],[3,1])
            self.assertNotIn('request',rows[1])
            summary=json.loads(output.with_suffix('.summary.json').read_text())
            self.assertEqual(summary['score_counts'],{'5':0,'4':0,'3':1,'2':0,'1':1})
            self.assertEqual(summary['unscored_attempts'],0)
            self.assertEqual(summary['corrective_action_presence'],{'assessed':2,'yes':0,'no':2,'unassessed':0,'matches_reference':2,'errors':0})

    def test_excerpt_calibration_cannot_authorize_full_source_main_run(self):
        from evals.judge import instructions
        tasks=[load_task(tid) for tid in TASK_IDS]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'evals').mkdir()
            (root/'evals/judge_instructions.txt').write_text(instructions())
            for task in tasks:
                case=root/'calibration/grok/cases'/task['case_id']
                case.mkdir(parents=True,exist_ok=True)
                (case/'case.json').write_text(json.dumps({'calibration_status':'calibrated_excerpt_only'}))
                (case/'examples.json').write_text('{}')
            with patch('evals.judge.ROOT',root):
                for task in tasks:
                    with self.subTest(task=task['task_id']),self.assertRaisesRegex(ValueError,'Full-source judge calibration pending'):
                        require_calibrated(task)

    def test_unreviewed_calibration_cannot_read_credentials_or_send(self):
        from calibration.grok import run
        task=load_task(TASK_IDS[0])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);case=root/'cases/ratio_unit';case.mkdir(parents=True)
            (root/'config.json').write_text('{"model":"grok-4.7"}')
            (case/'case.json').write_text(json.dumps({'full_source_calibration':{'status':'pending_review'}}))
            (case/'examples.json').write_text(json.dumps({'examples':[
                {'id':'unreviewed','split':'development','explanation':'A ratio has concentration units.','expected':'Correct','expected_corrective_action_recommended':False}]}))
            args=['run.py','--case','ratio_unit','--format','json','--trials','1','--output',str(Path(directory)/'never-created.jsonl')]
            with patch.object(run,'ROOT',root),patch.object(run,'calibration_task',return_value=task),patch('sys.argv',args),patch('calibration.grok.run.key',side_effect=AssertionError('key accessed')),patch('urllib.request.urlopen',side_effect=AssertionError('network accessed')),self.assertRaises(SystemExit) as exc:
                run.main()
            self.assertEqual(exc.exception.code,2)
            self.assertFalse((Path(directory)/'never-created.jsonl').exists())

    def test_main_calibration_gate_requires_matching_source_and_materials(self):
        from evals.judge import instructions
        task=load_task(TASK_IDS[0])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);case=root/'calibration/grok/cases/ratio_unit';case.mkdir(parents=True)
            (root/'evals').mkdir();(root/'evals/judge_instructions.txt').write_text(instructions())
            (case/'examples.json').write_text('{}')
            status={'version':'full_source_presence_v2','status':'calibrated','reference_sha256':task['reference_sha256'],'rubric_sha256':task['rubric_sha256'],'judge_instructions_sha256':hashlib.sha256(instructions().encode()).hexdigest(),'examples_sha256':hashlib.sha256(b'{}').hexdigest(),'formats':['json'],'input_sha256_by_format':{'json':task['input_sha256']}}
            (case/'case.json').write_text(json.dumps({'full_source_calibration':status}))
            with patch('evals.judge.ROOT',root):
                require_calibrated(task)
                changed=copy.deepcopy(task);changed['input_sha256']='changed'
                with self.assertRaises(ValueError):require_calibrated(changed)
                (case/'examples.json').write_text('{"changed":true}')
                with self.assertRaises(ValueError):require_calibrated(task)

if __name__=='__main__':unittest.main()
