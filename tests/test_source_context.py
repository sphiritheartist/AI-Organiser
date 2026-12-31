import unittest
from datetime import date

from source_context import find_explicit_date, suggest_excerpt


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

    def test_recovers_date_from_matching_clause(self):
        body = "Lina will prepare the slides by 2027-11-04 and send the agenda by 2027-11-03."
        self.assertEqual(find_explicit_date("Prepare slides", body), date(2027, 11, 4))
        self.assertEqual(find_explicit_date("Send agenda", body), date(2027, 11, 3))

    def test_leaves_conflicting_or_ambiguous_dates_blank(self):
        self.assertIsNone(find_explicit_date("Send brief", "Send brief by 2027-10-12. Correction: 2027-10-15 instead."))
        self.assertIsNone(find_explicit_date("Send brief", "Send brief by 2027-10-12. Send brief by 2027-10-15."))
        self.assertIsNone(find_explicit_date("Send brief", "The venue is booked for 2027-10-12."))
