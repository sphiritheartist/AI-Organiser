import io
import json
import unittest
from datetime import date
from unittest.mock import patch

from ai_handler import parse_notes
from date_resolver import resolve_due_date


class DateTests(unittest.TestCase):
    def test_supported_dates(self):
        today = date(2027, 3, 3)  # Wednesday
        cases = {
            "tomorrow": date(2027, 3, 4),
            "in two weeks": date(2027, 3, 17),
            "in 3 days": date(2027, 3, 6),
            "Friday": date(2027, 3, 5),
            "next Friday": date(2027, 3, 12),
            "this Monday": None,
            "May 4, 2027": date(2027, 5, 4),
            "4 May 2027": date(2027, 5, 4),
            "2027-02-30": None,
            "03/04/2027": None,
            "soon": None,
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(resolve_due_date(phrase, today), expected)

    @patch("ai_handler.urlopen")
    def test_requires_date_evidence_in_notes(self, request):
        response = {
            "summary": "Send the report.",
            "project": None,
            "actions": [{"title": "Send report", "owner": None, "due_date": "2027-01-01",
                         "priority": "medium", "due_text": "2027-01-01"}],
        }
        request.return_value = io.BytesIO(json.dumps({"message": {"content": json.dumps(response)}}).encode())
        self.assertIsNone(parse_notes("Send the report soon.").actions[0].due_date)
