"""Workspace recovery and portable backup controls."""
import streamlit as st

import database as db
from workspace_backup import export_backup, parse_backup, restore_backup


def show_undo(profile_id):
    item = st.session_state.get("undo_item")
    if not item:
        return
    kind, item_id = item
    st.info(f"{kind.title()} moved to recovery.")
    if st.button("Undo deletion", key="undo_deletion"):
        restored = db.restore_deleted(profile_id, kind, item_id)
        st.session_state.pop("undo_item", None)
        if restored:
            st.session_state["recovery_notice"] = "Item restored."
        st.rerun()
    if st.button("Dismiss undo", key="dismiss_undo"):
        st.session_state.pop("undo_item", None)
        st.rerun()


def render_recovery(profile_id):
    st.subheader("Recovery and backups")
    st.caption("Recover deleted items or download a portable copy of this workspace.")
    notes, tasks = db.list_trash(profile_id)
    st.markdown("### Deleted items")
    if not notes and not tasks:
        st.info("No deleted items in this workspace.")
    for kind, items, label_key in (("note", notes, "summary"), ("task", tasks, "title")):
        for item in items:
            with st.container(border=True):
                st.write(f"{kind.title()} · {item[label_key]}")
                st.caption(f"Deleted {item['deleted_at']} UTC")
                if st.button("Restore item", key=f"restore_{kind}_{item['id']}"):
                    if db.restore_deleted(profile_id, kind, item["id"]):
                        st.session_state["recovery_notice"] = "Item restored."
                    st.rerun()
                with st.popover("Permanently delete", key=f"purge_popover_{kind}_{item['id']}"):
                    st.warning("This cannot be undone. Deleting a note also removes all its tasks.")
                    confirmed = st.checkbox("I understand this is permanent", key=f"purge_confirm_{kind}_{item['id']}")
                    if st.button("Delete permanently", key=f"purge_{kind}_{item['id']}", disabled=not confirmed):
                        if db.purge_deleted(profile_id, kind, item["id"]):
                            st.session_state.pop("undo_item", None)
                            st.session_state["recovery_notice"] = "Item permanently deleted."
                        st.rerun()

    st.markdown("### Download a backup")
    st.caption("Includes active notes and tasks for this workspace. Deleted items and original uploaded files are excluded.")
    try:
        backup = export_backup(profile_id)
    except ValueError as exc:
        st.error(f"Could not prepare backup. {exc}")
    else:
        st.download_button("Download workspace backup", backup, "ai-organiser-backup.json", "application/json")

    st.markdown("### Restore a backup")
    st.caption("Restoring creates a new workspace. Your existing workspaces remain unchanged.")
    render_restore()


def render_restore(open_after_restore=False):
    upload = st.file_uploader("Choose a workspace backup", type=["json"],
                              key=f"workspace_backup_upload_{open_after_restore}")
    if upload is None:
        return
    data = upload.getvalue()
    try:
        backup = parse_backup(data)
    except ValueError as exc:
        st.error(str(exc))
        return
    st.write(f"Backup from {backup.profile.name} · {len(backup.notes)} notes · "
             f"{sum(len(n.tasks) for n in backup.notes)} tasks")
    with st.form(f"restore_workspace_{open_after_restore}"):
        name = st.text_input("New workspace name", value=(backup.profile.name[:69] + " (restored)"), max_chars=80)
        restore = st.form_submit_button("Create restored workspace")
    if restore:
        try:
            profile_id = restore_backup(data, name)
        except ValueError as exc:
            st.error(str(exc))
        else:
            if open_after_restore:
                st.session_state["active_profile"] = profile_id
                st.session_state["recovery_notice"] = "Workspace restored."
                st.rerun()
            st.success(f"Workspace '{name.strip()}' created. Use Switch workspace to open it.")
