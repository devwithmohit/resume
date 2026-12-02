# SYSTEM_DESIGN.md — System Design Document

🔄 Last updated: Documentation alignment for 6 roadmap features in docs/features.md

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     USER (Browser)                      │
│              http://localhost:8501                       │
└─────────────────┬───────────────────────────────────────┘
                  │  HTTP (Streamlit WebSocket)
                  ▼
┌─────────────────────────────────────────────────────────┐
│              STREAMLIT APPLICATION (app.py)              │
│                                                         │
│  ┌──────────────┐  ┌─────────────┐  ┌───────────────┐  │
│  │  UI Layer    │  │  Prompt     │  │  Utility      │  │
│  │  (app.py)    │──│  Engine     │──│  Functions    │  │
│  │              │  │ (prompts.py)│  │  (utils.py)   │  │
│  └──────────────┘  └─────────────┘  └───────┬───────┘  │
│                                             │           │
└─────────────────────────────────────────────┼───────────┘
                                              │
                  ┌───────────────────────────┼──────┐
                  │                           │      │
                  ▼                           ▼      ▼
        ┌─────────────────┐         ┌──────────┐ ┌──────────┐
        │  Google Gemini  │         │  PyPDF2  │ │  FPDF    │
        │  2.5 Flash API  │         │ (Read)   │ │ (Write)  │
        │  (genai SDK)    │         │          │ │          │
        └─────────────────┘         └──────────┘ └──────────┘
