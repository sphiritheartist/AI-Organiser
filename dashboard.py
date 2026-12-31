"""Dashboard summaries derived from saved tasks."""
from datetime import date

import streamlit as st


def task_metrics(tasks, today=None):
    today = (today or date.today()).isoformat()
    open_tasks = [task for task in tasks if not task["completed"]]
    overdue = [task for task in open_tasks if task["due_date"] and task["due_date"] < today]
    return {
        "open": len(open_tasks),
        "completed": len(tasks) - len(open_tasks),
        "overdue": len(overdue),
        "due_today": sum(task["due_date"] == today for task in open_tasks),
    }


def next_tasks(tasks, today=None, limit=5):
    """Rank overdue and due-today work first, followed by high-priority work."""
    today = (today or date.today()).isoformat()
    priority = {"high": 0, "medium": 1, "low": 2}
    candidates = [t for t in tasks if not t["completed"] and
                  ((t["due_date"] and t["due_date"] <= today) or t["priority"] == "high")]
    return sorted(candidates, key=lambda t: (
        0 if t["due_date"] and t["due_date"] < today else 1 if t["due_date"] == today else 2,
        t["due_date"] or "9999", priority[t["priority"]], t["title"].casefold(),
    ))[:limit]


def render_dashboard(tasks, notes):
    st.subheader("Overview")
    st.caption("A snapshot of your saved work. Due dates use your local calendar.")
    counts = task_metrics(tasks)
    for column, label, key in zip(
        st.columns(4), ["Open tasks", "Completed", "Overdue", "Due today"],
        ["open", "completed", "overdue", "due_today"],
    ):
        with column.container(border=True):
            st.metric(label, counts[key])

    today = date.today().isoformat()
    urgent = next_tasks(tasks)
    st.markdown("### Next up")
    st.caption("Up to five overdue, due-today or high-priority tasks. Manage all tasks in Task tracker.")
    if not urgent:
        st.info("No tasks need immediate attention. Add dates or priorities in Task tracker.")
    for task in urgent:
        due = task["due_date"]
        timing = "Overdue" if due and due < today else "Due today" if due == today else "Upcoming" if due else "No date"
        with st.container(border=True):
            st.markdown(f"**{task['title']}**")
            st.caption(f"{timing} · {due or 'Unscheduled'} · {task['priority'].title()} priority · "
                       f"{task['owner'] or 'Unassigned'} · {task['project'] or 'General'}")

    st.markdown("### Recent notes")
    if not notes:
        st.info("Capture a note to get started.")
    for note in notes[:3]:
        with st.container(border=True):
            st.markdown(f"**{note['project'] or 'General'}** · {note['created_at'][:10]}")
            st.write(note["summary"])
