import unittest
from datetime import datetime,timezone,timedelta
from evals.batches import validate_prior_binding
from evals.scheduling import TrialPacer

class PriorBinding(unittest.TestCase):
    def setUp(self):
        self.current={k:k for k in ['input_sha256','prompt_sha256','reference_sha256','rubric_sha256','effective_prompt_sha256']}
        self.prior={**self.current,'study_trial':1,'model_attempt_completed_at':datetime.now(timezone.utc).isoformat()}
    def test_unchanged_conditions_accept_prior_trial(self):
        validate_prior_binding(self.current,self.prior,2)
    def test_changed_input_or_wrong_trial_rejected(self):
        for field in ['input_sha256','prompt_sha256','reference_sha256','study_trial']:
            prior={**self.prior,field:'changed'}
            with self.assertRaises(ValueError):validate_prior_binding(self.current,prior,2)

class CrossRunPacing(unittest.IsolatedAsyncioTestCase):
    async def test_review_time_counts_toward_remaining_gap(self):
        now=[100.0];waits=[]
        async def sleep(seconds):waits.append(seconds);now[0]+=seconds
        async def operation():return now[0]
        # Prior response finished 120 seconds before this invocation's clock.
        pacer=TrialPacer(300,clock=lambda:now[0],sleep=sleep,previous_finished={'model':-20.0})
        started,info=await pacer.run('model',operation)
        self.assertEqual(waits,[180])
        self.assertEqual(started,280)
        self.assertEqual(info['since_previous_model_completion_seconds'],300)
    async def test_no_additional_wait_after_long_review(self):
        waits=[]
        async def sleep(seconds):waits.append(seconds)
        async def operation():return True
        pacer=TrialPacer(300,clock=lambda:1000,sleep=sleep,previous_finished={'model':0})
        await pacer.run('model',operation)
        self.assertEqual(waits,[])
