import os
import json
import io
import csv
import hashlib
from datetime import datetime
import streamlit as st
from streamlit_extras.colored_header import colored_header
from streamlit_extras.metric_cards import style_metric_cards
from data import store
from prompts import (
    PROMPT_ATS_COMPATIBILITY_CHECK,
    PROMPT_GENERATE_COVER_LETTER,
    PROMPT_INTERVIEW_PREP_NOTES,
    PROMPT_JD_INSIGHTS,
    PROMPT_JD_KEYWORD_AUTOFIXER,
    PROMPT_OPTIMIZED_COMPARISON,
    PROMPT_OPTIMIZE_RESUME,
    PROMPT_RESUME_FEEDBACK,
    PROMPT_RESUME_PERCENTAGE_MATCH,
    PROMPT_SKILLS_GAP_ANALYSIS,
)
from utils import ExtractResumeText, SendRequest, CreatePDF
from views.tracker import render_tracker
from services.application_pack import build_application_pack
from services.versioning import build_unified_diff

# Streamlit App Layout Configuration
st.set_page_config(page_title="ResumePerfector.ai", layout="wide")


@st.cache_resource
def _initialize_storage():
    store.init_db()
    return True


_initialize_storage()

# App title and description
st.title("ResumePerfector.ai")
st.markdown(
    "Optimize your resume for ATS with AI-driven insights and personalized feedback!"
)

# Session-level stores for reusable outputs and generated files
if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = []
if "generated_files" not in st.session_state:
    st.session_state.generated_files = []
if "optimized_resume_comparisons" not in st.session_state:
    st.session_state.optimized_resume_comparisons = []
if "score_history" not in st.session_state:
    st.session_state.score_history = []
if "autofixer_suggestions" not in st.session_state:
    st.session_state.autofixer_suggestions = None
if "current_user" not in st.session_state:
    st.session_state.current_user = None
if "selected_application_id" not in st.session_state:
    st.session_state.selected_application_id = None
if "active_resume_draft" not in st.session_state:
    st.session_state.active_resume_draft = ""
if "active_draft_source" not in st.session_state:
    st.session_state.active_draft_source = ""
if "active_draft_last_saved_at" not in st.session_state:
    st.session_state.active_draft_last_saved_at = None


def _text_hash(value):
    return hashlib.sha256((value or "").encode("utf-8")).hexdigest()


def _current_user_id():
    if st.session_state.current_user:
        return str(st.session_state.current_user["id"])
    return None


def _resolve_linked_application_id(show_warning=True):
    application_id = st.session_state.selected_application_id
    if application_id is None:
        return None

    app_row = store.get_application(application_id, user_id=_current_user_id())
    if app_row is None:
        if show_warning:
            st.warning(
                "Selected application is not accessible for this account. Output will be saved without a linked application."
            )
        return None
    return application_id


def _save_score_to_db(parsed_response, analysis_name, jd_text, resume_text):
    category_scores = parsed_response.get("category_scores", {})
    store.save_score_run(
        analysis_type=analysis_name,
        overall_score=int(parsed_response.get("overall_score", 0)),
        keywords_match=int(category_scores.get("keywords_match", 0)),
        skills_alignment=int(category_scores.get("skills_alignment", 0)),
        formatting=int(category_scores.get("formatting", 0)),
        experience_relevance=int(category_scores.get("experience_relevance", 0)),
        job_hash=_text_hash(jd_text),
        resume_hash=_text_hash(resume_text),
        application_id=_resolve_linked_application_id(show_warning=False),
        user_id=_current_user_id(),
    )


