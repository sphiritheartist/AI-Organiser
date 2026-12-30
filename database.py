"""SQLite storage for notes and their action items."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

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
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY,
                body TEXT NOT NULL,
                summary TEXT NOT NULL,
                project TEXT,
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


def save_note(body, extraction):
    with connection() as db:
        cursor = db.execute(
            "INSERT INTO notes (body, summary, project) VALUES (?, ?, ?)",
            (body, extraction.summary, extraction.project),
        )
        note_id = cursor.lastrowid
        db.executemany(
            "INSERT INTO tasks (note_id, title, owner, due_date, priority) VALUES (?, ?, ?, ?, ?)",
            [(note_id, a.title, a.owner, a.due_date.isoformat() if a.due_date else None, a.priority)
             for a in extraction.actions],
        )
        return note_id


def list_notes():
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM notes ORDER BY id DESC")]


def list_tasks():
    with connection() as db:
        return [dict(row) for row in db.execute("""
            SELECT tasks.*, notes.project FROM tasks
            JOIN notes ON notes.id = tasks.note_id ORDER BY tasks.id DESC
        """)]


def update_task(task_id, title, owner, due_date, priority, completed):
    with connection() as db:
        db.execute(
            "UPDATE tasks SET title=?, owner=?, due_date=?, priority=?, completed=? WHERE id=?",
            (title, owner, due_date, priority, int(completed), task_id),
        )


def delete_task(task_id):
    with connection() as db:
        db.execute("DELETE FROM tasks WHERE id=?", (task_id,))


def delete_note(note_id):
    with connection() as db:
        db.execute("DELETE FROM notes WHERE id=?", (note_id,))
