import csv
import io
import unittest
from datetime import date

from task_tracker import filter_tasks, tasks_csv


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.tasks = [
            {"id": 1, "title": "Send report", "owner": "Sam", "due_date": "2027-01-01",
             "priority": "high", "completed": 0, "project": "Atlas"},
            {"id": 2, "title": "Book room", "owner": None, "due_date": None,
             "priority": "low", "completed": 1, "project": None},
        ]

    def test_filters_combine(self):
        result = filter_tasks(self.tasks, "Due", "high", "Atlas", date(2027, 1, 2))
        self.assertEqual([task["id"] for task in result], [1])
        self.assertEqual(filter_tasks(self.tasks, "Open", "low"), [])
        self.assertEqual(filter_tasks(self.tasks, "Completed", project="Unassigned")[0]["id"], 2)

    def test_csv_exports_only_selected_rows(self):
        rows = list(csv.DictReader(io.StringIO(tasks_csv(self.tasks[:1]))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Send report")
        self.assertNotIn("id", rows[0])
