# SYSTEM_DESIGN.md — System Design Document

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

---

## 2. Component Breakdown

### 2.1 `app.py` — UI & Orchestration Layer

**Responsibility:** Renders the Streamlit interface, handles user input (JD text + PDF upload), maps button clicks to prompts, and delegates processing to utility functions.

| Element                              | Role                                                              |
| ------------------------------------ | ----------------------------------------------------------------- |
| `st.set_page_config()`               | Sets page title and wide layout                                   |
| `st.text_area()`                     | Captures job description input                                    |
| `st.file_uploader()`                 | Accepts PDF resume uploads                                        |
| `st.expander()` with 7 `st.button()` | Presents analysis/generation actions                              |
| `generate_response()`                | Orchestrates: extract PDF → call AI → display text result         |
| `generate_pdf()`                     | Orchestrates: extract PDF → call AI → create PDF → offer download |

### 2.2 `prompts.py` — Prompt Engine

**Responsibility:** Stores 7 hardcoded prompt templates (`prompt1`–`prompt7`) that define the AI's role and task for each feature.

| Prompt    | Feature                   | AI Role              |
| --------- | ------------------------- | -------------------- |
| `prompt1` | Job Description Insights  | Technical HR Manager |
| `prompt2` | Skills Gap Analysis       | Technical HR Manager |
| `prompt3` | Resume Percentage Match   | Technical HR Manager |
| `prompt4` | ATS Compatibility Check   | Technical HR Manager |
| `prompt5` | Resume Feedback           | ATS Expert           |
| `prompt6` | Generate Optimized Resume | Resume Rewriter      |
| `prompt7` | Generate Cover Letter     | Cover Letter Writer  |

### 2.3 `utils.py` — Core Business Logic

**Responsibility:** Contains all external integrations and data processing.

| Function                                       | Responsibility                                                                                         |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `SendRequest(input_text, pdf_content, prompt)` | Constructs a combined prompt (JD + Resume + Task) and calls Gemini 2.5 Flash via `google.genai.Client` |
| `ExtractPDF(file)`                             | Reads uploaded PDF using `PyPDF2.PdfReader`, concatenates text from all pages                          |
| `CreatePDF(text, input_filename)`              | Generates a PDF from AI output text using `FPDF`, saves with timestamped filename                      |

### 2.4 `test.py` — API Smoke Test

**Responsibility:** Validates API key connectivity and lists available Gemini models. Not a test suite — a manual debugging script.

### 2.5 `.devcontainer/devcontainer.json` — Dev Environment

**Responsibility:** Configures a GitHub Codespaces / VS Code Dev Container with Python 3.11, auto-installs dependencies, and auto-starts the Streamlit server on port 8501.

---

## 3. Data Models

This application has **no database and no persistent data models**. All data flows through in-memory during a single session:

```
Data Flow:
  1. User pastes JD text       → stored in Streamlit widget state (`jd_input`)
  2. User uploads PDF          → stored in Streamlit widget state (`uploaded_file`)
  3. PDF text extracted         → in-memory string (`pdf_content`)
  4. Combined prompt assembled  → in-memory string (JD + resume + task prompt)
  5. Gemini API response        → in-memory string (`response.text`)
  6. [For PDF gen] Output PDF   → written to local filesystem, served via download button
```

**No user data is persisted between sessions.** Generated PDFs are written to the server's working directory with no cleanup mechanism.

---

## 4. API Structure

### External API: Google Gemini

| Property | Value                                                      |
| -------- | ---------------------------------------------------------- |
| SDK      | `google-generativeai` (via `google.genai.Client`)          |
| Model    | `models/gemini-2.5-flash`                                  |
| Auth     | API key via `GOOGLE_API_KEY` env variable                  |
| Method   | `client.models.generate_content(model, contents)`          |
| Input    | Single concatenated string: JD + Resume text + Task prompt |
| Output   | `response.text` (unstructured text / markdown)             |

### Internal "API" (Function Calls)

| Function                                       | Input                                | Output                           |
| ---------------------------------------------- | ------------------------------------ | -------------------------------- |
| `ExtractPDF(file)`                             | Streamlit `UploadedFile` object      | Plain text string                |
| `SendRequest(input_text, pdf_content, prompt)` | Three strings                        | AI response text                 |
| `CreatePDF(text, input_filename)`              | AI response text + original filename | Generated PDF filepath or `None` |

**There are no REST endpoints, no backend server, no authentication layer.** Streamlit handles HTTP natively.

---

## 5. Tech Stack Summary

| Layer               | Technology                                              | Rationale                                                                    |
| ------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------------- |
| **Frontend**        | Streamlit                                               | Rapid prototyping; built-in widgets for text, file upload, buttons, download |
| **AI/LLM**          | Google Gemini 2.5 Flash (via `google-generativeai` SDK) | Fast inference, cost-effective, good at structured text tasks                |
| **PDF Reading**     | PyPDF2                                                  | Lightweight PDF text extraction                                              |
| **PDF Writing**     | FPDF                                                    | Simple PDF generation from text                                              |
| **Config**          | python-dotenv                                           | Loads API keys from `.env`                                                   |
| **Dev Environment** | VS Code Dev Containers / Codespaces                     | Reproducible development setup                                               |
| **Language**        | Python 3.11                                             | Ecosystem support for ML/AI libraries                                        |

**Notable absence:** No database, no caching, no authentication, no testing framework, no CI/CD pipeline.

---

## 6. Scalability & Performance Considerations

### Current Limitations

| Concern                   | Current State                                                             | Impact                                                            |
| ------------------------- | ------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| **Single-threaded**       | Streamlit runs one Python process                                         | Cannot handle concurrent users efficiently                        |
| **No caching**            | Every button click re-calls the Gemini API, even for the same JD + resume | Increased latency and API costs                                   |
| **No rate limiting**      | Unlimited API calls per session                                           | Risk of hitting Gemini API quotas / incurring unexpected costs    |
| **File system writes**    | Generated PDFs saved to server working directory                          | Disk fills up over time; files not cleaned up                     |
| **No streaming**          | Full API response awaited before display                                  | Long wait times with no user feedback during processing           |
| **Large PDF handling**    | `PyPDF2` extracts raw text only                                           | No handling for scanned/image-based PDFs; no size limits enforced |
| **No session management** | Streamlit session state not utilized                                      | Repeated uploads/analyses lost on page refresh                    |
| **API key exposure**      | Single shared API key                                                     | No per-user authentication or usage tracking                      |

### Scaling Path (If Needed)

1. Add `@st.cache_data` for repeated JD + resume combinations
2. Use Streamlit session state to persist results across interactions
3. Stream Gemini responses for better perceived performance
4. Move PDF generation to a background task / queue
5. Add user authentication for multi-tenant use
6. Deploy behind a reverse proxy (nginx) with proper HTTPS
