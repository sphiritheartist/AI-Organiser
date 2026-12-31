import unittest

from source_context import suggest_excerpt


class SourceContextTests(unittest.TestCase):
    def test_selects_best_matching_sentence(self):
        body = "The meeting went well. Maya will send the report on Friday. Leo will book the room."
        self.assertEqual(suggest_excerpt("Send report", body), "Maya will send the report on Friday.")

    def test_does_not_invent_a_match(self):
        self.assertIsNone(suggest_excerpt("Arrange catering", "The team discussed the budget."))
        self.assertIsNone(suggest_excerpt("", "Some notes"))

    def test_ties_are_stable_and_long_text_is_limited(self):
        self.assertEqual(suggest_excerpt("Send report", "Send report today. Send report tomorrow."), "Send report today.")
        self.assertLessEqual(len(suggest_excerpt("report", "report " + "x" * 500)), 350)
