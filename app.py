"""AI Organiser: review notes, track tasks and plan the day."""

from datetime import date
from uuid import uuid4

import streamlit as st

import database as db
from dashboard import render_dashboard
from note_search import search_notes
from onboarding import TABS, open_tab, render_guide
from performance_view import render_performance
from ai_handler import ActionItem, ExtractionError, NoteExtraction, parse_notes
from audio_reader import transcribe_audio
from document_reader import read_document
from profiles import current_profile, profile_sidebar
from recovery import render_recovery, show_undo
from sample_preview import SAMPLES, load_sample
from source_context import suggest_excerpt
from review_checks import action_warnings, duplicate_matches, normalize_title
from task_tracker import render_tracker


def prepare_draft(body, source_name=None, note_id=None):
    st.session_state.pop("draft", None)
    st.session_state.pop("draft_note_id", None)
    st.session_state.pop("extraction_failure", None)
    if not body.strip():
        st.warning("Enter some notes first.")
        return
    status = st.status("Extracting summary and actions…", expanded=False)
    try:
        result = parse_notes(body)
        st.session_state["draft"] = (body, result, uuid4().hex, source_name)
        if note_id is not None:
            st.session_state["draft_note_id"] = note_id
            st.session_state.pop("editing_full_note", None)
        st.session_state.pop("audio_draft", None)
        status.update(label="Draft ready for review", state="complete")
    except ExtractionError as exc:
        status.update(label="Extraction failed", state="error")
        st.session_state["extraction_failure"] = (body, source_name, str(exc), exc.retryable, exc.code, note_id)
    except ValueError as exc:
        status.update(label="Extraction failed", state="error")
        st.error(str(exc))

st.set_page_config(page_title="AI Organiser", page_icon="🗂️", layout="wide")
db.init_db()
profile = current_profile()
profile_id = profile["id"]
profile_sidebar(profile)
st.title("AI Organiser")
st.caption(f"Welcome, {profile['name']}. Notes → reviewed actions → daily plan")
if st.session_state.pop("saved_notice", False):
    st.success("Note and actions saved.")
    if not profile["guide_dismissed"] and not profile["guide_plan_seen"]:
        st.button("Open daily plan after saving", on_click=open_tab, args=("Daily plan",))
if st.session_state.pop("summary_notice", False):
    st.success("Note summary updated.")
if st.session_state.pop("note_edit_notice", False):
    st.success("Note updated. Existing tasks were kept.")
if notice := st.session_state.pop("recovery_notice", None):
    st.success(notice)
show_undo(profile_id)

overview, capture, tracker, planner, history, recovery, performance = st.tabs(TABS, key="workspace_tab", on_change="rerun")
notes = db.list_notes(profile_id)
if planner.open and notes and not profile["guide_plan_seen"]:
    db.mark_guide_plan_seen(profile_id)

with overview:
    render_guide(profile, notes, "draft" in st.session_state)
    render_dashboard(db.list_tasks(profile_id), notes)

