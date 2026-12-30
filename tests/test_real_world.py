import json
import unittest

from ai_handler import ActionItem
from evaluate_real_world import FIXTURES
from evaluate_samples import score_actions


class RealWorldFixtureTests(unittest.TestCase):
    def test_labels_and_empty_case(self):
        cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 4)
        self.assertEqual(len({case["name"] for case in cases}), len(cases))
        for case in cases:
            self.assertTrue(case["notes"].strip())
            actions = [ActionItem(title=topic, owner=owner, due_date=due, priority="medium")
                       for topic, owner, due in case["expected"]]
            report = score_actions(actions, case["expected"])
            self.assertEqual(report["f1"], 1)
            self.assertEqual(report["correct_owners"], len(actions))
            self.assertEqual(report["correct_dates"], len(actions))