def _render_auth_panel():
    st.sidebar.markdown("---")
    st.sidebar.subheader("Account")

    if st.session_state.current_user:
        st.sidebar.success(
            f"Signed in as {st.session_state.current_user.get('email', 'user')}"
        )
        if st.sidebar.button("Sign out", use_container_width=True):
            st.session_state.current_user = None
            st.rerun()
        return

    auth_tab = st.sidebar.radio(
        "Auth",
        ["Sign In", "Sign Up"],
        horizontal=True,
    )

    if auth_tab == "Sign In":
        email = st.sidebar.text_input("Email", key="signin_email")
        password = st.sidebar.text_input(
            "Password", type="password", key="signin_password"
        )
        if st.sidebar.button("Sign In", use_container_width=True):
            user = store.verify_user(email, password)
            if user:
                st.session_state.current_user = user
                st.sidebar.success("Signed in")
                st.rerun()
            else:
                st.sidebar.error("Invalid credentials")
    else:
        email = st.sidebar.text_input("Email", key="signup_email")
        password = st.sidebar.text_input(
            "Password", type="password", key="signup_password"
        )
        display_name = st.sidebar.text_input("Display Name", key="signup_name")
        if st.sidebar.button("Create Account", use_container_width=True):
            try:
                store.create_user(email, password, display_name=display_name)
                st.sidebar.success("Account created. You can sign in now.")
            except Exception:
                st.sidebar.error(
                    "Account could not be created. Email may already exist."
                )


def _extract_json_payload(raw_text):
    cleaned = raw_text.strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    if "```json" in cleaned:
        fragment = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
        try:
            parsed = json.loads(fragment)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None

    if "{" in cleaned and "}" in cleaned:
        fragment = cleaned[cleaned.find("{") : cleaned.rfind("}") + 1]
        try:
            parsed = json.loads(fragment)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return None

    return None


def _render_score_dashboard(parsed_response):
    overall_score = int(parsed_response.get("overall_score", 0))
    category_scores = parsed_response.get("category_scores", {})
    action_items = parsed_response.get("key_action_items", [])

    st.subheader("Resume Score Dashboard")
    st.metric("Overall ATS Score", f"{overall_score}%")
    style_metric_cards()

    if len(st.session_state.score_history) >= 2:
        prev_score = st.session_state.score_history[-2]["overall_score"]
        delta = overall_score - prev_score
        st.caption(f"Score change from previous run: {delta:+d}")

    st.markdown("**Category Breakdown**")
    for category_key, label in [
        ("keywords_match", "Keywords Match"),
        ("skills_alignment", "Skills Alignment"),
        ("formatting", "Formatting"),
        ("experience_relevance", "Experience Relevance"),
    ]:
        score = int(category_scores.get(category_key, 0))
        st.write(f"{label}: {score}%")
        st.progress(min(max(score, 0), 100) / 100)

    if action_items:
        st.markdown("**Key Action Items**")
        for item in action_items[:3]:
            st.info(item)


def _render_comparison_panel(comparison):
    before_text = comparison.get("before", "")
    after_text = comparison.get("after", "")
    insights = comparison.get("insights")

    st.subheader("Before vs After Resume Comparison")

    if insights:
        summary = insights.get("summary", "")
        if summary:
            st.success(summary)

        metric_col1, metric_col2 = st.columns(2)
        with metric_col1:
            st.metric(
                "Improvement Score", f"{int(insights.get('improvement_score', 0))}%"
            )
        with metric_col2:
            st.metric(
                "ATS Keyword Coverage Delta",
                f"+{int(insights.get('ats_keyword_coverage_delta', 0))}%",
            )

        st.markdown("**Top Improvements**")
        for change in insights.get("high_impact_changes", [])[:3]:
            st.info(change)

        keywords = insights.get("ats_keywords_added", [])
        if keywords:
            st.markdown("**ATS Keywords Added**")
            st.markdown(" ".join([f"`{keyword}`" for keyword in keywords]))

        rewrites = insights.get("rewritten_bullets", [])
        if rewrites:
            st.markdown("**Key Rewrites**")
            for index, rewrite in enumerate(rewrites[:5], 1):
                st.markdown(f"**Rewrite {index}**")
                st.markdown(f"Before: {rewrite.get('before', '')}")
                st.markdown(f"After: {rewrite.get('after', '')}")
                st.caption(f"Why better: {rewrite.get('why_it_is_better', '')}")
                st.divider()

        remaining = insights.get("remaining_gaps", [])
        if remaining:
            st.markdown("**Remaining Gaps to Address**")
            for gap in remaining:
                st.warning(gap)

    preview_col1, preview_col2 = st.columns(2)
    with preview_col1:
        st.markdown("**Original Resume**")
        st.text_area(
            "Original Resume Content",
            value=before_text,
            height=340,
            disabled=True,
        )
    with preview_col2:
        st.markdown("**Optimized Resume**")
        st.text_area(
            "Optimized Resume Content",
            value=after_text,
            height=340,
            disabled=True,
        )


