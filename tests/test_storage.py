"""Exercise local storage with a temporary database and prepared samples."""

import tempfile
import unittest
from pathlib import Path

import database as db
from sample_preview import SAMPLES, load_sample


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_path = db.DB_PATH
        db.DB_PATH = Path(self.temp.name) / "test.db"
        db.init_db()

    def tearDown(self):
        db.DB_PATH = self.original_path
        self.temp.cleanup()

    def test_samples_save_across_connections(self):
        for name in SAMPLES:
            body, extraction = load_sample(name)
            db.save_note(body, extraction)
        self.assertEqual(len(db.list_notes()), 3)
        self.assertEqual(len(db.list_tasks()), 6)
        self.assertTrue(any(t["owner"] is None and t["due_date"] is None for t in db.list_tasks()))

    def test_update_and_delete(self):
        body, extraction = load_sample("Team meeting")
        note_id = db.save_note(body, extraction)
        task = db.list_tasks()[0]
        db.update_task(task["id"], "Updated task", None, None, "high", True)
        updated = db.list_tasks()[0]
        self.assertEqual(updated["title"], "Updated task")
        self.assertEqual(updated["completed"], 1)
        db.delete_note(note_id)
        self.assertEqual(db.list_tasks(), [])
        self.assertEqual(db.list_notes(), [])


if __name__ == "__main__":
    unittest.main()
