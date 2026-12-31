import json
import tempfile
import unittest
from pathlib import Path

import database as db
from sample_preview import load_sample
from workspace_backup import export_backup, parse_backup, restore_backup


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.original = db.DB_PATH
        db.DB_PATH = Path(self.folder.name) / "test.db"
        db.init_db()
        self.profile = db.create_profile("Alex", "Team")
        body, extraction = load_sample("Team meeting")
        self.note = db.save_note(self.profile, body, extraction, "meeting.pdf")

    def tearDown(self):
        db.DB_PATH = self.original
        self.folder.cleanup()

    def test_restore_note_preserves_individually_deleted_tasks(self):
        task = db.list_tasks(self.profile)[0]
        db.delete_task(self.profile, task["id"])
        db.delete_note(self.profile, self.note)
        self.assertEqual(db.list_notes(self.profile), [])
        self.assertFalse(db.restore_deleted(self.profile, "task", task["id"]))
        self.assertTrue(db.restore_deleted(self.profile, "note", self.note))
        self.assertEqual(len(db.list_tasks(self.profile)), 1)
        self.assertTrue(db.restore_deleted(self.profile, "task", task["id"]))
        self.assertEqual(len(db.list_tasks(self.profile)), 2)

    def test_restore_is_scoped_to_workspace(self):
        other = db.create_profile("Other")
        db.delete_note(self.profile, self.note)
        self.assertEqual(db.list_trash(other), ([], []))
        self.assertFalse(db.restore_deleted(other, "note", self.note))

    def test_permanent_deletion_requires_trash_and_correct_workspace(self):
        other = db.create_profile("Other")
        self.assertFalse(db.purge_deleted(self.profile, "note", self.note))
        db.delete_note(self.profile, self.note)
        self.assertFalse(db.purge_deleted(other, "note", self.note))
        self.assertTrue(db.purge_deleted(self.profile, "note", self.note))
        self.assertFalse(db.restore_deleted(self.profile, "note", self.note))
        self.assertEqual(db.list_tasks(self.profile), [])

    def test_backup_round_trip_creates_new_workspace_and_excludes_trash(self):
        tasks = db.list_tasks(self.profile)
        db.update_task(self.profile, tasks[0]["id"], tasks[0]["title"], tasks[0]["owner"],
                       tasks[0]["due_date"], tasks[0]["priority"], True)
        db.delete_task(self.profile, tasks[1]["id"])
        data = export_backup(self.profile)
        backup = parse_backup(data)
        self.assertEqual(len(backup.notes[0].tasks), 1)
        restored = restore_backup(data, "Alex copy")
        self.assertEqual(db.list_notes(restored)[0]["source_name"], "meeting.pdf")
        self.assertTrue(db.list_tasks(restored)[0]["completed"])
        self.assertEqual(len(db.list_trash(self.profile)[1]), 1)
        self.assertEqual(db.list_trash(restored), ([], []))

    def test_invalid_backup_and_duplicate_name_do_not_write(self):
        data = json.loads(export_backup(self.profile))
        data["version"] = 99
        with self.assertRaises(ValueError):
            restore_backup(json.dumps(data).encode(), "Invalid")
        with self.assertRaises(ValueError):
            restore_backup(export_backup(self.profile), "Alex")
        self.assertEqual(len(db.list_profiles()), 1)
