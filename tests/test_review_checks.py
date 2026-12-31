import unittest

from review_checks import action_warnings, duplicate_matches, normalize_title, similar_titles


class ReviewCheckTests(unittest.TestCase):
    def test_normalizes_and_matches_without_requiring_identical_punctuation(self):
        self.assertEqual(normalize_title(" Send the report! "), "send the report")
        self.assertTrue(similar_titles("Send report!", "send report"))
        self.assertFalse(similar_titles("Send report", "Review report"))
        self.assertFalse(similar_titles("", ""))

    def test_duplicates_include_saved_and_earlier_draft_actions(self):
        tasks = [{"title": "Send report", "note_id": 4}]
        matches = duplicate_matches(["Send report", "Send report!"], tasks)
        self.assertEqual(len(matches[0]), 1)
        self.assertEqual(len(matches[1]), 2)
        self.assertFalse(duplicate_matches(["Send report"], tasks, replacing_note_id=4)[0])

    def test_warns_about_missing_evidence_and_owner(self):
        self.assertEqual(action_warnings("Send report", "Maya", "Maya will send the report."), [])
        warnings = action_warnings("Book catering", "Alex", "Maya will send the report.")
        self.assertEqual(len(warnings), 2)