# Sidebar usage guide
st.sidebar.header("Quick Usage Guide")
st.sidebar.markdown(
    """
1. Paste the job description in the main input area.
2. Upload your resume PDF.
3. Choose any analysis action to generate insights.
4. Download optimized resume or cover letter when available.

Tip: Previous outputs are preserved below so you can compare analyses.
"""
)

show_tracker = st.sidebar.toggle("Open Job Application Tracker", value=False)
if show_tracker:
    render_tracker(user_id=_current_user_id())
    st.divider()

applications = store.list_applications_scoped(user_id=_current_user_id())
app_search = st.sidebar.text_input("Search applications", key="application_search")
app_status_filter = st.sidebar.selectbox(
    "Filter linked application by status",
    ["All", "Saved", "Applied", "Interview", "Offer", "Rejected"],
)

if app_search.strip():
    search_lower = app_search.strip().lower()
    applications = [
        app
        for app in applications
        if search_lower in app["company"].lower() or search_lower in app["role"].lower()
    ]

if app_status_filter != "All":
    applications = [
        app for app in applications if app.get("status") == app_status_filter
    ]

app_options = {"None": None}
for app in applications:
    app_options[
        f"{app['company']} - {app['role']} [{app.get('status', 'Saved')}] (#{app['id']})"
    ] = app["id"]

selected_label = st.sidebar.selectbox(
    "Link generated outputs to application",
    options=list(app_options.keys()),
)
st.session_state.selected_application_id = app_options[selected_label]

show_autofixer = st.sidebar.toggle("Open JD Keyword Auto-Fixer", value=False)
show_trend = st.sidebar.toggle("Open ATS Trend Dashboard", value=False)
show_versions = st.sidebar.toggle("Open Resume Versioning", value=False)
show_pack_builder = st.sidebar.toggle("Open Application Pack Builder", value=False)

_render_auth_panel()

st.sidebar.markdown(
    """
    ---
    <p style="text-align: center; font-size: 12px; color: #888;">
        <small>Created with ❤️ by <a href="https://www.linkedin.com/in/shubhamprajapati7748/" target="_blank" style="color: #0078D4;">Shubham Prajapati</a></small>
    </p>
    """,
    unsafe_allow_html=True,
)


# Left Column - User Inputs (Job Description and Resume)
with st.container():
    colored_header(
        label="Job Description & Resume",
        description="Provide job details and your resume file.",
        color_name="blue-70",
    )
    jd_input = st.text_area(
        "Enter Job Description",
        placeholder="Paste the job description here.",
        key="text",
        height=150,
        help="Paste the job description for the position you're applying for.",
    )

    uploaded_file = st.file_uploader(
        "Upload Your Resume (PDF or DOCX)",
        type=["pdf", "docx"],
        label_visibility="visible",
    )
    if uploaded_file:
        st.success("Resume uploaded successfully!")

# Middle Section: Action Buttons
colored_header(
    label="AI-Generated Insights & Feedback",
    description="Run targeted analyses and generate tailored documents.",
    color_name="orange-70",
)
st.markdown(
    "<p style='font-size:14px; color:#777;'>Click on the buttons below to get actionable insights and recommendations.</p>",
    unsafe_allow_html=True,
)

# Buttons to trigger actions
col1, col2, col3 = st.columns(3)
with col1:
    submit1 = st.button("Job Description Insights", use_container_width=True)
    submit4 = st.button("ATS Compatibility Check", use_container_width=True)
    submit6 = st.button("Generate Optimized Resume", use_container_width=True)
with col2:
    submit2 = st.button("Skills Gap Analysis", use_container_width=True)
    submit5 = st.button("Resume Feedback", use_container_width=True)
    submit7 = st.button("Generate Cover Letter", use_container_width=True)
with col3:
    submit3 = st.button("Resume Percentage Match", use_container_width=True)
    submit8 = st.button("JD Keyword Auto-Fixer", use_container_width=True)
    submit9 = st.button("Generate Application Pack", use_container_width=True)