with capture:
    st.subheader("Capture notes")
    st.caption("Paste a transcript or rough notes, then review the proposed actions before saving.")
    with st.expander("Example library"):
        st.caption("Explore prepared examples of the review workflow.")
        sample = st.selectbox("Example scenario", list(SAMPLES))
        if st.button("Load example"):
            st.session_state.pop("extraction_failure", None)
            st.session_state.pop("audio_draft", None)
            sample_body, sample_result = load_sample(sample)
            st.session_state.pop("draft_note_id", None)
            st.session_state["draft"] = (sample_body, sample_result, uuid4().hex, None)
            st.info("Prepared example loaded for review.")
    input_type = st.radio("Input type", ["Paste text", "PDF or text file", "Audio recording"], horizontal=True)
    if input_type == "Paste text":
        with st.form("capture_form"):
            body = st.text_area("Paste meeting notes or a transcript", height=220)
            submitted = st.form_submit_button("Extract with AI")
        if submitted:
            prepare_draft(body)
    if input_type == "PDF or text file":
        with st.form("document_form"):
            document = st.file_uploader("Upload a PDF or text transcript", type=["pdf", "txt"])
            use_ocr = st.checkbox("Read scanned PDF pages with OCR", help="Requires the optional OCR dependencies.")
            st.caption("PDFs and UTF-8 transcripts, up to 20 MB. OCR runs locally on image-only pages.")
            upload = st.form_submit_button("Extract uploaded document")
        if upload:
            if document is None:
                st.warning("Choose a PDF or text file first.")
            else:
                try:
                    status = st.status("Reading document…", expanded=False)
                    text = read_document(document.name, document.getvalue(), use_ocr=use_ocr)
                    status.update(label="Document read", state="complete")
                except ValueError as exc:
                    status.update(label="Document could not be read", state="error")
                    st.error(str(exc))
                else:
                    prepare_draft(text, document.name)
    if input_type == "Audio recording":
        with st.form("audio_form"):
            audio = st.file_uploader("Upload an audio recording", type=["wav", "mp3", "m4a", "ogg", "flac"])
            label_speakers = st.checkbox("Label different speakers", help="Requires the optional speaker models.")
            st.caption("Local transcription supports recordings up to 20 MB and 30 minutes. The first use downloads the speech model.")
            transcribe = st.form_submit_button("Transcribe audio")
        if transcribe:
            if audio is None:
                st.warning("Choose an audio recording first.")
            else:
                try:
                    status = st.status("Transcribing audio locally…", expanded=False)
                    transcript = transcribe_audio(audio.name, audio.getvalue(), label_speakers=label_speakers)
                    st.session_state["audio_draft"] = (transcript, audio.name, uuid4().hex)
                    status.update(label="Transcript ready for review", state="complete")
                except ValueError as exc:
                    status.update(label="Transcription failed", state="error")
                    st.error(str(exc))
    if "audio_draft" in st.session_state:
        transcript, audio_name, audio_key = st.session_state["audio_draft"]
        st.subheader("Review transcript")
        with st.form(f"audio_review_{audio_key}"):
            corrected = st.text_area("Transcript", transcript, height=220)
            extract_audio = st.form_submit_button("Extract actions from transcript")
        if extract_audio and corrected.strip():
            prepare_draft(corrected, audio_name)
            if "draft" in st.session_state:
                st.rerun()
        elif extract_audio:
            st.warning("Enter a transcript first.")
        if st.button("Discard transcript"):
            del st.session_state["audio_draft"]
            st.rerun()

    if "extraction_failure" in st.session_state:
        failed_body, failed_source, message, retryable, code, failed_note_id = st.session_state["extraction_failure"]
        st.error(message)
        st.caption(f"Extraction reference · {code}")
        if retryable and st.button("Retry extraction"):
            prepare_draft(failed_body, failed_source, failed_note_id)
            st.rerun()
        if st.button("Dismiss extraction error"):
            del st.session_state["extraction_failure"]
            st.rerun()

    if "draft" in st.session_state:
        original, extracted, key, source_name = st.session_state["draft"]
        note_id = st.session_state.get("draft_note_id")
        st.subheader("Review extraction")
        if note_id is not None:
            st.info("Revising an existing note. Matching task titles keep their completion status. Other saved tasks are kept.")
        if source_name:
            st.caption(f"Source file: {source_name}")
        st.caption("Check the summary, owners and dates. Unclear details can be left blank.")
        saved_tasks = db.list_tasks(profile_id)
        note_tasks = {t["id"]: t for t in saved_tasks if t["note_id"] == note_id} if note_id is not None else {}
        initial_matches = duplicate_matches([a.title for a in extracted.actions], saved_tasks, note_id)
        with st.form(f"review_{key}"):
            summary = st.text_area("Summary", value=extracted.summary)
            project = st.text_input("Project (optional)", value=extracted.project or "")
            edited = []
            task_links = []
            all_actions = []
            for i, action in enumerate(extracted.actions):
                st.markdown(f"**Action {i + 1}**")
                excerpt = suggest_excerpt(action.title, original)
                if excerpt:
                    st.caption("Possible source excerpt — verify against the note")
                    st.text(excerpt)
                else:
                    st.caption("No matching excerpt found. Check this action against the note.")
                for warning in action_warnings(action.title, action.owner, original):
                    st.warning(warning)
                if initial_matches[i]:
                    st.warning("Possible duplicate of " + ", ".join(m["title"] for m in initial_matches[i]))
                title = st.text_input("Task", value=action.title, key=f"{key}_title_{i}")
                owner = st.text_input("Owner (optional)", value=action.owner or "", key=f"{key}_owner_{i}")
                due = st.date_input("Due date (optional)", value=action.due_date, key=f"{key}_due_{i}")
                priority = st.selectbox("Priority", ["low", "medium", "high"],
                                        index=["low", "medium", "high"].index(action.priority),
                                        key=f"{key}_priority_{i}")
                linked_task = None
                if note_id is not None:
                    default_link = next((tid for tid, task in note_tasks.items()
                                         if normalize_title(task["title"]) == normalize_title(action.title)), None)
                    choices = [None, *note_tasks]
                    linked_task = st.selectbox(
                        "Link to saved task", choices, index=choices.index(default_link),
                        format_func=lambda tid: "Add as new" if tid is None else
                        f"{note_tasks[tid]['title']} · #{tid}", key=f"{key}_link_{i}",
                    )
                keep = st.checkbox("Include this action", value=True, key=f"{key}_keep_{i}")
                all_actions.append(ActionItem(title=title, owner=owner or None, due_date=due, priority=priority))
                if keep:
                    edited.append((title, owner, due, priority))
                    task_links.append(linked_task)
            reviewed_flags = st.checkbox("I checked any flagged actions against the note", value=False,
                                         key=f"{key}_reviewed_flags")
            allow_duplicates = st.checkbox("Allow possible duplicate tasks", value=False, key=f"{key}_allow_duplicates")
            add = st.form_submit_button("Add another action")
            save = st.form_submit_button("Save note and actions")
        if add:
            all_actions.append(ActionItem(title="", owner=None, due_date=None, priority="medium"))
            st.session_state["draft"] = (
                original, NoteExtraction(summary=summary, project=project or None, actions=all_actions), key, source_name
            )
            st.rerun()
        if save:
            current_warnings = [f"{title}: {warning}" for title, owner, _, _ in edited
                                for warning in action_warnings(title, owner, original)]
            linked_ids = [tid for tid in task_links if tid is not None]
            matches = duplicate_matches([row[0] for row in edited], saved_tasks, note_id,
                                        task_links if note_id is not None else None)
            if not summary.strip() or any(not row[0].strip() for row in edited):
                st.error("Summary and included task titles cannot be blank.")
            elif len(linked_ids) != len(set(linked_ids)):
                st.error("Each saved task can only be linked once.")
            elif any(matches) and not allow_duplicates:
                st.warning("Possible duplicate tasks found. Remove them or explicitly allow duplicates before saving.")
            elif current_warnings and not reviewed_flags:
                for warning in current_warnings:
                    st.warning(warning)
                st.info("Check the flagged actions and confirm the review before saving.")
            else:
                extraction = NoteExtraction(
                    summary=summary.strip(), project=project.strip() or None,
                    actions=[ActionItem(title=t.strip(), owner=o.strip() or None, due_date=d, priority=p)
                             for t, o, d, p in edited],
                )
                if note_id is None:
                    db.save_note(profile_id, original, extraction, source_name)
                else:
                    try:
                        db.revise_note(profile_id, note_id, original, extraction, task_links)
                    except ValueError as exc:
                        st.error(str(exc))
                        st.stop()
                st.session_state.pop("draft_note_id", None)
                del st.session_state["draft"]
                st.session_state["saved_notice"] = True
                st.rerun()
        if st.button("Discard draft"):
            st.session_state.pop("draft_note_id", None)
            del st.session_state["draft"]
            st.rerun()

