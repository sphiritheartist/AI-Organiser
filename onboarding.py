"""A small, persistent guide to the first note and daily plan."""
import streamlit as st

import database as db

TABS = ["Dashboard", "Capture notes", "Task tracker", "Daily plan", "Note history", "Recovery", "AI performance"]


def open_tab(label):
    if label not in TABS:
        raise ValueError("Unknown workspace tab.")
    st.session_state["workspace_tab"] = label


def guide_steps(notes, draft_present, plan_seen):
    return [bool(notes or draft_present), bool(notes), bool(notes and plan_seen)]


def render_guide(profile, notes, draft_present):
    if profile["guide_dismissed"]:
        return
    steps = guide_steps(notes, draft_present, profile["guide_plan_seen"])
    with st.container(border=True):
        st.subheader("Getting started")
        st.caption("Follow these steps to turn your first note into a daily plan.")
        st.progress(sum(steps) / len(steps), text=f"{sum(steps)} of {len(steps)} steps complete")
        for done, label in zip(steps, ("Capture a note", "Review and save the actions", "Open your daily plan")):
            st.write(f"{'Complete' if done else 'To do'} · {label}")
        st.caption("Capture text, a PDF or audio in Capture notes. Live extraction uses your local Ollama model. "
                   "Check owners and dates before saving, then view due work in Daily plan.")
        if not steps[0]:
            st.button("Start capturing", on_click=open_tab, args=("Capture notes",), key="guide_capture")
        elif not steps[1]:
            st.button("Review your draft", on_click=open_tab, args=("Capture notes",), key="guide_review")
        elif not steps[2]:
            st.button("Visit daily plan", on_click=open_tab, args=("Daily plan",), key="guide_plan")
        else:
            st.success("You're ready to use the organiser.")
        if st.button("Dismiss guide", key="dismiss_guide"):
            db.set_guide_dismissed(profile["id"], True)
            st.rerun()