# Function to generate the response based on button clicked
def generate_response(prompt, analysis_name):
    if uploaded_file is not None:
        if not jd_input.strip():
            st.warning("Please enter a job description.")
            return

        with st.spinner("Analyzing your resume..."):
            # Extract text content from the uploaded resume
            pdf_content, extraction_message = ExtractResumeText(uploaded_file)
            if extraction_message:
                st.warning(extraction_message)

            # Send request to AI model with job description and resume content
            response = SendRequest(jd_input, pdf_content, prompt)

        parsed_response = _extract_json_payload(response)

        st.session_state.analysis_results.append(
            {
                "analysis_name": analysis_name,
                "raw_response": response,
                "parsed": parsed_response,
            }
        )

        if parsed_response and "overall_score" in parsed_response:
            st.session_state.score_history.append(
                {
                    "analysis_name": analysis_name,
                    "overall_score": int(parsed_response.get("overall_score", 0)),
                }
            )
            _save_score_to_db(parsed_response, analysis_name, jd_input, pdf_content)
    else:
        st.warning("Please upload a resume to proceed!")


# Function to generate the optimized PDF based on button clicked
def generate_pdf(prompt):
    if uploaded_file is not None:
        if not jd_input.strip():
            st.warning("Please enter a job description.")
            return

        with st.spinner("Generating your document..."):
            # Extract text content from the uploaded resume
            pdf_content, extraction_message = ExtractResumeText(uploaded_file)
            if extraction_message:
                st.warning(extraction_message)

            # Send request to AI model for optimization
            optimized_text = SendRequest(jd_input, pdf_content, prompt)

            if prompt == PROMPT_OPTIMIZE_RESUME:
                label = f"optimized_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                store.save_resume_version(
                    label=label,
                    content=optimized_text,
                    source_type="optimized",
                    application_id=_resolve_linked_application_id(),
                    user_id=_current_user_id(),
                )
                st.session_state.active_resume_draft = optimized_text
                st.session_state.active_draft_source = label

            if prompt == PROMPT_OPTIMIZE_RESUME:
                comparison_context = (
                    "Original Resume:\n"
                    f"{pdf_content}\n\n"
                    "Optimized Resume:\n"
                    f"{optimized_text}"
                )
                comparison_raw = SendRequest(
                    jd_input,
                    comparison_context,
                    PROMPT_OPTIMIZED_COMPARISON,
                )
                comparison_insights = _extract_json_payload(comparison_raw)

                st.session_state.optimized_resume_comparisons.append(
                    {
                        "before": pdf_content,
                        "after": optimized_text,
                        "insights": comparison_insights,
                    }
                )

            # Generate the optimized PDF file
            input_filename = uploaded_file.name.split(".")[
                0
            ]  # Get the original filename
            optimized_filename = CreatePDF(optimized_text, input_filename)

        if optimized_filename:
            generated_path, generated_name = optimized_filename
            with open(generated_path, "rb") as file:
                st.session_state.generated_files.append(
                    {
                        "name": generated_name,
                        "bytes": file.read(),
                    }
                )
            store.save_document_metadata(
                application_id=_resolve_linked_application_id(),
                doc_type="optimized_resume"
                if prompt == PROMPT_OPTIMIZE_RESUME
                else "cover_letter",
                filename=generated_name,
                storage_path=generated_path,
                user_id=_current_user_id(),
            )
            os.remove(generated_path)
        else:
            st.error("There was an issue generating the optimized resume.")
    else:
        st.warning("Please upload a resume to proceed!")


def generate_autofixer():
    if uploaded_file is None:
        st.warning("Please upload a resume to proceed!")
        return
    if not jd_input.strip():
        st.warning("Please enter a job description.")
        return

    with st.spinner("Generating keyword rewrite suggestions..."):
        resume_text, extraction_message = ExtractResumeText(uploaded_file)
        if extraction_message:
            st.warning(extraction_message)
        auto_raw = SendRequest(jd_input, resume_text, PROMPT_JD_KEYWORD_AUTOFIXER)
    if not st.session_state.active_resume_draft:
        st.session_state.active_resume_draft = resume_text
        st.session_state.active_draft_source = "uploaded_resume"
    st.session_state.autofixer_suggestions = _extract_json_payload(auto_raw)


