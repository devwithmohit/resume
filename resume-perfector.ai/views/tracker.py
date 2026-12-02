from datetime import date

import streamlit as st

from data import store


STATUS_COLUMNS = ["Saved", "Applied", "Interview", "Offer", "Rejected"]


def _render_create_application_form(user_id=None):
    st.markdown("### Add Application")
    with st.form("create_application_form", clear_on_submit=True):
        company = st.text_input("Company")
        role = st.text_input("Role")
        link = st.text_input("Job Link")
        status = st.selectbox("Status", STATUS_COLUMNS)
        date_applied = st.date_input("Date Applied", value=None)
        follow_up_date = st.date_input("Follow Up Date", value=None)
        notes = st.text_area("Notes", height=90)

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
                    user_id=str(user_id) if user_id else None,
                )
                st.success("Application saved.")


def _render_reminders(all_apps):
    due_items = []
    for app in all_apps:
        if not app.get("follow_up_date"):
            continue
        try:
            due_date = date.fromisoformat(app["follow_up_date"])
        except Exception:
            continue
        if due_date <= date.today():
            due_items.append(app)

    st.markdown("### Follow-up Reminders")
    if not due_items:
        st.caption("No due follow-ups.")
        return

    for app in due_items[:8]:
        st.warning(
            f"{app['company']} - {app['role']} (follow-up due: {app['follow_up_date']})"
        )


def _render_application_board(user_id=None):
    st.markdown("### Status Board")
    all_apps = store.list_applications_scoped(user_id=str(user_id) if user_id else None)

    company_filter = st.text_input("Filter by company", key="tracker_company_filter")
    status_filter = st.selectbox(
        "Filter by status",
        ["All"] + STATUS_COLUMNS,
        key="tracker_status_filter",
    )

    if company_filter.strip():
        all_apps = [
            row
            for row in all_apps
            if company_filter.strip().lower() in row["company"].lower()
        ]
    if status_filter != "All":
        all_apps = [row for row in all_apps if row["status"] == status_filter]

    _render_reminders(all_apps)

    if not all_apps:
        st.info("No applications yet. Add your first one above.")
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
                    try:
                        due_date = date.fromisoformat(app["follow_up_date"])
                        if due_date <= date.today():
                            st.warning("Follow-up is due")
                    except Exception:
                        pass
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
                        user_id=str(user_id) if user_id else None,
                    )
                    store.add_event(
                        application_id=app["id"],
                        event_type="status_change",
                        event_date=date.today().isoformat(),
                        note=f"Status changed to {next_status}",
                        user_id=str(user_id) if user_id else None,
                    )
                    st.rerun()

                with st.expander("Events"):
                    events = store.list_events_scoped(
                        application_id=app["id"],
                        user_id=str(user_id) if user_id else None,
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
                        user_id=str(user_id) if user_id else None,
                    )
                    if not documents:
                        st.caption("No linked documents yet")
                    for document in documents[:10]:
                        st.markdown(
                            f"- {document['created_at'][:19]} | {document['doc_type']} | {document['filename']}"
                        )
                st.divider()


def render_tracker(user_id=None):
    st.subheader("Job Application Tracker")
    _render_create_application_form(user_id=user_id)
    _render_application_board(user_id=user_id)
