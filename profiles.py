"""Local profile selection and welcome screen."""
import streamlit as st

import database as db
from recovery import render_restore


def current_profile():
    profiles = db.list_profiles()
    selected = next((p for p in profiles if p["id"] == st.session_state.get("active_profile")), None)
    if selected:
        return selected

    st.title("Hi! Who are you?")
    st.caption("Create a local profile to start with an empty workspace, or reopen one on this computer.")
    with st.form("create_profile"):
        name = st.text_input("Your name", max_chars=80)
        role = st.text_input("Role or team (optional)", max_chars=120)
        create = st.form_submit_button("Create my workspace")
    if create:
        try:
            st.session_state["active_profile"] = db.create_profile(name, role)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.rerun()
    if profiles:
        st.subheader("Reopen a workspace")
        by_id = {p["id"]: p for p in profiles}
        selected_id = st.selectbox("Local profile", list(by_id),
                                   format_func=lambda i: by_id[i]["name"], key="profile_choice")
        if st.button("Open workspace"):
            st.session_state["active_profile"] = selected_id
            st.rerun()
    with st.expander("Restore a workspace backup"):
        st.caption("Create a workspace from a previously downloaded backup.")
        render_restore(open_after_restore=True)
    st.info("Profiles are stored on this computer. Anyone using this app can select a profile.")
    st.stop()


def profile_sidebar(profile):
    with st.sidebar:
        st.markdown(f"**{profile['name']}**")
        if profile["role"]:
            st.caption(profile["role"])
        if profile["guide_dismissed"] and st.button("Show getting started guide"):
            db.set_guide_dismissed(profile["id"], False)
            st.session_state["workspace_tab"] = "Dashboard"
            st.rerun()
        if st.button("Switch workspace"):
            for key in ("active_profile", "draft", "draft_note_id", "audio_draft", "extraction_failure", "saved_notice",
                        "summary_notice", "note_edit_notice", "editing_note", "editing_full_note", "plan_date",
                        "undo_item", "recovery_notice", "workspace_tab"):
                st.session_state.pop(key, None)
            st.rerun()
