import unittest
from types import SimpleNamespace
from scripts.run_evaluation import select_tasks


class TrialBatchSelection(unittest.TestCase):
    def test_trial_four_requires_prior_view_and_runs_one_batch(self):
        with self.assertRaises(ValueError):select_tasks(trial=4)
        tasks,epochs=select_tasks(trial=4,previous_view='views/study-v3-trial-3-completed')
        self.assertEqual(len(tasks)*3*epochs,30)
        self.assertEqual(epochs,1)
    def test_successful_log_can_still_contain_a_failed_sample(self):
        from scripts.run_evaluation import batch_counts
        logs=[SimpleNamespace(status='success',samples=[SimpleNamespace(error=object())])]
        self.assertEqual(batch_counts(logs)['sample_errors'],1)
        self.assertEqual(batch_counts(logs)['successful_samples'],0)
    def test_ldl_revision_selects_only_six_attempts(self):
        tasks,epochs=select_tasks(trial=1,case='ldl_sampson')
        self.assertEqual(tasks,['T09_ldl_sampson_json','T10_ldl_sampson_xml'])
        self.assertEqual(len(tasks)*3*epochs,6)

    def test_case_subset_requires_explicit_main_trial(self):
        with self.assertRaises(ValueError):select_tasks(case='ldl_sampson')

    def test_trial_one_has_all_ten_tasks_once(self):
        tasks, epochs = select_tasks(trial=1)
        self.assertEqual(len(set(tasks)), 10)
        self.assertEqual(epochs, 1)
        self.assertEqual(len(tasks) * 3 * epochs, 30)

    def test_pilot_cannot_be_combined_with_main_trial(self):
        with self.assertRaises(ValueError):
            select_tasks(pilot=True, trial=1)

    def test_later_trials_require_explicit_previous_view(self):
        for trial in (2, 3):
            with self.assertRaises(ValueError):
                select_tasks(trial=trial)

    def test_trial_two_is_one_thirty_attempt_batch(self):
        tasks,epochs=select_tasks(trial=2,previous_view='reviewed-trial-1')
        self.assertEqual(len(tasks)*3*epochs,30)
        self.assertEqual(epochs,1)
