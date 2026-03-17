# PRD — Product Requirements Document

🔄 Last updated: Phase 3 (R1-R5) after Phase 1 (A1-A3) and Phase 2 (Feature 1-2) implementation

## 1. Product Overview

**ResumePerfector.ai** is a GenAI-powered web application that helps job seekers optimize their resumes for Applicant Tracking Systems (ATS). Users paste a job description, upload their resume as PDF or DOCX, and receive AI-driven analysis — including keyword matching, skills gap identification, ATS compatibility scoring, and automated generation of optimized resumes and cover letters.

The product is built as a single-page Streamlit application backed by Google's Gemini 2.5 Flash model.

---

## 2. Target Users

| Persona                  | Description                                                                              | Core Problem                                                                          |
| ------------------------ | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| **Active Job Seekers**   | Professionals actively applying to roles in tech (Data Science, Full Stack, GenAI, Java) | Their resumes get filtered out by ATS before a human ever reads them                  |
| **Career Transitioners** | People shifting between tech domains                                                     | They don't know which skills to highlight or what keywords matter for a new role      |
| **Recent Graduates**     | Entry-level candidates with limited experience                                           | They struggle to align academic/project experience with professional job descriptions |

### Core Problems Solved

- Resumes are rejected by ATS due to missing keywords, poor formatting, or misalignment with job descriptions.
- Candidates lack visibility into _why_ their resume doesn't match a job posting.
- Writing tailored cover letters for each application is time-consuming.

---

## 3. Current Feature Inventory (Derived from Codebase)

| #   | Feature                                 | Type       | Trigger (Code)                                             | Description                                                                   |
| --- | --------------------------------------- | ---------- | ---------------------------------------------------------- | ----------------------------------------------------------------------------- |
| 1   | **Job Description Input**               | Input      | `st.text_area` in `app.py`                                 | Free-text area for pasting a job description                                  |
| 2   | **Resume Upload (PDF or DOCX)**         | Input      | `st.file_uploader` in `app.py`                             | Upload PDF or DOCX; PDF uses `PyPDF2` + OCR fallback, DOCX uses `python-docx` |
| 3   | **Job Description Insights**            | Analysis   | `submit1` → `PROMPT_JD_INSIGHTS`                           | Evaluates key responsibilities, required skills, qualifications from the JD   |
| 4   | **Skills Gap Analysis**                 | Analysis   | `submit2` → `PROMPT_SKILLS_GAP_ANALYSIS`                   | Identifies missing/underdeveloped skills vs. the JD                           |
| 5   | **Resume Percentage Match Dashboard**   | Analysis   | `submit3` → `PROMPT_RESUME_PERCENTAGE_MATCH`               | Returns structured JSON; app renders overall ATS score and category bars      |
| 6   | **ATS Compatibility Dashboard**         | Analysis   | `submit4` → `PROMPT_ATS_COMPATIBILITY_CHECK`               | Structured ATS analysis with score breakdown and actions                      |
| 7   | **Resume Feedback Dashboard**           | Analysis   | `submit5` → `PROMPT_RESUME_FEEDBACK`                       | Structured feedback with score breakdown and key action items                 |
| 8   | **Generate Optimized Resume**           | Generation | `submit6` → `PROMPT_OPTIMIZE_RESUME` → `CreatePDF()`       | Rewrites resume content, supports before/after comparison and PDF download    |
| 9   | **Generate Cover Letter**               | Generation | `submit7` → `PROMPT_GENERATE_COVER_LETTER` → `CreatePDF()` | Produces a tailored cover letter as a downloadable PDF                        |
| 10  | **Session-Persistent Analysis History** | UX         | `st.session_state.analysis_results`                        | Preserves latest and previous analyses in the same session                    |
| 11  | **Score Comparison History**            | UX         | `st.session_state.score_history`                           | Tracks score deltas across structured analysis runs                           |

---

## 4. Functional Requirements

### FR-1: Job Description Input

- The system shall accept free-text job descriptions via a text area.
- The text area shall include placeholder text and a help tooltip.

### FR-2: Resume Upload

- The system shall accept PDF and DOCX resume uploads (up to 200MB per Streamlit default).
- For PDF uploads, the system shall extract text using `PyPDF2` and attempt OCR fallback when machine text extraction is very low.
- For DOCX uploads, the system shall extract paragraph text using `python-docx`.
- The system shall warn users when OCR fallback is used or when extracted text is very limited.
- The system shall display a success message upon successful upload.

### FR-3: AI Analysis (Prompts 1–5)

- The system shall send the job description text + extracted resume text + a task-specific prompt to the Gemini 2.5 Flash model.
- The system shall validate that job description input is non-empty before analysis.
- The system shall show a loading spinner during analysis requests.
- For match, ATS, and feedback analyses, the system shall parse structured JSON responses and render:
  - overall ATS score using metric cards,
  - category breakdown bars,
  - top action items.
- The system shall persist analysis outputs in session state and allow viewing previous analyses.
- The system shall show a warning if no resume is uploaded when an analysis button is clicked.

### FR-4: PDF Generation (Prompts 6–7)

- The system shall generate an optimized resume or cover letter by sending content through Gemini and formatting the result as a PDF via `fpdf2`.
- The generated PDF shall use improved spacing/margins and Unicode-capable font selection where available.
- The output file shall be named `{original_name}_Optimized_{ddMMYYYY-HHmmss}.pdf`.
- The generated file shall be created in a temporary location and loaded into memory for download.
- For optimized resumes, the system shall show side-by-side before/after comparison in the UI.
- The system shall provide a download button for the generated file.

### FR-5: Navigation Sidebar

- The sidebar shall display a functional quick usage guide with step-by-step instructions.
- The sidebar shall credit the creator with a link to LinkedIn.

---

## 5. Non-Functional Requirements

| Category          | Requirement                                                                                 |
| ----------------- | ------------------------------------------------------------------------------------------- |
| **Performance**   | AI responses are cached for repeated JD + resume + prompt combinations via `@st.cache_data` |
| **Security**      | API key loaded from `.env`; `.env.example` template provided to avoid key exposure          |
| **Portability**   | Dev container config (Python 3.11 on Debian Bullseye) provided for Codespaces/Docker        |
| **Scalability**   | Single-user Streamlit app with session-state persistence per user session                   |
| **Availability**  | Runs locally on port 8501; no production deployment infrastructure                          |
| **Compatibility** | Requires Python 3.10+; browser-based UI via Streamlit; OCR quality depends on local tooling |
| **Observability** | Structured logging added for model requests, OCR fallback, and PDF generation               |

---

## 6. Success Metrics / KPIs

| KPI                          | Description                                                            | Measurement                                        |
| ---------------------------- | ---------------------------------------------------------------------- | -------------------------------------------------- |
| **Resume Match Improvement** | Users achieve a higher % match after using "Generate Optimized Resume" | Compare before/after match scores                  |
| **Dashboard Parse Success**  | Structured analyses successfully render as score dashboards            | Ratio of parsed JSON responses to total runs       |
| **Feature Adoption Rate**    | Which analysis buttons are used most frequently                        | Streamlit analytics / click tracking               |
| **User Retention**           | Repeat visits per user                                                 | Session-based tracking (not currently implemented) |
| **PDF Download Rate**        | How often users download generated resumes/cover letters               | Track download button clicks                       |
| **Error Rate**               | Frequency of API failures or PDF generation errors                     | Application logging output                         |
