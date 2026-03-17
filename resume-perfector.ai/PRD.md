# PRD — Product Requirements Document

## 1. Product Overview

**ResumePerfector.ai** is a GenAI-powered web application that helps job seekers optimize their resumes for Applicant Tracking Systems (ATS). Users paste a job description, upload their resume as a PDF, and receive AI-driven analysis — including keyword matching, skills gap identification, ATS compatibility scoring, and automated generation of optimized resumes and cover letters.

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

| #   | Feature                       | Type       | Trigger (Code)                        | Description                                                                 |
| --- | ----------------------------- | ---------- | ------------------------------------- | --------------------------------------------------------------------------- |
| 1   | **Job Description Input**     | Input      | `st.text_area` in `app.py:34`         | Free-text area for pasting a job description                                |
| 2   | **Resume Upload (PDF)**       | Input      | `st.file_uploader` in `app.py:42`     | Upload a PDF resume; text extracted via `PyPDF2`                            |
| 3   | **Job Description Insights**  | Analysis   | `submit1` → `prompt1`                 | Evaluates key responsibilities, required skills, qualifications from the JD |
| 4   | **Skills Gap Analysis**       | Analysis   | `submit2` → `prompt2`                 | Identifies missing/underdeveloped skills vs. the JD                         |
| 5   | **Resume Percentage Match**   | Analysis   | `submit3` → `prompt3`                 | Provides a % match score comparing resume to JD                             |
| 6   | **ATS Compatibility Check**   | Analysis   | `submit4` → `prompt4`                 | Flags formatting issues, missing keywords, ATS-hostile content              |
| 7   | **Resume Feedback**           | Analysis   | `submit5` → `prompt5`                 | Professional feedback on clarity, structure, alignment                      |
| 8   | **Generate Optimized Resume** | Generation | `submit6` → `prompt6` → `CreatePDF()` | Rewrites resume content and generates a downloadable PDF                    |
| 9   | **Generate Cover Letter**     | Generation | `submit7` → `prompt7` → `CreatePDF()` | Produces a tailored cover letter as a downloadable PDF                      |

---

## 4. Functional Requirements

### FR-1: Job Description Input

- The system shall accept free-text job descriptions via a text area.
- The text area shall include placeholder text and a help tooltip.

### FR-2: Resume Upload

- The system shall accept PDF-format resume uploads (up to 200MB per Streamlit default).
- The system shall extract text content from all pages of the uploaded PDF using `PyPDF2`.
- The system shall display a success message upon successful upload.

### FR-3: AI Analysis (Prompts 1–5)

- The system shall send the job description text + extracted resume text + a task-specific prompt to the Gemini 2.5 Flash model.
- The system shall display the AI-generated response as formatted text in the main content area.
- The system shall show a warning if no resume is uploaded when an analysis button is clicked.

### FR-4: PDF Generation (Prompts 6–7)

- The system shall generate an optimized resume or cover letter by sending content through Gemini and formatting the result as a PDF via `FPDF`.
- The generated PDF shall use Courier font, 10pt, with 10mm margins.
- The output file shall be named `{original_name}_Optimized_{ddMMYYYY-HHmmss}.pdf`.
- The system shall provide a download button for the generated file.

### FR-5: Navigation Sidebar

- The sidebar shall display navigation hints explaining each section of the app.
- The sidebar shall credit the creator with a link to LinkedIn.

---

## 5. Non-Functional Requirements

| Category          | Requirement                                                                          |
| ----------------- | ------------------------------------------------------------------------------------ |
| **Performance**   | AI responses depend on Gemini API latency; no local caching currently implemented    |
| **Security**      | API key stored in `.env` file; loaded via `python-dotenv`                            |
| **Portability**   | Dev container config (Python 3.11 on Debian Bullseye) provided for Codespaces/Docker |
| **Scalability**   | Single-user Streamlit app; no multi-tenancy or session persistence                   |
| **Availability**  | Runs locally on port 8501; no production deployment infrastructure                   |
| **Compatibility** | Requires Python 3.10+; browser-based UI via Streamlit                                |

---

## 6. Success Metrics / KPIs

| KPI                          | Description                                                            | Measurement                                        |
| ---------------------------- | ---------------------------------------------------------------------- | -------------------------------------------------- |
| **Resume Match Improvement** | Users achieve a higher % match after using "Generate Optimized Resume" | Compare before/after match scores                  |
| **Feature Adoption Rate**    | Which analysis buttons are used most frequently                        | Streamlit analytics / click tracking               |
| **User Retention**           | Repeat visits per user                                                 | Session-based tracking (not currently implemented) |
| **PDF Download Rate**        | How often users download generated resumes/cover letters               | Track download button clicks                       |
| **Error Rate**               | Frequency of API failures or PDF generation errors                     | Application logging (not currently implemented)    |
