import unittest
from datetime import date

from dashboard import task_metrics


class DashboardTests(unittest.TestCase):
    def test_counts_only_open_due_tasks(self):
        tasks = [
            {"completed": 0, "due_date": "2027-01-01"},
            {"completed": 0, "due_date": "2027-01-02"},
            {"completed": 1, "due_date": "2026-12-31"},
            {"completed": 0, "due_date": None},
        ]
        self.assertEqual(task_metrics(tasks, date(2027, 1, 2)),
                         {"open": 3, "completed": 1, "overdue": 1, "due_today": 1})
