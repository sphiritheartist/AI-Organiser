"""AI Organiser: review notes, track tasks and plan the day."""

from datetime import date
from uuid import uuid4

import streamlit as st

import database as db
from dashboard import render_dashboard
from ai_handler import ActionItem, ExtractionError, NoteExtraction, parse_notes
from sample_preview import SAMPLES, load_sample

st.set_page_config(page_title="AI Organiser", page_icon="🗂️", layout="wide")
db.init_db()
st.title("AI Organiser")
st.caption("Turn rough notes into a reviewed, persistent action plan.")
if st.session_state.pop("saved_notice", False):
    st.success("Note and actions saved.")

overview, capture, tracker, planner, history = st.tabs(
    ["Dashboard", "Capture notes", "Task tracker", "Daily plan", "Note history"]
)

with overview:
    render_dashboard(db.list_tasks(), db.list_notes())

with capture:
    st.subheader("Capture notes")
    with st.expander("Try a sample without an API key"):
        sample = st.selectbox("Sample scenario", list(SAMPLES))
        if st.button("Preview sample extraction"):
            sample_body, sample_result = load_sample(sample)
            st.session_state["draft"] = (sample_body, sample_result, uuid4().hex)
            st.info("Showing a prepared example. No AI request was made.")
    with st.form("capture_form"):
        body = st.text_area("Paste meeting notes or a transcript", height=220)
        submitted = st.form_submit_button("Extract with AI")
    if submitted:
        st.session_state.pop("draft", None)
        if not body.strip():
            st.warning("Enter some notes first.")
        else:
            try:
                with st.spinner("Extracting actions…"):
                    result = parse_notes(body)
                st.session_state["draft"] = (body, result, uuid4().hex)
            except ValueError as exc:
                st.error(str(exc))
            except ExtractionError as exc:
                st.error(str(exc))

    if "draft" in st.session_state:
        original, extracted, key = st.session_state["draft"]
        st.subheader("Review extraction")
        st.caption("Check the summary, owners and dates before saving.")
        with st.form(f"review_{key}"):
            summary = st.text_area("Summary", value=extracted.summary)
            project = st.text_input("Project (optional)", value=extracted.project or "")
            edited = []
            for i, action in enumerate(extracted.actions):
                st.markdown(f"**Action {i + 1}**")
                title = st.text_input("Task", value=action.title, key=f"{key}_title_{i}")
                owner = st.text_input("Owner (optional)", value=action.owner or "", key=f"{key}_owner_{i}")
                due = st.date_input("Due date (optional)", value=action.due_date, key=f"{key}_due_{i}")
                priority = st.selectbox("Priority", ["low", "medium", "high"],
                                        index=["low", "medium", "high"].index(action.priority),
                                        key=f"{key}_priority_{i}")
                keep = st.checkbox("Include this action", value=True, key=f"{key}_keep_{i}")
                if keep:
                    edited.append((title, owner, due, priority))
            save = st.form_submit_button("Save note and actions")
        if save:
            if not summary.strip() or any(not row[0].strip() for row in edited):
                st.error("Summary and included task titles cannot be blank.")
            else:
                extraction = NoteExtraction(
                    summary=summary.strip(), project=project.strip() or None,
                    actions=[ActionItem(title=t.strip(), owner=o.strip() or None, due_date=d, priority=p)
                             for t, o, d, p in edited],
                )
                db.save_note(original, extraction)
                del st.session_state["draft"]
                st.session_state["saved_notice"] = True
                st.rerun()
        if st.button("Discard draft"):
            del st.session_state["draft"]
            st.rerun()

with tracker:
    st.subheader("Action items")
    tasks = db.list_tasks()
    col1, col2 = st.columns(2)
    status = col1.selectbox("Status", ["All", "Open", "Due", "Completed"])
    priority_filter = col2.selectbox("Priority", ["All", "high", "medium", "low"])
    today = date.today().isoformat()
    visible = [
        t for t in tasks
        if (priority_filter == "All" or t["priority"] == priority_filter)
        and (status == "All"
             or status == "Open" and not t["completed"]
             or status == "Completed" and t["completed"]
             or status == "Due" and not t["completed"] and t["due_date"] and t["due_date"] <= today)
    ]
    if not visible:
        st.info("No matching tasks yet.")
    for task in visible:
        with st.expander(f"{'✓ ' if task['completed'] else ''}{task['title']} · {task['priority']}"):
            st.caption(f"Project: {task['project'] or 'Unassigned'}")
            with st.form(f"task_{task['id']}"):
                title = st.text_input("Task", task["title"])
                owner = st.text_input("Owner", task["owner"] or "")
                due = st.date_input("Due date", date.fromisoformat(task["due_date"]) if task["due_date"] else None)
                priority = st.selectbox("Priority", ["low", "medium", "high"],
                                        index=["low", "medium", "high"].index(task["priority"]))
                completed = st.checkbox("Completed", bool(task["completed"]))
                update = st.form_submit_button("Update task")
            if update:
                if not title.strip():
                    st.error("Task title cannot be blank.")
                else:
                    db.update_task(task["id"], title.strip(), owner.strip() or None,
                                   due.isoformat() if due else None, priority, completed)
                    st.rerun()
            confirm = st.checkbox("Confirm deletion", key=f"delete_confirm_{task['id']}")
            if st.button("Delete task", key=f"delete_{task['id']}", disabled=not confirm):
                db.delete_task(task["id"])
                st.rerun()

with planner:
    st.subheader("Daily plan")
    plan_date = st.date_input("Plan for", date.today(), key="plan_date").isoformat()
    due_tasks = [t for t in db.list_tasks()
                 if not t["completed"] and t["due_date"] and t["due_date"] <= plan_date]
    due_tasks.sort(key=lambda t: (t["due_date"], {"high": 0, "medium": 1, "low": 2}[t["priority"]]))
    st.caption("Open tasks due on or before the selected date, ordered by date and priority.")
    if not due_tasks:
        st.info("Nothing due. Add dates in the tracker to include tasks here.")
    for task in due_tasks:
        st.write(f"**{task['title']}** · {task['priority']} · {task['due_date']} · {task['owner'] or 'Unassigned'}")

with history:
    st.subheader("Saved notes")
    notes = db.list_notes()
    if not notes:
        st.info("Saved notes will appear here.")
    for note in notes:
        with st.expander(f"Note {note['id']} · {note['project'] or 'General'} · {note['created_at']}"):
            st.write(note["summary"])
            st.text(note["body"])
            confirm = st.checkbox("Confirm deletion of note and its tasks", key=f"note_confirm_{note['id']}")
            if st.button("Delete note", key=f"note_delete_{note['id']}", disabled=not confirm):
                db.delete_note(note["id"])
                st.rerun()
