"""Exercise local storage with a temporary database and prepared samples."""

import tempfile
import unittest
import sqlite3
from contextlib import closing
from pathlib import Path

import database as db
from sample_preview import SAMPLES, load_sample


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_path = db.DB_PATH
        db.DB_PATH = Path(self.temp.name) / "test.db"
        db.init_db()
        self.profile_id = db.create_profile("Test user")

    def tearDown(self):
        db.DB_PATH = self.original_path
        self.temp.cleanup()

    def test_samples_save_across_connections(self):
        for name in SAMPLES:
            body, extraction = load_sample(name)
            db.save_note(self.profile_id, body, extraction)
        self.assertEqual(len(db.list_notes(self.profile_id)), 3)
        self.assertEqual(len(db.list_tasks(self.profile_id)), 6)
        self.assertTrue(any(t["owner"] is None and t["due_date"] is None for t in db.list_tasks(self.profile_id)))

    def test_update_and_delete(self):
        body, extraction = load_sample("Team meeting")
        note_id = db.save_note(self.profile_id, body, extraction)
        task = db.list_tasks(self.profile_id)[0]
        db.update_task(self.profile_id, task["id"], "Updated task", None, None, "high", True)
        updated = db.list_tasks(self.profile_id)[0]
        self.assertEqual(updated["title"], "Updated task")
        self.assertEqual(updated["completed"], 1)
        db.delete_note(self.profile_id, note_id)
        self.assertEqual(db.list_tasks(self.profile_id), [])
        self.assertEqual(db.list_notes(self.profile_id), [])

    def test_profiles_have_separate_workspaces(self):
        other = db.create_profile("Other user")
        body, extraction = load_sample("Team meeting")
        note_id = db.save_note(self.profile_id, body, extraction)
        task_id = db.list_tasks(self.profile_id)[0]["id"]
        self.assertEqual(db.list_notes(other), [])
        self.assertEqual(db.list_tasks(other), [])
        db.update_task(other, task_id, "Changed", None, None, "low", True)
        db.delete_task(other, task_id)
        db.delete_note(other, note_id)
        self.assertEqual(len(db.list_tasks(self.profile_id)), 2)
        self.assertNotEqual(db.list_tasks(self.profile_id)[0]["title"], "Changed")

    def test_duplicate_name_is_rejected(self):
        with self.assertRaises(ValueError):
            db.create_profile("test USER")

    def test_document_source_is_saved(self):
        body, extraction = load_sample("Team meeting")
        db.save_note(self.profile_id, body, extraction, "meeting.pdf")
        self.assertEqual(db.list_notes(self.profile_id)[0]["source_name"], "meeting.pdf")

    def test_summary_update_is_scoped_and_validated(self):
        body, extraction = load_sample("Team meeting")
        note_id = db.save_note(self.profile_id, body, extraction)
        other = db.create_profile("Other user")
        self.assertFalse(db.update_note_summary(other, note_id, "Other summary"))
        with self.assertRaises(ValueError):
            db.update_note_summary(self.profile_id, note_id, "  ")
        self.assertTrue(db.update_note_summary(self.profile_id, note_id, " Revised summary "))
        self.assertEqual(db.list_notes(self.profile_id)[0]["summary"], "Revised summary")
        self.assertEqual(len(db.list_tasks(self.profile_id)), 2)

    def test_legacy_notes_are_preserved_on_migration(self):
        with closing(sqlite3.connect(db.DB_PATH)) as connection:
            connection.executescript("""
                DROP TABLE tasks;
                DROP TABLE notes;
                CREATE TABLE notes (
                    id INTEGER PRIMARY KEY, body TEXT NOT NULL, summary TEXT NOT NULL,
                    project TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                INSERT INTO notes (body, summary) VALUES ('Old note', 'Old summary');
            """)
        db.init_db()
        previous = next(p for p in db.list_profiles() if p["name"] == "Previous workspace")
        self.assertEqual(db.list_notes(previous["id"])[0]["body"], "Old note")
        db.init_db()
        self.assertEqual(len(db.list_notes(previous["id"])), 1)


if __name__ == "__main__":
    unittest.main()
