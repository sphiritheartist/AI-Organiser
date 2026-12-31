"""Check the sample review and save flow without calling the API."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import database as db
from ai_handler import ExtractionError
from sample_preview import load_sample
from workspace_backup import export_backup
from ai_handler import NoteExtraction
from evaluation_service import run_benchmark


class CaptureTests(unittest.TestCase):
    def test_performance_report_can_be_generated_and_viewed(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                app.session_state["workspace_tab"] = "AI performance"
                app.run()
                report = run_benchmark(["local"], ["Ideas and completed work only"],
                    extractor=lambda notes, model: NoteExtraction(summary="No tasks", project=None, actions=[]))
                with patch("evaluation_service.REPORT_DIR", Path(folder) / "reports"), \
                     patch("evaluation_service.run_benchmark", return_value=report):
                    next(b for b in app.button if b.label == "Run evaluation").click().run()
                self.assertFalse(app.exception)
                self.assertTrue((Path(folder) / "reports").exists())
            finally:
                db.DB_PATH = original_path

    def test_guide_navigation_and_dismissal_persist(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Start capturing").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["workspace_tab"], "Capture notes")
                next(b for b in app.button if b.label == "Dismiss guide").click().run()
                self.assertTrue(db.list_profiles()[0]["guide_dismissed"])
                next(b for b in app.button if b.label == "Show getting started guide").click().run()
                self.assertFalse(db.list_profiles()[0]["guide_dismissed"])
                self.assertEqual(app.session_state["workspace_tab"], "Dashboard")
            finally:
                db.DB_PATH = original_path

    def test_guide_marks_plan_seen_after_first_saved_note(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                next(b for b in app.button if b.label == "Open daily plan after saving").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["workspace_tab"], "Daily plan")
                self.assertTrue(db.list_profiles()[0]["guide_plan_seen"])
            finally:
                db.DB_PATH = original_path

    def test_deleted_note_can_be_undone(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                next(c for c in app.checkbox if c.label == "Confirm deletion of note and its tasks").check().run()
                next(b for b in app.button if b.label == "Delete note").click().run()
                self.assertEqual(db.list_notes(self.profile_id), [])
                next(b for b in app.button if b.label == "Undo deletion").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(len(db.list_notes(self.profile_id)), 1)
                self.assertEqual(len(db.list_tasks(self.profile_id)), 2)
            finally:
                db.DB_PATH = original_path

    def test_backup_restore_creates_separate_workspace(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                app.file_uploader[0].upload("backup.json", export_backup(self.profile_id), "application/json").run()
                next(f for f in app.text_input if f.label == "New workspace name").set_value("Restored")
                next(b for b in app.button if b.label == "Create restored workspace").click().run()
                self.assertFalse(app.exception)
                restored = next(p for p in db.list_profiles() if p["name"] == "Restored")
                self.assertEqual(len(db.list_notes(restored["id"])), 1)
                self.assertEqual(len(db.list_notes(self.profile_id)), 1)
            finally:
                db.DB_PATH = original_path

    def test_restore_from_welcome_screen(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "source.db"
                db.init_db()
                profile = db.create_profile("Alex")
                body, extraction = load_sample("Team meeting")
                db.save_note(profile, body, extraction)
                backup = export_backup(profile)
                db.DB_PATH = Path(folder) / "fresh.db"
                app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=10).run()
                app.file_uploader[0].upload("backup.json", backup, "application/json").run()
                next(b for b in app.button if b.label == "Create restored workspace").click().run()
                self.assertFalse(app.exception)
                restored = app.session_state["active_profile"]
                self.assertEqual(len(db.list_tasks(restored)), 2)
            finally:
                db.DB_PATH = original_path

    def test_duplicate_requires_explicit_override(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                self.assertEqual(len(db.list_notes(self.profile_id)), 1)
                self.assertTrue(any("duplicate" in w.value.lower() for w in app.warning))
                next(c for c in app.checkbox if c.label == "Allow possible duplicate tasks").check()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(len(db.list_notes(self.profile_id)), 2)
            finally:
                db.DB_PATH = original_path

    def test_reextract_revises_existing_note_without_duplicate_tasks(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                _, extraction = load_sample("Team meeting")
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                task = db.list_tasks(self.profile_id)[0]
                db.update_task(self.profile_id, task["id"], task["title"], task["owner"], task["due_date"], task["priority"], True)
                next(b for b in app.button if b.label == "Edit note").click().run()
                next(f for f in app.text_area if f.label == "Original note").set_value("Revised meeting notes")
                with patch("ai_handler.parse_notes", return_value=extraction):
                    next(b for b in app.button if b.label == "Extract revised note").click().run()
                next(c for c in app.checkbox if c.label == "I checked any flagged actions against the note").check()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(len(db.list_notes(self.profile_id)), 1)
                self.assertEqual(db.list_notes(self.profile_id)[0]["body"], "Revised meeting notes")
                tasks = db.list_tasks(self.profile_id)
                self.assertEqual(len(tasks), 2)
                self.assertTrue(next(t for t in tasks if t["id"] == task["id"])["completed"])
            finally:
                db.DB_PATH = original_path

    def test_retry_extraction_keeps_original_input(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                _, result = load_sample("Team meeting")
                with patch("ai_handler.parse_notes", side_effect=[ExtractionError("Try again"), result]) as parse:
                    next(f for f in app.text_area if f.label == "Paste meeting notes or a transcript").set_value("Send report")
                    next(b for b in app.button if b.label == "Extract with AI").click().run()
                    next(b for b in app.button if b.label == "Retry extraction").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(parse.call_count, 2)
                self.assertEqual(parse.call_args.args, ("Send report",))
                self.assertNotIn("extraction_failure", app.session_state)
                self.assertIn("draft", app.session_state)
            finally:
                db.DB_PATH = original_path

    def test_edit_saved_summary(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                next(b for b in app.button if b.label == "Edit summary").click().run()
                next(f for f in app.text_area if f.label == "Note summary").set_value("Updated summary")
                next(b for b in app.button if b.label == "Save summary").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(db.list_notes(self.profile_id)[0]["summary"], "Updated summary")
            finally:
                db.DB_PATH = original_path

    def test_audio_transcript_can_be_reviewed_before_extraction(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(r for r in app.radio if r.label == "Input type").set_value("Audio recording").run()
                app.file_uploader[0].upload("memo.wav", b"audio", "audio/wav")
                with patch("audio_reader.transcribe_audio", return_value="Send the report."):
                    next(b for b in app.button if b.label == "Transcribe audio").click().run()
                next(f for f in app.text_area if f.label == "Transcript").set_value("Maya will send the report.")
                _, extraction = load_sample("Team meeting")
                with patch("ai_handler.parse_notes", return_value=extraction) as parse:
                    next(b for b in app.button if b.label == "Extract actions from transcript").click().run()
                parse.assert_called_once_with("Maya will send the report.")
                next(c for c in app.checkbox if c.label == "I checked any flagged actions against the note").check()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                note = db.list_notes(self.profile_id)[0]
                self.assertEqual(note["body"], "Maya will send the report.")
                self.assertEqual(note["source_name"], "memo.wav")
            finally:
                db.DB_PATH = original_path

    def open_workspace(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=10).run()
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
                next(b for b in app.button if b.label == "Load example").click().run()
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

    def test_uploaded_transcript_uses_review_and_save(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                _, extraction = load_sample("Voice transcript")
                next(r for r in app.radio if r.label == "Input type").set_value("PDF or text file").run()
                app.file_uploader[0].upload("voice.txt", b"Priya will confirm the venue.", "text/plain")
                with patch("ai_handler.parse_notes", return_value=extraction) as parse:
                    next(b for b in app.button if b.label == "Extract uploaded document").click().run()
                self.assertFalse(app.exception)
                parse.assert_called_once_with("Priya will confirm the venue.")
                next(c for c in app.checkbox if c.label == "I checked any flagged actions against the note").check()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                note = db.list_notes(self.profile_id)[0]
                self.assertEqual(note["source_name"], "voice.txt")
                self.assertEqual(note["body"], "Priya will confirm the venue.")
            finally:
                db.DB_PATH = original_path

    def test_add_missing_action_before_saving(self):
        original_path = db.DB_PATH
        with tempfile.TemporaryDirectory() as folder:
            try:
                db.DB_PATH = Path(folder) / "test.db"
                app = self.open_workspace()
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Add another action").click().run()
                tasks = [field for field in app.text_input if field.label == "Task"]
                tasks[-1].set_value("Prepare release notes")
                next(c for c in app.checkbox if c.label == "I checked any flagged actions against the note").check()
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
                next(b for b in app.button if b.label == "Load example").click().run()
                next(b for b in app.button if b.label == "Save note and actions").click().run()
                self.assertFalse(app.exception)
                self.assertNotIn("draft", app.session_state)
                self.assertEqual(len(db.list_notes(self.profile_id)), 1)
                self.assertEqual(len(db.list_tasks(self.profile_id)), 2)
            finally:
                db.DB_PATH = original_path