```

      Additional integrations now include `python-docx` (DOCX parsing), `pdf2image` + `pytesseract` (OCR fallback), and `streamlit-extras` (UI enhancements).

---

## 2. Component Breakdown

### 2.1 `app.py` — UI & Orchestration Layer

**Responsibility:** Renders the Streamlit interface, handles user input (JD text + PDF/DOCX upload), maps button clicks to prompts, parses structured model output, and delegates processing to utility functions.

| Element                          | Role                                                                                        |
| -------------------------------- | ------------------------------------------------------------------------------------------- |
| `st.set_page_config()`           | Sets page title and wide layout                                                             |
| `st.text_area()`                 | Captures job description input                                                              |
| `st.file_uploader()`             | Accepts PDF/DOCX resume uploads                                                             |
| `st.columns()` + 7 `st.button()` | Presents analysis/generation actions without expander                                       |
| `generate_response()`            | Orchestrates: extract text → call AI → parse structured JSON (if present) → persist results |
| `generate_pdf()`                 | Orchestrates: extract text → call AI → create temporary PDF → store bytes for download      |
| `st.session_state` stores        | Persists analyses, score history, generated files, and optimized before/after comparisons   |

### 2.2 `prompts.py` — Prompt Engine

**Responsibility:** Stores 7 named prompt templates (`PROMPT_*`) that define the AI's role and task for each feature.

| Prompt Constant                  | Feature                   | AI Role              |
| -------------------------------- | ------------------------- | -------------------- |
| `PROMPT_JD_INSIGHTS`             | Job Description Insights  | Technical HR Manager |
| `PROMPT_SKILLS_GAP_ANALYSIS`     | Skills Gap Analysis       | Technical HR Manager |
| `PROMPT_RESUME_PERCENTAGE_MATCH` | Resume Percentage Match   | Technical HR Manager |
| `PROMPT_ATS_COMPATIBILITY_CHECK` | ATS Compatibility Check   | Technical HR Manager |
| `PROMPT_RESUME_FEEDBACK`         | Resume Feedback           | ATS Expert           |
| `PROMPT_OPTIMIZE_RESUME`         | Generate Optimized Resume | Resume Rewriter      |
| `PROMPT_GENERATE_COVER_LETTER`   | Generate Cover Letter     | Cover Letter Writer  |

### 2.3 `utils.py` — Core Business Logic

**Responsibility:** Contains all external integrations and data processing.

| Function                                       | Responsibility                                                                                      |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `SendRequest(input_text, pdf_content, prompt)` | Constructs a combined prompt and calls Gemini with `@st.cache_data` caching and error handling      |
| `ExtractResumeText(file)`                      | Routes extraction by file type (PDF/DOCX), with OCR fallback and user-facing extraction messages    |
| `ExtractPDF(file)` / `ExtractDOCX(file)`       | File-type specific extractors for PDF (`PyPDF2`) and DOCX (`python-docx`)                           |
| `CreatePDF(text, input_filename)`              | Generates a styled PDF via `fpdf2`, writes to temporary file, returns temp path + download filename |

### 2.4 `check_api.py` — API Smoke Test

**Responsibility:** Validates API key connectivity and lists available Gemini models. Not a test suite — a manual debugging script.

### 2.5 `.devcontainer/devcontainer.json` — Dev Environment

**Responsibility:** Configures a GitHub Codespaces / VS Code Dev Container with Python 3.11, auto-installs dependencies, and auto-starts the Streamlit server on port 8501.

---

## 3. Data Models & Persistence

ResumePerfector.ai uses **local SQLite (`data/store.py`)** with `PRAGMA foreign_keys = ON` and 6 tables (`users`, `applications`, `documents`, `events`, `score_history`, `resume_versions`).

- **Tenant Isolation**: Every read, update, and delete requires a non-empty `user_id` (authenticated user ID or isolated `guest_<uuid>` session namespace).
- **Password Security**: Salted `pbkdf2_sha256` (260,000 iterations) via `hashlib.pbkdf2_hmac`; `password_hash` is never returned to session state.
- **Artifact Persistence**: Generated PDFs and ZIP application packs are stored as `BLOB` bytes in `documents.content_bytes` (no stale `/tmp/...` paths) for durable ownership-checked re-download.
- **Validation & Baseline**: `services/schemas.py` validates and clamps LLM JSON payloads (`[0, 100]`); `services/baseline_scorer.py` computes a deterministic lexical/TF-cosine baseline alongside LLM heuristic scores.

---

## 4. API Structure

### External API: Google Gemini

| Property | Value                                                                |
| -------- | -------------------------------------------------------------------- |
| SDK      | `google-generativeai` (via `google.genai.Client`)                    |
| Model    | `models/gemini-2.5-flash`                                            |
| Auth     | API key via `GOOGLE_API_KEY` env variable                            |
| Method   | `client.models.generate_content(model, contents)`                    |
| Input    | Single concatenated string: JD + Resume text + Task prompt           |
| Output   | `response.text` (JSON for dashboard-enabled prompts; text otherwise) |

### Internal "API" (Function Calls)

| Function                                       | Input                                | Output                                         |
| ---------------------------------------------- | ------------------------------------ | ---------------------------------------------- |
| `ExtractResumeText(file)`                      | Streamlit `UploadedFile` object      | `(text, extraction_message)`                   |
| `SendRequest(input_text, pdf_content, prompt)` | Three strings                        | AI response text                               |
| `CreatePDF(text, input_filename)`              | AI response text + original filename | `(temp_pdf_path, download_filename)` or `None` |

**There are no REST endpoints, no backend server, no authentication layer.** Streamlit handles HTTP natively.

---

## 5. Tech Stack Summary

| Layer               | Technology                                              | Rationale                                                                    |
| ------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------------- |
| **Frontend**        | Streamlit                                               | Rapid prototyping; built-in widgets for text, file upload, buttons, download |
| **UI Enhancements** | streamlit-extras                                        | Colored headers and metric card styling for better scanability               |
| **AI/LLM**          | Google Gemini 2.5 Flash (via `google-generativeai` SDK) | Fast inference, cost-effective, good at structured text tasks                |
| **PDF Reading**     | PyPDF2                                                  | Lightweight PDF text extraction                                              |
| **OCR**             | pdf2image + pytesseract                                 | Fallback extraction for scanned/image-based PDFs                             |
| **DOCX Reading**    | python-docx                                             | Native DOCX text extraction                                                  |
| **PDF Writing**     | fpdf2                                                   | Unicode-capable and maintained PDF generation                                |
| **Config**          | python-dotenv                                           | Loads API keys from `.env`                                                   |
| **Observability**   | Python logging                                          | Structured logs for request and generation failures                          |
| **Dev Environment** | VS Code Dev Containers / Codespaces                     | Reproducible development setup                                               |
| **Language**        | Python 3.11                                             | Ecosystem support for ML/AI libraries                                        |

**Notable absence:** No database, no authentication, no testing framework, no CI/CD pipeline.

---

## 7. Roadmap Architecture (6 New Features)

This section defines how the 6 roadmap features in docs/features.md integrate with the existing Streamlit application.

### 7.1 Job Application Tracker

- Add a local persistence layer using SQLite.
- New module boundaries:
  - data/store.py: schema initialization and CRUD queries
  - views/tracker.py: add/edit forms and Kanban-like status columns
- Core entities:
  - applications(company, role, link, status, date_applied, follow_up_date)
  - documents(application_id, type, filename, created_at)
  - events(application_id, event_type, event_date, note)

### 7.2 JD Keyword Gap Auto-Fixer

- Add prompt-driven JSON suggestions for missing keywords and rewritten bullets.
- Parse and stage editable suggestions in session state before final PDF generation.
- Reuse existing SendRequest() path with a dedicated prompt contract.

### 7.3 ATS Score Trend Dashboard (Persistent)

- Persist score output beyond session using score_history table.
- Use job hash + resume hash + timestamp to track longitudinal improvements.
- Add filtered trend charts in UI by company, role, and date range.

### 7.4 Resume Versioning and Diff

- Store snapshots of resume text in a resume_versions table.
- Build textual diffs using Python difflib for before/after rendering.
- Provide restore action to promote older snapshot to active draft.

### 7.5 One-Click Tailored Application Pack

- Add orchestration service that generates optimized resume, cover letter, and prep notes.
- Build a zip artifact with all outputs using Python zipfile.
- Persist generated artifact metadata in documents table.

### 7.6 Basic User Accounts (Optional)

- Introduce auth provider (Supabase/Firebase) and user-scoped records.
- Extend all tables with user_id for tenancy.
- Enforce user context at read/write boundaries in data/store.py.

### 7.7 Cross-Cutting Updates Needed

- Data persistence: move key session-only records to SQLite-backed storage.
- Contracts: define JSON contracts for new AI prompts and response parsing.
- Reliability: add retry + parse-fallback where strict JSON is required.
- Security: phase in user authentication before multi-device sync.

---

## 6. Scalability & Performance Considerations

### Current Limitations

| Concern                | Current State                                                            | Impact                                                         |
| ---------------------- | ------------------------------------------------------------------------ | -------------------------------------------------------------- |
| **Single-threaded**    | Streamlit runs one Python process                                        | Cannot handle concurrent users efficiently                     |
| **Cache scope**        | `@st.cache_data` is active for repeated inputs in Streamlit context      | Reduces repeated API calls but cache invalidation is basic     |
| **No rate limiting**   | Unlimited API calls per session                                          | Risk of hitting Gemini API quotas / incurring unexpected costs |
| **File system writes** | Generated PDFs are created in temp files and removed after loading bytes | Greatly reduces disk accumulation risk                         |
| **No streaming**       | Full API response awaited before display                                 | Long wait times with no user feedback during processing        |
| **Large PDF handling** | OCR fallback supports low-text scanned PDFs                              | OCR accuracy depends on local OCR binaries and image quality   |
| **Session management** | Session state stores analyses and score history                          | Data still resets when session ends                            |
| **API key exposure**   | Single shared API key                                                    | No per-user authentication or usage tracking                   |

### Scaling Path (If Needed)

1. Expand cache key strategy with content hashing to reduce memory pressure for large payloads
2. Add tests for JSON response parsing and OCR fallback behavior
3. Stream Gemini responses for better perceived performance
4. Add user authentication for multi-tenant use
5. Deploy behind a reverse proxy (nginx) with proper HTTPS
