# FEATURES.md

## 1. Current Features (Already in App)

### Inputs and Uploads

- Job description input via text area.
- Resume upload supports PDF and DOCX.
- OCR fallback for scanned/image-based PDFs when text extraction is weak.

### AI Analysis

- Job Description Insights.
- Skills Gap Analysis.
- Resume Percentage Match (structured dashboard output).
- ATS Compatibility Check (structured dashboard output).
- Resume Feedback (structured dashboard output).

### AI Generation

- Generate Optimized Resume.
- Generate Cover Letter.
- Download generated document as PDF.

### UX and Session Experience

- Loading spinners during analysis and generation.
- Input validation for missing JD/resume.
- Analysis history stored in session state.
- Score history tracked in session state for comparison.
- Before/after comparison panel for optimized resumes.
- Enhanced comparison insights (summary, improvement score, keyword gains, rewrites, remaining gaps).

### Reliability and Quality

- API request caching (`@st.cache_data`) to reduce repeated calls.
- Configurable Gemini model via environment variable.
- Structured logging for model calls, extraction, OCR fallback, and PDF generation.
- Temporary-file PDF generation with cleanup.

---

## 2. New Real-World Features to Add

## Feature A: Job Application Tracker

### Problem it solves

Users optimize resumes for multiple jobs but lose track of where they applied, status, follow-up dates, and which resume version was used.

### What to add

- Track each application: company, role, link, status, date applied, follow-up date.
- Attach generated resume/cover letter version to each application.
- Simple Kanban-like status board: `Saved`, `Applied`, `Interview`, `Offer`, `Rejected`.

### Simple implementation steps

1. Add SQLite database (`applications`, `documents`, `events` tables).
2. Add Streamlit form to create/update applications.
3. Save generated files metadata (filename, timestamp, prompt type) and link to application ID.
4. Add status board view using `st.columns()` and filtered queries.
5. Add reminder badge for upcoming follow-up dates.

---

## Feature B: JD Keyword Gap Auto-Fixer

### Problem it solves

Users get gap analysis but still manually rewrite resume bullets. They need guided, one-click bullet improvement based on missing JD keywords.

### What to add

- Parse top missing keywords from JD.
- Suggest 3-5 rewritten bullet options for each weak resume section.
- One-click insert into optimized resume draft.

### Simple implementation steps

1. Add prompt that returns JSON: missing keywords + rewrite suggestions.
2. Build resume section parser (Experience, Skills, Projects) using heading heuristics.
3. Show suggestions in expandable cards with `Use this rewrite` buttons.
4. Store accepted rewrites in session state draft.
5. Regenerate final resume PDF from edited draft.

---

## Feature C: ATS Score Trend Dashboard (Across Sessions)

### Problem it solves

Current score comparison is session-only. Users need long-term progress tracking for repeated resume iterations.

### What to add

- Persist ATS scores by job and timestamp.
- Line chart of score progression.
- Best-performing version highlight.

### Simple implementation steps

1. Add `score_history` table in SQLite.
2. Save each structured analysis run (`overall`, category scores, job hash, resume hash).
3. Add chart using Streamlit chart components.
4. Add filters: by company, role, date range.
5. Add export (`CSV`) for historical score data.

---

## Feature D: Resume Versioning and Diff View

### Problem it solves

Users cannot clearly inspect exact text changes between versions at scale.

### What to add

- Version snapshots of resume content.
- Side-by-side text diff with added/removed highlights.
- Label versions (`v1`, `v2`, `Final for Company X`).

### Simple implementation steps

1. Save each resume text snapshot with metadata in DB.
2. Use Python `difflib` to compute word/line diff.
3. Render diff in Streamlit with simple color highlights (HTML-safe markdown).
4. Add `Restore this version` action.
5. Add `Generate PDF from this version` action.

---

## Feature E: One-Click Tailored Application Pack

### Problem it solves

