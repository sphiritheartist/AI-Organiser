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
    urgent = sorted(
        (task for task in tasks if not task["completed"] and task["due_date"] and task["due_date"] <= today),
        key=lambda task: (task["due_date"], {"high": 0, "medium": 1, "low": 2}[task["priority"]]),
    )
    st.markdown("### Needs attention")
    if not urgent:
        st.info("No open tasks are due today or overdue. Add a due date in Task tracker to schedule work.")
    for task in urgent:
        colour = {"high": "red", "medium": "orange", "low": "green"}[task["priority"]]
        st.markdown(f"**{task['title']}** · :{colour}[{task['priority'].title()}] · "
                    f"{task['due_date']} · {task['owner'] or 'Unassigned'}")

    st.markdown("### Recent notes")
    if not notes:
        st.info("Capture a note to get started.")
    for note in notes[:3]:
        with st.container(border=True):
            st.markdown(f"**{note['project'] or 'General'}** · {note['created_at'][:10]}")
            st.write(note["summary"])
