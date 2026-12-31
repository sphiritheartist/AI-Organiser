"""SQLite storage for notes and their action items."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from review_checks import normalize_title

DB_PATH = Path(__file__).with_name("organiser.db")


@contextmanager
def connection():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        with db:
            yield db
    finally:
        db.close()


def init_db():
    with connection() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                role TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY,
                body TEXT NOT NULL,
                summary TEXT NOT NULL,
                project TEXT,
                source_name TEXT,
                profile_id INTEGER REFERENCES profiles(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY,
                note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                owner TEXT,
                due_date TEXT,
                priority TEXT NOT NULL CHECK(priority IN ('low','medium','high')),
                completed INTEGER NOT NULL DEFAULT 0
            );
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(notes)")}
        if "profile_id" not in columns:
            db.execute("ALTER TABLE notes ADD COLUMN profile_id INTEGER REFERENCES profiles(id)")
        if "source_name" not in columns:
            db.execute("ALTER TABLE notes ADD COLUMN source_name TEXT")
        if "deleted_at" not in columns:
            db.execute("ALTER TABLE notes ADD COLUMN deleted_at TEXT")
        task_columns = {row["name"] for row in db.execute("PRAGMA table_info(tasks)")}
        if "deleted_at" not in task_columns:
            db.execute("ALTER TABLE tasks ADD COLUMN deleted_at TEXT")
        profile_columns = {row["name"] for row in db.execute("PRAGMA table_info(profiles)")}
        for column in ("guide_dismissed", "guide_plan_seen"):
            if column not in profile_columns:
                db.execute(f"ALTER TABLE profiles ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0")
        if db.execute("SELECT 1 FROM notes WHERE profile_id IS NULL LIMIT 1").fetchone():
            db.execute("INSERT OR IGNORE INTO profiles (name) VALUES (?)", ("Previous workspace",))
            profile = db.execute("SELECT id FROM profiles WHERE name = ? COLLATE NOCASE",
                                 ("Previous workspace",)).fetchone()
            db.execute("UPDATE notes SET profile_id = ? WHERE profile_id IS NULL", (profile["id"],))
        db.execute("CREATE INDEX IF NOT EXISTS notes_profile_idx ON notes(profile_id)")


def list_profiles():
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM profiles ORDER BY name COLLATE NOCASE")]


def create_profile(name, role=None):
    name = name.strip()
    if not name or len(name) > 80:
        raise ValueError("Enter a name of up to 80 characters.")
    with connection() as db:
        try:
            cursor = db.execute("INSERT INTO profiles (name, role) VALUES (?, ?)",
                                (name, (role or "").strip() or None))
        except sqlite3.IntegrityError as exc:
            raise ValueError("A profile with that name already exists. Choose it from the list.") from exc
        return cursor.lastrowid


def set_guide_dismissed(profile_id, dismissed):
    with connection() as db:
        db.execute("UPDATE profiles SET guide_dismissed=? WHERE id=?", (int(dismissed), profile_id))


def mark_guide_plan_seen(profile_id):
    with connection() as db:
        db.execute("UPDATE profiles SET guide_plan_seen=1 WHERE id=?", (profile_id,))


def save_note(profile_id, body, extraction, source_name=None):
    with connection() as db:
        cursor = db.execute(
            "INSERT INTO notes (profile_id, body, summary, project, source_name) VALUES (?, ?, ?, ?, ?)",
            (profile_id, body, extraction.summary, extraction.project, source_name),
        )
        note_id = cursor.lastrowid
        db.executemany(
            "INSERT INTO tasks (note_id, title, owner, due_date, priority) VALUES (?, ?, ?, ?, ?)",
            [(note_id, a.title, a.owner, a.due_date.isoformat() if a.due_date else None, a.priority)
             for a in extraction.actions],
        )
        return note_id


def revise_note(profile_id, note_id, body, extraction, task_links=None):
    """Update a note and merge reviewed actions, preserving existing task progress.

    Unmatched existing tasks remain in the tracker for explicit management.
    """
    with connection() as db:
        updated = db.execute(
            "UPDATE notes SET body=?, summary=?, project=? WHERE id=? AND profile_id=? AND deleted_at IS NULL",
            (body, extraction.summary, extraction.project, note_id, profile_id),
        )
        if updated.rowcount != 1:
            raise ValueError("This note no longer exists in the active workspace.")
        existing = list(db.execute("SELECT id, title FROM tasks WHERE note_id=? AND deleted_at IS NULL ORDER BY id", (note_id,)))
        if task_links is not None and len(task_links) != len(extraction.actions):
            raise ValueError("Task links do not match the reviewed actions.")
        for index, action in enumerate(extraction.actions):
            if task_links is None:
                match = next((task for task in existing if normalize_title(task["title"]) == normalize_title(action.title)), None)
            elif task_links[index] is None:
                match = None
            else:
                match = next((task for task in existing if task["id"] == task_links[index]), None)
                if match is None:
                    raise ValueError("A linked task is missing or was selected more than once.")
            values = (action.title, action.owner, action.due_date.isoformat() if action.due_date else None, action.priority)
            if match:
                db.execute("UPDATE tasks SET title=?, owner=?, due_date=?, priority=? WHERE id=?", (*values, match["id"]))
                existing.remove(match)
            else:
                db.execute("INSERT INTO tasks (note_id, title, owner, due_date, priority) VALUES (?, ?, ?, ?, ?)",
                           (note_id, *values))


def list_notes(profile_id):
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM notes WHERE profile_id = ? AND deleted_at IS NULL ORDER BY id DESC", (profile_id,))]


def list_tasks(profile_id):
    with connection() as db:
        return [dict(row) for row in db.execute("""
            SELECT tasks.*, notes.project FROM tasks
            JOIN notes ON notes.id = tasks.note_id WHERE notes.profile_id = ?
            AND notes.deleted_at IS NULL AND tasks.deleted_at IS NULL ORDER BY tasks.id DESC
        """, (profile_id,))]


def update_note_summary(profile_id, note_id, summary):
    summary = summary.strip()
    if not summary:
        raise ValueError("Summary cannot be blank.")
    with connection() as db:
        cursor = db.execute("UPDATE notes SET summary=? WHERE id=? AND profile_id=? AND deleted_at IS NULL",
                            (summary, note_id, profile_id))
        return cursor.rowcount == 1


def update_task(profile_id, task_id, title, owner, due_date, priority, completed):
    with connection() as db:
        db.execute(
            """UPDATE tasks SET title=?, owner=?, due_date=?, priority=?, completed=?
               WHERE id=? AND deleted_at IS NULL AND note_id IN
               (SELECT id FROM notes WHERE profile_id=? AND deleted_at IS NULL)""",
            (title, owner, due_date, priority, int(completed), task_id, profile_id),
        )


def delete_task(profile_id, task_id):
    with connection() as db:
        return db.execute("""UPDATE tasks SET deleted_at=CURRENT_TIMESTAMP WHERE id=? AND deleted_at IS NULL
                          AND note_id IN (SELECT id FROM notes WHERE profile_id=? AND deleted_at IS NULL)""",
                          (task_id, profile_id)).rowcount == 1


def delete_note(profile_id, note_id):
    with connection() as db:
        return db.execute("UPDATE notes SET deleted_at=CURRENT_TIMESTAMP WHERE id=? AND profile_id=? AND deleted_at IS NULL",
                          (note_id, profile_id)).rowcount == 1


def list_trash(profile_id):
    """List deleted notes and individually deleted tasks whose parent is visible."""
    with connection() as db:
        notes = [dict(r) for r in db.execute("SELECT id, summary, deleted_at FROM notes WHERE profile_id=? AND deleted_at IS NOT NULL ORDER BY deleted_at DESC", (profile_id,))]
        tasks = [dict(r) for r in db.execute("""SELECT tasks.id, tasks.title, tasks.deleted_at FROM tasks
            JOIN notes ON notes.id=tasks.note_id WHERE notes.profile_id=? AND notes.deleted_at IS NULL
            AND tasks.deleted_at IS NOT NULL ORDER BY tasks.deleted_at DESC""", (profile_id,))]
        return notes, tasks


def restore_deleted(profile_id, kind, item_id):
    with connection() as db:
        if kind == "note":
            return db.execute("UPDATE notes SET deleted_at=NULL WHERE id=? AND profile_id=? AND deleted_at IS NOT NULL",
                              (item_id, profile_id)).rowcount == 1
        if kind == "task":
            return db.execute("""UPDATE tasks SET deleted_at=NULL WHERE id=? AND deleted_at IS NOT NULL AND note_id IN
                (SELECT id FROM notes WHERE profile_id=? AND deleted_at IS NULL)""", (item_id, profile_id)).rowcount == 1
        raise ValueError("Unknown item type.")


def purge_deleted(profile_id, kind, item_id):
    """Permanently remove an already-deleted item from this workspace."""
    with connection() as db:
        if kind == "note":
            return db.execute("DELETE FROM notes WHERE id=? AND profile_id=? AND deleted_at IS NOT NULL",
                              (item_id, profile_id)).rowcount == 1
        if kind == "task":
            return db.execute("""DELETE FROM tasks WHERE id=? AND deleted_at IS NOT NULL AND note_id IN
                (SELECT id FROM notes WHERE profile_id=? AND deleted_at IS NULL)""", (item_id, profile_id)).rowcount == 1
        raise ValueError("Unknown item type.")


def export_workspace(profile_id):
    """Read a consistent snapshot of the active workspace, excluding the recycle bin."""
    with connection() as db:
        db.execute("BEGIN")
        profile = db.execute("SELECT name, role FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if not profile:
            raise ValueError("Workspace not found.")
        notes = []
        for row in db.execute("SELECT * FROM notes WHERE profile_id=? AND deleted_at IS NULL ORDER BY id", (profile_id,)):
            note = {key: row[key] for key in ("body", "summary", "project", "source_name", "created_at")}
            note["tasks"] = [dict(task) for task in db.execute("""SELECT title, owner, due_date, priority, completed
                FROM tasks WHERE note_id=? AND deleted_at IS NULL ORDER BY id""", (row["id"],))]
            notes.append(note)
        return {"format": "ai-organiser-workspace", "version": 1, "profile": dict(profile), "notes": notes}


def import_workspace(name, data):
    """Import validated backup data into a new workspace in one transaction."""
    name = name.strip()
    if not name or len(name) > 80:
        raise ValueError("Enter a workspace name of up to 80 characters.")
    with connection() as db:
        try:
            cursor = db.execute("INSERT INTO profiles (name, role) VALUES (?, ?)", (name, data["profile"]["role"]))
        except sqlite3.IntegrityError as exc:
            raise ValueError("A workspace with that name already exists. Choose another name.") from exc
        profile_id = cursor.lastrowid
        for note in data["notes"]:
            cursor = db.execute("""INSERT INTO notes (profile_id, body, summary, project, source_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?)""", (profile_id, note["body"], note["summary"], note["project"],
                                                note["source_name"], note["created_at"]))
            note_id = cursor.lastrowid
            db.executemany("INSERT INTO tasks (note_id, title, owner, due_date, priority, completed) VALUES (?, ?, ?, ?, ?, ?)",
                           [(note_id, t["title"], t["owner"], t["due_date"], t["priority"], int(t["completed"]))
                            for t in note["tasks"]])
        return profile_id
