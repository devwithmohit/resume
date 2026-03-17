import os
import json
import streamlit as st
from streamlit_extras.colored_header import colored_header
from streamlit_extras.metric_cards import style_metric_cards
from prompts import (
    PROMPT_ATS_COMPATIBILITY_CHECK,
    PROMPT_GENERATE_COVER_LETTER,
    PROMPT_JD_INSIGHTS,
    PROMPT_OPTIMIZED_COMPARISON,
    PROMPT_OPTIMIZE_RESUME,
    PROMPT_RESUME_FEEDBACK,
    PROMPT_RESUME_PERCENTAGE_MATCH,
    PROMPT_SKILLS_GAP_ANALYSIS,
)
from utils import ExtractResumeText, SendRequest, CreatePDF

# Streamlit App Layout Configuration
st.set_page_config(page_title="ResumePerfector.ai", layout="wide")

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
            os.remove(generated_path)
        else:
            st.error("There was an issue generating the optimized resume.")
    else:
        st.warning("Please upload a resume to proceed!")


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

if st.session_state.optimized_resume_comparisons:
    latest_comparison = st.session_state.optimized_resume_comparisons[-1]
    _render_comparison_panel(latest_comparison)
