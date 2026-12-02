# ResumePerfector.ai

**ResumePerfector.ai** is a Streamlit-based LLM application that evaluates a candidate's resume (PDF or DOCX) against a target job description (JD), pairs **deterministic lexical/TF-cosine keyword scoring** with **Google Gemini (`google-genai`) heuristic analysis**, generates grounded resume rewrites and cover letters, and tracks applications, score history, and resume versions in local SQLite.

![ResumePerfector](ResumePerfector.png)

## Features

- **Dual Scoring (Deterministic + LLM Heuristic)**: Displays an objective lexical keyword coverage & TF-cosine baseline (`services/baseline_scorer.py`) alongside LLM-estimated heuristic alignment scores.
- **Job Description Insights & Skills Gap Analysis**: Identifies key role requirements and surfaces missing skills without inventing unverified qualifications.
- **Grounded Resume Optimization & Keyword Auto-Fixer**: Requires source-resume evidence snippets for rewritten bullets and separates grounded reframings from missing JD keywords.
- **Cover Letter & One-Click Application Pack**: Generates tailored cover letters, interview prep notes, and downloadable PDFs/ZIP packs.
- **Resume Versioning & Diff**: Stores snapshots in SQLite, computes unified diffs (`difflib`), and supports one-click restore into the active draft editor.
- **Job Application Tracker**: Full CRUD (create, edit, status board, delete with cascade), follow-up reminders/filters, event logs, and durable artifact re-download.
- **Multi-Tenant Security & Data Portability**: Salted PBKDF2 password hashing (`pbkdf2_sha256`, 260,000 iterations), strict per-user and per-guest-session isolation, session-state clearing on sign-out, and JSON/CSV export or account deletion.

## Architecture

- `app.py`: Streamlit UI, session/auth orchestration, and dual scoring dashboard.
- `utils.py`: `google-genai` client with typed `GeminiServiceError`, bounded retries, `ttl=3600` caching, PDF/DOCX extraction (paragraphs + tables), OCR fallback (`pdf2image` + `pytesseract`), resource bounds (10 MB, 15 PDF pages, 5 OCR pages), and `fpdf2` PDF generation.
- `prompts.py`: Grounded prompt templates with anti-hallucination rules and JSON output contracts.
- `services/schemas.py`: Strict JSON payload extraction and `[0, 100]` score clamping/validation.
- `services/baseline_scorer.py`: Deterministic lexical/TF-cosine baseline scorer.
- `services/application_pack.py` & `services/versioning.py`: In-memory ZIP builder and unified diff helper.
- `data/store.py`: SQLite persistence (`users`, `applications`, `documents`, `events`, `score_history`, `resume_versions`) with `PRAGMA foreign_keys = ON` and mandatory `user_id` scoping.
- `views/tracker.py`: Kanban-style application tracker UI with edit/delete/filter/artifact download.
- `eval/`: Synthetic benchmark dataset (`eval/fixtures/synthetic_pairs.json`) and CLI evaluation harness (`eval/evaluate_scoring.py`).

## Local Setup (Virtual Environment)

1. **Clone the repository** and navigate to the repository root:
   ```bash
   git clone https://github.com/shubhamprajapati7748/resume-perfector.ai
   cd resume-ai
   ```

2. **Create and activate a Python 3.11+ virtual environment**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
   *(Or using `uv`: `uv venv .venv && uv pip install --python .venv/bin/python -r resume-perfector.ai/requirements-dev.txt`)*

3. **Install dependencies**:
   ```bash
   pip install -r resume-perfector.ai/requirements-dev.txt
   ```

4. **Configure environment variables**:
   Copy `resume-perfector.ai/.env.example` to `resume-perfector.ai/.env` and set your Gemini API key:
   ```env
   GOOGLE_API_KEY=your_actual_api_key
   GEMINI_MODEL=models/gemini-2.5-flash
   ```

5. **Run the Streamlit app**:
   ```bash
   streamlit run resume-perfector.ai/app.py
   ```
   Open `http://localhost:8501` in your browser.

## Testing & Offline Evaluation

Run the offline unit test suite (all Gemini calls are mocked):
```bash
.venv/bin/pytest -v resume-perfector.ai/tests
```

Run the deterministic scoring evaluation benchmark:
```bash
PYTHONPATH=resume-perfector.ai .venv/bin/python -m eval.evaluate_scoring
```

## Deploying to Streamlit Community Cloud (Free Tier)

1. Push the repository to GitHub (ensure `.env` and `*.db` are **not** committed).
2. In Streamlit Community Cloud, create a new app pointing to `resume-perfector.ai/app.py`.
3. `resume-perfector.ai/packages.txt` automatically installs `tesseract-ocr` and `poppler-utils` for scanned PDF OCR.
4. In **App Settings -> Secrets**, add:
   ```toml
   GOOGLE_API_KEY = "your_actual_api_key"
   GEMINI_MODEL = "models/gemini-2.5-flash"
   ```

## Honest Limitations & Privacy

- **LLM Heuristic Scores**: AI match and ATS scores are LLM-estimated alignment heuristics, not official vendor ATS scores.
- **External API Data Transmission**: Uploaded resume text and job descriptions are sent to Google's Gemini API for processing.
- **Ephemeral Free-Tier Storage**: On Streamlit Community Cloud, local SQLite storage resets on container restarts. Use the in-app **Export My Data (JSON)**, **Score History CSV**, and **Download** buttons regularly.

## License

Distributed under the GNU General Public License v3.0. See [`LICENSE`](LICENSE) for more information.

## Contact

- Shubham Prajapati - [shubhamprajapati7748@gmail.com](mailto:shubhamprajapati7748@gmail.com)
