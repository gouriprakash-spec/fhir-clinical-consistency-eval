"""Trial pacing uses a fake clock: no real five-minute sleeps or saved run logs."""
import asyncio
import unittest
from unittest.mock import patch
from evals.scheduling import TrialPacer

class TrialPacing(unittest.IsolatedAsyncioTestCase):
    async def test_five_minute_gap_is_measured_after_previous_response(self):
        now=[0.0];sleeps=[];starts=[];finishes=[]
        async def sleep(seconds):
            sleeps.append(seconds);now[0]+=seconds
        async def operation():
            starts.append(now[0]);now[0]+=2;finishes.append(now[0]);return 'response'
        pacer=TrialPacer(300,clock=lambda:now[0],sleep=sleep)
        first,info=await pacer.run('model-a',operation)
        self.assertEqual(first,'response');self.assertEqual(info['trial_wait_seconds'],0)
        now[0]+=10  # Judge time counts toward elapsed time after the model response.
        await pacer.run('model-a',operation)
        await pacer.run('model-a',operation)
        self.assertEqual(sleeps,[290,300])
        self.assertEqual(starts[1]-finishes[0],300)
        self.assertEqual(starts[2]-finishes[1],300)

    async def test_different_models_do_not_share_a_cooldown(self):
        now=[0.0];sleeps=[]
        async def sleep(seconds):sleeps.append(seconds);now[0]+=seconds
        async def operation():now[0]+=1
        pacer=TrialPacer(300,clock=lambda:now[0],sleep=sleep)
        await pacer.run('model-a',operation);await pacer.run('model-b',operation)
        self.assertEqual(sleeps,[])

    async def test_failed_attempt_still_starts_the_gap(self):
        now=[0.0];sleeps=[]
        async def sleep(seconds):sleeps.append(seconds);now[0]+=seconds
        async def fail():now[0]+=2;raise RuntimeError('offline fixture')
        async def operation():return now[0]
        pacer=TrialPacer(300,clock=lambda:now[0],sleep=sleep)
        with self.assertRaises(RuntimeError):await pacer.run('model',fail)
        result,_=await pacer.run('model',operation)
        self.assertEqual(result,302);self.assertEqual(sleeps,[300])

    async def test_same_model_attempts_are_serialized(self):
        now=[0.0];active=[0];maximum=[0];starts=[]
        async def sleep(seconds):now[0]+=seconds;await asyncio.sleep(0)
        async def operation():
            active[0]+=1;maximum[0]=max(maximum[0],active[0]);starts.append(now[0])
            await asyncio.sleep(0);now[0]+=2;active[0]-=1
        pacer=TrialPacer(300,clock=lambda:now[0],sleep=sleep)
        await asyncio.gather(pacer.run('model',operation),pacer.run('model',operation))
        self.assertEqual(maximum[0],1);self.assertEqual(starts,[0,302])

    async def test_negative_or_nonfinite_gap_is_rejected(self):
        for gap in [-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):TrialPacer(gap)

class SchedulingConfiguration(unittest.TestCase):
    def test_main_task_and_preview_use_three_trials_and_five_minutes(self):
        from evals.tasks import make_task,T01_ratio_unit_json
        from scripts.run_evaluation import evaluation_preview,select_tasks
        task=make_task('T01_ratio_unit_json')
        self.assertEqual(task.epochs,3)
        self.assertEqual(task.metadata['trial_gap_seconds'],300)
        registered=T01_ratio_unit_json()
        self.assertEqual(registered.metadata['trial_gap_seconds'],300)
        ids,trials=select_tasks(False)
        preview=evaluation_preview(ids,trials)
        self.assertEqual(preview['max_samples'],1)
        self.assertEqual(preview['trial_gap_seconds'],300)
        self.assertTrue(all(row['trials']==3 and row['trial_gap_seconds']==300 for row in preview['evaluated_requests']))

    def test_inspect_applies_gap_and_keeps_trial_ids_without_real_wait(self):
        import tempfile
        from inspect_ai import eval as inspect_eval
        from inspect_ai.model import get_model,ModelOutput
        from evals.tasks import make_task
        from evals.data import load_task
        from scripts.run_evaluation import mock_answer
        now=[0.0];sleeps=[];requests=[]
        async def sleep(seconds):now[0]+=seconds;sleeps.append(seconds)
        def respond(messages,*args):
            requests.append(messages[-1].text);now[0]+=2;return mock_answer(messages,*args)
        def judge(*args):
            now[0]+=10
            return ModelOutput.from_content('mock','{"rating":"Correct","rationale":"Offline fixture.","corrective_action_recommended":false,"corrective_action_evidence":""}')
        model=get_model('mockllm/paced-panel',custom_outputs=respond,memoize=False)
        grader=get_model('mockllm/paced-judge',custom_outputs=judge,memoize=False)
        pacer=TrialPacer(300,clock=lambda:now[0],sleep=sleep)
        with patch('evals.scheduling.TrialPacer',return_value=pacer):
            task=make_task('T01_ratio_unit_json',trial_gap_seconds=300)
        with tempfile.TemporaryDirectory(prefix='micro1-pacing-') as directory:
            result=inspect_eval([task],model=model,model_roles={'grader':grader},max_samples=1,log_dir=directory,display='none')[0]
            self.assertEqual(result.status,'success');samples=sorted(result.samples,key=lambda s:s.epoch)
            from pathlib import Path
            import json
            from scripts.report_results import write_report
            report=Path(directory)/'report'
            write_report(directory,report)
            rows=json.loads((report/'trials.json').read_text())
            self.assertEqual([row['trial_timing'] for row in rows],[{key:sample.metadata[key] for key in row['trial_timing']} for row,sample in zip(rows,samples)])
        self.assertEqual([s.epoch for s in samples],[1,2,3])
        self.assertEqual(sleeps,[290,290])
        for sample in samples[1:]:
            self.assertGreaterEqual(sample.metadata['since_previous_model_completion_seconds'],300)
            self.assertIn('model_attempt_started_at',sample.metadata)
            self.assertEqual(sample.metadata['trial_gap_seconds'],300)
        spec=load_task('T01_ratio_unit_json')
        self.assertEqual(requests,[spec['prompt_text']+spec['input_text']]*3)

if __name__=='__main__':unittest.main()
