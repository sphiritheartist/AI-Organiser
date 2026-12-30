import unittest

from ai_handler import ActionItem
from evaluate_samples import EXPECTED, score_actions
from sample_preview import load_sample


class EvaluationTests(unittest.TestCase):
    def test_prepared_samples_match_expectations(self):
        for number, name in enumerate(["Team meeting", "Informal brainstorm", "Voice transcript"], 1):
            _, result = load_sample(name)
            report = score_actions(result.actions, EXPECTED[number])
            self.assertEqual(report["f1"], 1)
            self.assertEqual(report["correct_owners"], report["matched"])
            self.assertEqual(report["correct_dates"], report["matched"])

    def test_duplicate_actions_reduce_precision(self):
        action = ActionItem(title="Confirm venue", owner="Priya", due_date="2027-02-03", priority="high")
        report = score_actions([action, action], EXPECTED[3])
        self.assertEqual(report["matched"], 1)
        self.assertLess(report["f1"], 1)