def generate_application_pack():
    if uploaded_file is None:
        st.warning("Please upload a resume to proceed!")
        return
    if not jd_input.strip():
        st.warning("Please enter a job description.")
        return

    with st.spinner("Generating full application pack..."):
        resume_text, extraction_message = ExtractResumeText(uploaded_file)
        if extraction_message:
            st.warning(extraction_message)

        optimized_text = SendRequest(jd_input, resume_text, PROMPT_OPTIMIZE_RESUME)
        cover_letter_text = SendRequest(
            jd_input, resume_text, PROMPT_GENERATE_COVER_LETTER
        )
        prep_notes_text = SendRequest(
            jd_input, optimized_text, PROMPT_INTERVIEW_PREP_NOTES
        )

        prefix = uploaded_file.name.rsplit(".", 1)[0]
        zip_bytes, zip_name = build_application_pack(
            prefix=prefix,
            optimized_resume_text=optimized_text,
            cover_letter_text=cover_letter_text,
            prep_notes_text=prep_notes_text,
        )

        st.session_state.generated_files.append(
            {
                "name": zip_name,
                "bytes": zip_bytes,
            }
        )
        store.save_document_metadata(
            application_id=_resolve_linked_application_id(),
            doc_type="application_pack",
            filename=zip_name,
            storage_path=None,
            user_id=_current_user_id(),
        )


# Button Logic to trigger respective analysis
if submit1:
    generate_response(PROMPT_JD_INSIGHTS, "Job Description Insights")
elif submit2:
    generate_response(PROMPT_SKILLS_GAP_ANALYSIS, "Skills Gap Analysis")
elif submit3:
    generate_response(PROMPT_RESUME_PERCENTAGE_MATCH, "Resume Percentage Match")
elif submit4:
    generate_response(PROMPT_ATS_COMPATIBILITY_CHECK, "ATS Compatibility Check")
elif submit5:
    generate_response(PROMPT_RESUME_FEEDBACK, "Resume Feedback")
elif submit6:
    generate_pdf(PROMPT_OPTIMIZE_RESUME)
elif submit7:
    generate_pdf(PROMPT_GENERATE_COVER_LETTER)
elif submit8:
    generate_autofixer()
elif submit9:
    generate_application_pack()

if st.session_state.analysis_results:
    st.subheader("Generated Responses")
    latest_response = st.session_state.analysis_results[-1]
    latest_parsed = latest_response.get("parsed")

    if latest_parsed:
        _render_score_dashboard(latest_parsed)

    st.markdown("**Latest Analysis**")
    st.caption(latest_response["analysis_name"])
    if latest_parsed and latest_parsed.get("summary"):
        st.write(latest_parsed["summary"])
    else:
        st.write(latest_response["raw_response"])

    if len(st.session_state.analysis_results) > 1:
        with st.expander("View Previous Analyses"):
            for index, result in enumerate(
                reversed(st.session_state.analysis_results[:-1]), 1
            ):
                st.markdown(f"**Previous Analysis {index}**")
                st.caption(result["analysis_name"])
                if result.get("parsed") and result["parsed"].get("summary"):
                    st.write(result["parsed"]["summary"])
                else:
                    st.write(result["raw_response"])
                st.divider()

if st.session_state.generated_files:
    st.subheader("Generated Documents")
    latest_file = st.session_state.generated_files[-1]
    st.download_button(
        "Click Here to Download Generated File",
        latest_file["bytes"],
        file_name=latest_file["name"],
    )

    linked_application_id = _resolve_linked_application_id(show_warning=False)
    if linked_application_id is not None:
        linked_docs = store.list_documents_scoped(
            application_id=linked_application_id,
            user_id=_current_user_id(),
        )
        st.markdown("**Linked Application Documents**")
        if linked_docs:
            for doc in linked_docs[:8]:
                created_at = (doc.get("created_at") or "")[:19]
                st.caption(
                    f"{created_at} | {doc.get('doc_type', 'document')} | {doc.get('filename', '')}"
                )
        else:
            st.caption("No linked documents recorded yet for this application.")

if st.session_state.optimized_resume_comparisons:
    latest_comparison = st.session_state.optimized_resume_comparisons[-1]
    _render_comparison_panel(latest_comparison)