with tracker:
    render_tracker(profile_id)

with planner:
    st.subheader("Daily plan")
    plan_date = st.date_input("Plan for", date.today(), key="plan_date").isoformat()
    due_tasks = [t for t in db.list_tasks(profile_id)
                 if not t["completed"] and t["due_date"] and t["due_date"] <= plan_date]
    due_tasks.sort(key=lambda t: (t["due_date"], {"high": 0, "medium": 1, "low": 2}[t["priority"]]))
    st.caption("Open tasks due on or before the selected date, ordered by date and priority.")
    if not due_tasks:
        st.info("Nothing due. Add dates in the tracker to include tasks here.")
    for task in due_tasks:
        st.write(f"**{task['title']}** · {task['priority']} · {task['due_date']} · {task['owner'] or 'Unassigned'}")

with history:
    st.subheader("Saved notes")
    notes = db.list_notes(profile_id)
    search_col, project_col = st.columns([2, 1])
    query = search_col.text_input("Search notes", placeholder="Search text, summary or project")
    projects = sorted({note["project"] or "General" for note in notes})
    project = project_col.selectbox("Note project", [None, *projects], format_func=lambda p: p or "All projects")
    matches = search_notes(notes, query, project)
    st.caption(f"{len(matches)} of {len(notes)} notes")
    if not matches:
        st.info("No matching notes. Try a different search or project." if notes else
                "Capture and save a note to start your searchable history.")
    for note in matches:
        with st.expander(f"Note {note['id']} · {note['project'] or 'General'} · {note['created_at']}",
                         expanded=st.session_state.get("editing_note") == note["id"]):
            if note["source_name"]:
                st.caption(f"Source file: {note['source_name']}")
            st.write(note["summary"])
            st.text(note["body"])
            if st.button("Edit note", key=f"edit_note_{note['id']}"):
                st.session_state["editing_full_note"] = note["id"]
                st.rerun()
            if st.session_state.get("editing_full_note") == note["id"]:
                with st.form(f"edit_full_{note['id']}"):
                    body = st.text_area("Original note", value=note["body"], height=200)
                    revised_summary = st.text_area("Revised summary", value=note["summary"])
                    revised_project = st.text_input("Revised project", value=note["project"] or "")
                    save_edit = st.form_submit_button("Save note edits")
                    extract_edit = st.form_submit_button("Extract revised note")
                if save_edit:
                    if not body.strip() or not revised_summary.strip():
                        st.error("The note and summary cannot be blank.")
                    else:
                        db.revise_note(profile_id, note["id"], body, NoteExtraction(
                            summary=revised_summary.strip(), project=revised_project.strip() or None, actions=[]))
                        st.session_state.pop("editing_full_note", None)
                        st.session_state["note_edit_notice"] = True
                        st.rerun()
                if extract_edit and body.strip():
                    prepare_draft(body, note["source_name"], note["id"])
                    if "draft" in st.session_state:
                        st.session_state.pop("editing_full_note", None)
                    st.rerun()
                elif extract_edit:
                    st.warning("Enter a note before extracting.")
                if st.button("Cancel note edit", key=f"cancel_full_{note['id']}"):
                    st.session_state.pop("editing_full_note", None)
                    st.rerun()
            if st.button("Edit summary", key=f"edit_summary_{note['id']}"):
                st.session_state["editing_note"] = note["id"]
                st.rerun()
            if st.session_state.get("editing_note") == note["id"]:
                with st.form(f"summary_form_{note['id']}"):
                    summary = st.text_area("Note summary", value=note["summary"])
                    save_summary = st.form_submit_button("Save summary")
                if save_summary:
                    try:
                        updated = db.update_note_summary(profile_id, note["id"], summary)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        st.session_state.pop("editing_note", None)
                        if updated:
                            st.session_state["summary_notice"] = True
                        st.rerun()
                if st.button("Cancel edit", key=f"cancel_summary_{note['id']}"):
                    st.session_state.pop("editing_note", None)
                    st.rerun()
            confirm = st.checkbox("Confirm deletion of note and its tasks", key=f"note_confirm_{note['id']}")
            if st.button("Delete note", key=f"note_delete_{note['id']}", disabled=not confirm):
                if db.delete_note(profile_id, note["id"]):
                    st.session_state["undo_item"] = ("note", note["id"])
                st.rerun()

with recovery:
    render_recovery(profile_id)

with performance:
    if performance.open:
        render_performance()
