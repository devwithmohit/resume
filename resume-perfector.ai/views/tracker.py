from datetime import date

import streamlit as st
from data import store

STATUS_COLUMNS = ["Saved", "Applied", "Interview", "Offer", "Rejected"]


def _parse_iso_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _render_create_application_form(user_id):
    st.markdown("### Add Application")
    with st.form("create_application_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            company = st.text_input("Company")
            role = st.text_input("Role")
            link = st.text_input("Job Link")
        with col2:
            status = st.selectbox("Status", STATUS_COLUMNS)
            date_applied = st.date_input("Date Applied", value=None)
            follow_up_date = st.date_input("Follow Up Date", value=None)
        notes = st.text_area("Notes", height=80)

        submitted = st.form_submit_button("Save Application")
        if submitted:
            if not company.strip() or not role.strip():
                st.warning("Company and role are required.")
            else:
                store.create_application(
                    company=company,
                    role=role,
                    link=link,
                    status=status,
                    date_applied=date_applied.isoformat()
                    if isinstance(date_applied, date)
                    else None,
                    follow_up_date=follow_up_date.isoformat()
                    if isinstance(follow_up_date, date)
                    else None,
                    notes=notes,
                    user_id=str(user_id),
                )
                st.success("Application saved.")
                st.rerun()


def _render_reminders(all_apps):
    due_items = []
    for app in all_apps:
        due_date = _parse_iso_date(app.get("follow_up_date"))
        if due_date and due_date <= date.today():
            due_items.append(app)

    st.markdown("### Follow-up Reminders")
    if not due_items:
        st.caption("No due follow-ups.")
        return

    for app in due_items[:8]:
        st.warning(
            f"{app['company']} - {app['role']} (follow-up due: {app['follow_up_date']})"
        )


def _render_application_board(user_id):
    st.markdown("### Status Board")
    all_apps = store.list_applications_scoped(user_id=str(user_id))

    fcol1, fcol2, fcol3 = st.columns(3)
    with fcol1:
        search_filter = st.text_input(
            "Search company, role, or notes", key="tracker_company_filter"
        )
    with fcol2:
        status_filter = st.selectbox(
            "Filter by status",
            ["All"] + STATUS_COLUMNS,
            key="tracker_status_filter",
        )
    with fcol3:
        followup_filter = st.selectbox(
            "Filter by follow-up",
            ["All", "Due / Overdue", "Upcoming", "No Follow-Up Date"],
            key="tracker_followup_filter",
        )

    if search_filter.strip():
        needle = search_filter.strip().lower()
        all_apps = [
            row
            for row in all_apps
            if needle in row["company"].lower()
            or needle in row["role"].lower()
            or needle in (row.get("notes") or "").lower()
        ]
    if status_filter != "All":
        all_apps = [row for row in all_apps if row["status"] == status_filter]

    if followup_filter != "All":
        today = date.today()
        filtered_by_followup = []
        for row in all_apps:
            due = _parse_iso_date(row.get("follow_up_date"))
            if followup_filter == "Due / Overdue" and due and due <= today:
                filtered_by_followup.append(row)
            elif followup_filter == "Upcoming" and due and due > today:
                filtered_by_followup.append(row)
            elif followup_filter == "No Follow-Up Date" and due is None:
                filtered_by_followup.append(row)
        all_apps = filtered_by_followup

    _render_reminders(all_apps)

    if not all_apps:
        st.info("No matching applications found.")
        return

    columns = st.columns(len(STATUS_COLUMNS))
    for col, status in zip(columns, STATUS_COLUMNS):
        with col:
            st.markdown(f"**{status}**")
            bucket = [row for row in all_apps if row["status"] == status]
            if not bucket:
                st.caption("No items")
                continue

            for app in bucket:
                st.markdown(f"**{app['company']}**")
                st.caption(app["role"])
                if app.get("follow_up_date"):
                    st.caption(f"Follow-up: {app['follow_up_date']}")
                    due_date = _parse_iso_date(app["follow_up_date"])
                    if due_date and due_date <= date.today():
                        st.warning("Follow-up is due")
                if app.get("link"):
                    st.markdown(f"[Job Link]({app['link']})")

                next_status = st.selectbox(
                    "Move to",
                    STATUS_COLUMNS,
                    index=STATUS_COLUMNS.index(app["status"]),
                    key=f"status_{app['id']}",
                    label_visibility="collapsed",
                )
                if next_status != app["status"]:
                    store.update_application_status(
                        app["id"],
                        next_status,
                        user_id=str(user_id),
                    )
                    store.add_event(
                        application_id=app["id"],
                        event_type="status_change",
                        event_date=date.today().isoformat(),
                        note=f"Status changed to {next_status}",
                        user_id=str(user_id),
                    )
                    st.rerun()

                with st.expander("Edit / Delete"):
                    with st.form(f"edit_app_form_{app['id']}"):
                        edit_company = st.text_input(
                            "Company", value=app["company"], key=f"ec_{app['id']}"
                        )
                        edit_role = st.text_input(
                            "Role", value=app["role"], key=f"er_{app['id']}"
                        )
                        edit_link = st.text_input(
                            "Job Link", value=app.get("link") or "", key=f"el_{app['id']}"
                        )
                        edit_status = st.selectbox(
                            "Status",
                            STATUS_COLUMNS,
                            index=STATUS_COLUMNS.index(app["status"]),
                            key=f"es_{app['id']}",
                        )
                        edit_applied = st.date_input(
                            "Date Applied",
                            value=_parse_iso_date(app.get("date_applied")),
                            key=f"ea_{app['id']}",
                        )
                        edit_followup = st.date_input(
                            "Follow Up Date",
                            value=_parse_iso_date(app.get("follow_up_date")),
                            key=f"ef_{app['id']}",
                        )
                        edit_notes = st.text_area(
                            "Notes",
                            value=app.get("notes") or "",
                            height=70,
                            key=f"en_{app['id']}",
                        )
                        save_edit = st.form_submit_button("Update Application")
                        if save_edit:
                            if not edit_company.strip() or not edit_role.strip():
                                st.warning("Company and role are required.")
                            else:
                                store.update_application(
                                    app["id"],
                                    user_id=str(user_id),
                                    company=edit_company,
                                    role=edit_role,
                                    link=edit_link,
                                    status=edit_status,
                                    date_applied=edit_applied.isoformat()
                                    if isinstance(edit_applied, date)
                                    else None,
                                    follow_up_date=edit_followup.isoformat()
                                    if isinstance(edit_followup, date)
                                    else None,
                                    notes=edit_notes,
                                )
                                st.success("Application updated.")
                                st.rerun()

                    confirm_del = st.checkbox(
                        "Confirm permanent delete",
                        key=f"confirm_del_{app['id']}",
                    )
                    if st.button(
                        "Delete Application",
                        key=f"del_btn_{app['id']}",
                        disabled=not confirm_del,
                        use_container_width=True,
                    ):
                        store.delete_application(app["id"], user_id=str(user_id))
                        st.success("Application deleted.")
                        st.rerun()

                with st.expander("Events"):
                    events = store.list_events_scoped(
                        application_id=app["id"],
                        user_id=str(user_id),
                    )
                    if not events:
                        st.caption("No events yet")
                    for event in events[:5]:
                        st.markdown(
                            f"- {event['event_date']}: {event['event_type']}"
                            + (f" ({event['note']})" if event.get("note") else "")
                        )

                with st.expander("Documents"):
                    documents = store.list_documents_scoped(
                        application_id=app["id"],
                        user_id=str(user_id),
                    )
                    if not documents:
                        st.caption("No linked documents yet")
                    for document in documents[:10]:
                        st.markdown(
                            f"- {document['created_at'][:19]} | {document['doc_type']} | {document['filename']}"
                        )
                        if document.get("has_content"):
                            full_doc = store.get_document(
                                document["id"], user_id=str(user_id)
                            )
                            if full_doc and full_doc.get("content_bytes"):
                                st.download_button(
                                    f"Download {document['filename']}",
                                    data=full_doc["content_bytes"],
                                    file_name=document["filename"],
                                    mime=full_doc.get("mime_type")
                                    or "application/octet-stream",
                                    key=f"dl_doc_{document['id']}",
                                )
                st.divider()


def render_tracker(user_id=None):
    st.subheader("Job Application Tracker")
    if not user_id or not str(user_id).strip():
        st.warning("Session namespace unavailable. Please reload or sign in.")
        return
    _render_create_application_form(user_id=str(user_id))
    _render_application_board(user_id=str(user_id))