if show_autofixer:
    st.subheader("JD Keyword Auto-Fixer")
    st.caption(
        "Run suggestions here and manage the editable draft in the Active Draft Workspace section."
    )

    suggestions = st.session_state.autofixer_suggestions
    if not suggestions:
        st.info("Run 'JD Keyword Auto-Fixer' to generate targeted rewrite suggestions.")
    else:
        missing_keywords = suggestions.get("missing_keywords", [])
        if missing_keywords:
            st.markdown("**Missing Keywords**")
            st.markdown(" ".join([f"`{kw}`" for kw in missing_keywords]))

        for section in suggestions.get("section_suggestions", []):
            with st.expander(f"{section.get('section', 'Section')} Suggestions"):
                for idx, rewrite in enumerate(section.get("rewrite_options", []), 1):
                    st.markdown(f"**Option {idx}**")
                    st.markdown(f"Before: {rewrite.get('before', '')}")
                    st.markdown(f"After: {rewrite.get('after', '')}")
                    if st.button(
                        f"Use rewrite {idx} ({section.get('section', 'Section')})",
                        key=f"rewrite_{section.get('section', 's')}_{idx}",
                    ):
                        before_text = rewrite.get("before", "")
                        after_text = rewrite.get("after", "")
                        if (
                            before_text
                            and before_text in st.session_state.active_resume_draft
                        ):
                            st.session_state.active_resume_draft = (
                                st.session_state.active_resume_draft.replace(
                                    before_text,
                                    after_text,
                                    1,
                                )
                            )
                            st.success("Rewrite applied to active draft.")
                        elif after_text:
                            st.session_state.active_resume_draft += f"\n{after_text}"
                            st.success(
                                "Original bullet not found; rewrite appended to draft."
                            )
                        else:
                            st.warning("Rewrite content was empty.")

        quick_wins = suggestions.get("quick_wins", [])
        if quick_wins:
            st.markdown("**Quick Wins**")
            for win in quick_wins:
                st.info(win)

if show_trend:
    st.subheader("ATS Score Trend Dashboard")
    score_rows = store.list_score_history_scoped(
        application_id=_resolve_linked_application_id(show_warning=False),
        user_id=_current_user_id(),
    )
    if not score_rows:
        st.info(
            "No persisted score history yet. Run score-based analyses to populate this dashboard."
        )
    else:
        analysis_types = sorted(
            {
                row.get("analysis_type", "")
                for row in score_rows
                if row.get("analysis_type")
            }
        )
        selected_types = st.multiselect(
            "Filter by analysis type",
            options=analysis_types,
            default=analysis_types,
        )

        available_dates = []
        for row in score_rows:
            created_at = row.get("created_at", "")
            if created_at:
                try:
                    available_dates.append(datetime.fromisoformat(created_at).date())
                except ValueError:
                    pass

        filtered_rows = list(score_rows)
        if selected_types:
            filtered_rows = [
                row
                for row in filtered_rows
                if row.get("analysis_type") in selected_types
            ]

        if available_dates:
            min_date = min(available_dates)
            max_date = max(available_dates)
            date_range = st.date_input(
                "Filter by date range",
                value=(min_date, max_date),
            )
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start_date, end_date = date_range
            else:
                start_date = min_date
                end_date = max_date

            def _in_date_range(row):
                created_at = row.get("created_at", "")
                try:
                    row_date = datetime.fromisoformat(created_at).date()
                except ValueError:
                    return False
                return start_date <= row_date <= end_date

            filtered_rows = [row for row in filtered_rows if _in_date_range(row)]

        if not filtered_rows:
            st.warning("No score rows match current filters.")
            filtered_rows = []

        chart_data = []
        for row in reversed(filtered_rows):
            chart_data.append(
                {
                    "timestamp": row["created_at"],
                    "overall_score": row["overall_score"],
                }
            )
        if chart_data:
            st.line_chart(chart_data, x="timestamp", y="overall_score")
            best_row = max(
                filtered_rows, key=lambda item: int(item.get("overall_score", 0))
            )
            st.metric("Best Historical ATS Score", f"{best_row['overall_score']}%")

        csv_buffer = io.StringIO()
        writer = csv.DictWriter(
            csv_buffer,
            fieldnames=[
                "created_at",
                "analysis_type",
                "overall_score",
                "keywords_match",
                "skills_alignment",
                "formatting",
                "experience_relevance",
                "application_id",
            ],
        )
        writer.writeheader()
        for row in filtered_rows:
            writer.writerow(
                {
                    "created_at": row.get("created_at"),
                    "analysis_type": row.get("analysis_type"),
                    "overall_score": row.get("overall_score"),
                    "keywords_match": row.get("keywords_match"),
                    "skills_alignment": row.get("skills_alignment"),
                    "formatting": row.get("formatting"),
                    "experience_relevance": row.get("experience_relevance"),
                    "application_id": row.get("application_id"),
                }
            )

        st.download_button(
            "Download Score History CSV",
            data=csv_buffer.getvalue(),
            file_name="ats_score_history.csv",
            mime="text/csv",
        )

