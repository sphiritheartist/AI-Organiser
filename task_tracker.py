"""Task filtering, table, editing and CSV export."""
import csv
import io
from datetime import date

import streamlit as st

import database as db

PRIORITIES = ["low", "medium", "high"]
PRIORITY_ICONS = {"low": "🟢", "medium": "🟠", "high": "🔴"}


def filter_tasks(tasks, status="All", priority="All", project=None, today=None):
    today = (today or date.today()).isoformat()
    return [
        task for task in tasks
        if (priority == "All" or task["priority"] == priority)
        and (project is None or (task["project"] or "Unassigned") == project)
        and (status == "All"
             or status == "Open" and not task["completed"]
             or status == "Completed" and task["completed"]
             or status == "Due" and not task["completed"] and task["due_date"] and task["due_date"] <= today)
    ]


def tasks_csv(tasks):
    output = io.StringIO(newline="")
    fields = ["title", "owner", "due_date", "priority", "completed", "project"]
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(tasks)
    return output.getvalue()


def render_tracker(profile_id):
    st.subheader("Action items")
    st.caption("Filter saved work, export the current view, or select a task to edit it.")
    tasks = db.list_tasks(profile_id)
    col1, col2, col3 = st.columns(3)
    status = col1.selectbox("Status", ["All", "Open", "Due", "Completed"])
    priority = col2.selectbox("Priority", ["All", *PRIORITIES])
    projects = sorted({task["project"] or "Unassigned" for task in tasks})
    project = col3.selectbox("Project", [None, *projects], format_func=lambda p: p or "All projects")
    visible = filter_tasks(tasks, status, priority, project)
    st.caption(f"{len(visible)} of {len(tasks)} tasks")
    if not visible:
        st.info("No tasks match these filters. Change a filter or capture a note to add actions.")
        return

    st.dataframe(
        [{"Task": task["title"], "Owner": task["owner"] or "Unassigned",
          "Due": task["due_date"] or "No date", "Priority": f"{PRIORITY_ICONS[task['priority']]} {task['priority'].title()}",
          "Status": "Completed" if task["completed"] else "Open", "Project": task["project"] or "Unassigned"}
         for task in visible],
        hide_index=True,
    )
    st.download_button("Export filtered tasks as CSV", tasks_csv(visible), "tasks.csv", "text/csv")
    by_id = {task["id"]: task for task in visible}
    selected = st.selectbox("Edit a task", list(by_id), format_func=lambda i: f"{by_id[i]['title']} · #{i}")
    task = by_id[selected]
    with st.form(f"task_{selected}"):
        st.caption("Update the selected task below.")
        title = st.text_input("Task", task["title"])
        owner = st.text_input("Owner", task["owner"] or "")
        due = st.date_input("Due date", date.fromisoformat(task["due_date"]) if task["due_date"] else None)
        priority = st.selectbox("Priority", PRIORITIES, index=PRIORITIES.index(task["priority"]))
        completed = st.checkbox("Completed", bool(task["completed"]))
        update = st.form_submit_button("Update task")
    if update:
        if not title.strip():
            st.error("Task title cannot be blank.")
        else:
            db.update_task(profile_id, selected, title.strip(), owner.strip() or None, due.isoformat() if due else None,
                           priority, completed)
            st.rerun()
    confirm = st.checkbox("Confirm deletion", key=f"delete_confirm_{selected}")
    if st.button("Delete task", key=f"delete_{selected}", disabled=not confirm):
        if db.delete_task(profile_id, selected):
            st.session_state["undo_item"] = ("task", selected)
        st.rerun()
