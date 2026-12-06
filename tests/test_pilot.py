import unittest
from scripts.run_evaluation import select_tasks,TRIALS,PANEL

class PilotSelection(unittest.TestCase):
    def test_pilot_is_two_formats_and_one_trial(self):
        tasks,trials=select_tasks(True)
        self.assertEqual(tasks,['T01_ratio_unit_json','T02_ratio_unit_xml'])
        self.assertEqual(trials,1)
        self.assertEqual(len(tasks)*len(PANEL)*trials,6)
    def test_default_remains_full_study(self):
        tasks,trials=select_tasks(False)
        self.assertEqual(len(tasks),10);self.assertEqual(trials,TRIALS)
        self.assertEqual(trials,3)
        self.assertEqual(len(tasks)*len(PANEL)*trials,90)
if __name__=='__main__':unittest.main()