if show_versions:
    st.subheader("Resume Versioning and Diff")
    versions = store.list_resume_versions_scoped(
        application_id=st.session_state.selected_application_id,
        user_id=_current_user_id(),
    )
    if not versions:
        st.info(
            "No resume versions saved yet. Generate optimized resumes to create versions."
        )
    else:
        version_labels = [
            f"#{v['id']} {v['label']} ({v['source_type']})" for v in versions
        ]
        left, right = st.columns(2)
        with left:
            left_label = st.selectbox("Version A", version_labels, key="ver_left")
        with right:
            right_label = st.selectbox("Version B", version_labels, key="ver_right")

        left_id = int(left_label.split()[0].lstrip("#"))
        right_id = int(right_label.split()[0].lstrip("#"))
        left_version = store.get_resume_version(left_id, user_id=_current_user_id())
        right_version = store.get_resume_version(right_id, user_id=_current_user_id())

        if left_version and right_version:
            diff_text = build_unified_diff(
                left_version["content"],
                right_version["content"],
                from_label=left_version["label"],
                to_label=right_version["label"],
            )
            st.code(diff_text or "No differences", language="diff")

            if st.button("Restore Version B as Active Draft"):
                st.session_state.active_resume_draft = right_version["content"]
                st.session_state.active_draft_source = right_version["label"]
                st.session_state.optimized_resume_comparisons.append(
                    {
                        "before": left_version["content"],
                        "after": right_version["content"],
                        "insights": {
                            "summary": f"Restored {right_version['label']} as active draft.",
                        },
                    }
                )
                st.success("Version restored as active draft.")

if show_pack_builder:
    st.subheader("One-Click Tailored Application Pack")
    st.write(
        "Use the 'Generate Application Pack' button to produce optimized resume, cover letter, and interview prep notes in one ZIP."
    )

st.subheader("Active Draft Workspace")
st.caption(f"Current source: {st.session_state.active_draft_source or 'none'}")
if st.session_state.active_draft_last_saved_at:
    st.caption(f"Last saved as version: {st.session_state.active_draft_last_saved_at}")
st.session_state.active_resume_draft = st.text_area(
    "Editable Active Draft",
    value=st.session_state.active_resume_draft,
    height=260,
    key="active_draft_workspace_editor",
)

draft_col1, draft_col2 = st.columns(2)
with draft_col1:
    if st.button("Save Draft as Version", use_container_width=True):
        if st.session_state.active_resume_draft.strip():
            label = f"manual_edit_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            store.save_resume_version(
                label=label,
                content=st.session_state.active_resume_draft,
                source_type="manual_edit",
                application_id=_resolve_linked_application_id(),
                user_id=_current_user_id(),
            )
            st.session_state.active_draft_source = label
            st.session_state.active_draft_last_saved_at = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            st.success("Draft saved as a new version.")
        else:
            st.warning("Draft is empty.")

with draft_col2:
    if st.button("Generate PDF from Draft", use_container_width=True):
        if not st.session_state.active_resume_draft.strip():
            st.warning("No active draft available.")
        else:
            generated = CreatePDF(st.session_state.active_resume_draft, "active_draft")
            if generated:
                path, name = generated
                with open(path, "rb") as file:
                    data = file.read()
                st.session_state.generated_files.append({"name": name, "bytes": data})
                store.save_document_metadata(
                    application_id=_resolve_linked_application_id(),
                    doc_type="active_draft_pdf",
                    filename=name,
                    storage_path=path,
                    user_id=_current_user_id(),
                )
                os.remove(path)
                st.success("Active draft PDF generated.")
            else:
                st.error("Could not generate PDF from active draft.")