Users currently run multiple buttons separately. They need a single flow that outputs everything needed for applying.

### What to add

- One button generates: optimized resume + cover letter + quick interview prep notes.
- Pack all outputs into a downloadable ZIP.

### Simple implementation steps

1. Add `Generate Application Pack` action button.
2. Run 3 prompts in sequence with shared JD + resume context.
3. Generate PDFs for resume and cover letter; generate markdown/text for prep notes.
4. Zip files with `zipfile` module.
5. Offer one download button for the package.

---

## Feature F: Basic User Accounts (Optional but Practical)

### Problem it solves

Without login, user data/history is lost between devices and browser sessions.

### What to add

- Email/password login.
- User-scoped applications, versions, and scores.

### Simple implementation steps

1. Add lightweight auth provider (Supabase Auth or Firebase Auth).
2. Add user ID column to all persisted records.
3. Gate app screens by login state.
4. Add simple account page (name, export data, delete account).

---

## 3. Recommended Build Order (Simple and High Impact)

1. Job Application Tracker
2. ATS Score Trend Dashboard
3. One-Click Tailored Application Pack
4. Resume Versioning and Diff View
5. JD Keyword Gap Auto-Fixer
6. Basic User Accounts

Reason for this order:

- First build persistence and tracking (highest real-world value).
- Then add packaging and version control.
- Add deeper AI rewrite tooling after core workflow is stable.
- Add auth once data model and UX are mature.

---

## 4. Minimal Technical Setup for New Features

- Database: SQLite first (fast local setup), later migrate to Postgres if needed.
- New files to add initially:
  - `data/store.py` (DB models + CRUD)
  - `services/application_pack.py` (pack generation)
  - `services/versioning.py` (diff + restore)
  - `views/tracker.py` (application board UI)
- Keep prompts in `prompts.py` and return JSON where possible.
- Reuse current logging and caching pattern.

---

## 5. Success Metrics for New Features

- % users who create at least one tracked application.
- Average ATS score improvement over 3 iterations.
- Time saved per application (manual baseline vs one-click pack).
- Reuse rate of version restore/diff.
- Download rate of application packs.

---

## 6. Implementation Status (Live)

- Feature A (Job Application Tracker): **Completed**
  - SQLite schema (`applications`, `documents`, `events`), full CRUD (create, edit, status board, cascading delete), search/status/follow-up filters, follow-up due reminders, and durable artifact re-download.
- Feature B (JD Keyword Gap Auto-Fixer): **Completed**
  - Evidence-grounded JSON rewrite suggestions, missing keyword separation, and one-click insertion into the canonical `active_resume_draft` editor.
- Feature C (ATS Score Trend Dashboard): **Completed**
  - Persistent `score_history` table, analysis-type and date-range filters, trend chart, and CSV export.
- Feature D (Resume Versioning and Diff View): **Completed**
  - Persistent `resume_versions` table, `difflib` unified diff view, and one-click restore into `active_resume_draft`.
- Feature E (One-Click Tailored Application Pack): **Completed**
  - Orchestrated generation of optimized resume, cover letter, and interview prep notes packaged as a downloadable ZIP and persisted in `documents`.
- Feature F (Basic User Accounts & Tenant Isolation): **Completed**
  - Salted PBKDF2 authentication (`users` table), isolated `guest_<uuid>` session namespaces, session-state clearing on sign-out/switch, JSON data export, and account deletion.
- AI Reliability & Evaluation: **Completed**
  - `GeminiServiceError` separation with bounded retries, `services/schemas.py` JSON validation, `services/baseline_scorer.py` deterministic baseline, and `eval/evaluate_scoring.py` offline benchmark.

---

## 7. Build Reference Docs (Use While Implementing)

- docs/api-contract-and-db-schema.md
- docs/frontend-backend-db-flow-integration.md
- docs/user-flow.md
- docs/tech-stack.md

These documents must be treated as the source of truth while implementing remaining features.
