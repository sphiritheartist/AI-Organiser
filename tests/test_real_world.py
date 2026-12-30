import json
import unittest

from ai_handler import ActionItem, NoteExtraction
from evaluate_real_world import FIXTURES, RECORDINGS
from evaluate_samples import score_actions


class RealWorldFixtureTests(unittest.TestCase):
    def test_recorded_responses(self):
        cases = {c["name"]: c for c in json.loads(FIXTURES.read_text(encoding="utf-8"))}
        recordings = json.loads(RECORDINGS.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(recordings), 2)
        for recording in recordings:
            result = NoteExtraction.model_validate(recording["response"])
            report = score_actions(result.actions, cases[recording["case"]]["expected"])
            self.assertEqual(report["f1"], 1)
            self.assertEqual(report["correct_owners"], report["matched"])
            self.assertEqual(report["correct_dates"], report["matched"])

    def test_labels_and_empty_case(self):
        cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cases), 8)
        self.assertEqual(len({case["name"] for case in cases}), len(cases))
        for case in cases:
            self.assertTrue(case["notes"].strip())
            actions = [ActionItem(title=topic, owner=owner, due_date=due, priority="medium")
                       for topic, owner, due in case["expected"]]
            report = score_actions(actions, case["expected"])
            self.assertEqual(report["f1"], 1)
            self.assertEqual(report["correct_owners"], len(actions))
            self.assertEqual(report["correct_dates"], len(actions))
