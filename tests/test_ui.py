"""Check the sample review and save flow without calling the API."""
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

import database as db


class CaptureTests(unittest.TestCase):
    def open_workspace(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
        next(field for field in app.text_input if field.label == "Your name").set_value("Alex")
        next(b for b in app.button if b.label == "Create my workspace").click().run()
        self.profile_id = db.list_profiles()[0]["id"]
        return app

    def test_switch_and_reopen_workspaces(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Preview sample extraction").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                next(b for b in app.button if b.label == "Switch workspace").click().run()
                next(f for f in app.text_input if f.label == "Your name").set_value("Jamie")
                next(b for b in app.button if b.label == "Create my workspace").click().run()
                self.assertFalse(app.exception)
                jamie = next(p for p in db.list_profiles() if p["name"] == "Jamie")
                self.assertEqual(db.list_notes(jamie["id"]), [])
                next(b for b in app.button if b.label == "Switch workspace").click().run()
                next(b for b in app.button if b.label == "Open workspace").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["active_profile"], self.profile_id)
                self.assertEqual(len(db.list_notes(self.profile_id)), 1)
            finally:
                db.DB_PATH = original_path

    def test_add_missing_action_before_saving(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Preview sample extraction").click().run()
                next(b for b in app.button if b.label == "Add another action").click().run()
                tasks = [field for field in app.text_input if field.label == "Task"]
                tasks[-1].set_value("Prepare release notes")
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                self.assertFalse(app.exception)
                self.assertIn("Prepare release notes", [task["title"] for task in db.list_tasks(self.profile_id)])
            finally:
                db.DB_PATH = original_path

    def test_preview_and_save_clears_draft(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Preview sample extraction").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                self.assertFalse(app.exception)
                self.assertNotIn("draft", app.session_state)
                self.assertEqual(len(db.list_notes(self.profile_id)), 1)
                self.assertEqual(len(db.list_tasks(self.profile_id)), 2)
            finally:
                db.DB_PATH = original_path
