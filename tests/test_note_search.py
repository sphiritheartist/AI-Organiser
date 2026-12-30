import unittest

from note_search import search_notes


class NoteSearchTests(unittest.TestCase):
    def test_searches_body_summary_and_project(self):
        notes = [
            {"id": 1, "body": "Send the report", "summary": "Planning", "project": "Atlas"},
            {"id": 2, "body": "Book a room", "summary": "Team meeting", "project": None},
        ]
        self.assertEqual(search_notes(notes, "ATLAS report"), notes[:1])
        self.assertEqual(search_notes(notes, "meeting", "General"), notes[1:])
        self.assertEqual(search_notes(notes, "missing"), [])
