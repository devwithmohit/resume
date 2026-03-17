# IMPROVEMENTS.md — Improvement & Roadmap

---

## Section A — Current Improvements

### A1. UI/UX Improvements

| #   | Improvement                                | File(s)        | Details                                                                                                                                                                                                                 |
| --- | ------------------------------------------ | -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Add a loading spinner during API calls** | `app.py:64-76` | Wrap `SendRequest()` calls in `st.spinner("Analyzing your resume...")`. Currently the UI appears frozen for 5–15s while waiting for Gemini.                                                                             |
| 2   | **Validate JD input before processing**    | `app.py:64-66` | `generate_response()` and `generate_pdf()` only check for uploaded file, not for empty JD text. An empty JD produces meaningless results. Add: `if not jd_input.strip(): st.warning("Please enter a job description.")` |
| 3   | **Persist results in session state**       | `app.py`       | Use `st.session_state` to store analysis results so users can switch between different analyses without losing previous outputs. Currently, clicking a new button erases the last response.                             |
| 4   | **Restore the file uploader label**        | `app.py:42`    | `label_visibility="collapsed"` hides the label from screen readers. Change to `label_visibility="visible"` or at minimum `"hidden"` (which keeps the accessible label).                                                 |
| 5   | **Move buttons out of the expander**       | `app.py:54`    | The expander buries the core CTAs behind an extra click. Display the buttons directly (or use `st.columns` for a grid layout) to reduce friction.                                                                       |
| 6   | **Improve sidebar to be functional**       | `app.py:13-18` | The sidebar navigation text is informational only — it doesn't link or scroll to anything. Either make it functional with anchor links or replace with a usage guide.                                                   |

### A2. Code Quality Improvements

| #   | Improvement                                           | File(s)            | Details                                                                                                                                                                                                                                 |
| --- | ----------------------------------------------------- | ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Remove dead commented-out code**                    | `utils.py:1-51`    | The first 51 lines are entirely commented-out legacy code (an older version of the same functions). This clutters the file and confuses readers. Delete it.                                                                             |
| 2   | **Wildcard import creates implicit coupling**         | `app.py:2`         | `from prompts import *` imports all 7 prompt variables into the global namespace. Use explicit imports: `from prompts import prompt1, prompt2, ..., prompt7`                                                                            |
| 3   | **Generated PDFs accumulate on disk**                 | `utils.py:115-119` | `CreatePDF()` writes files to the working directory with no cleanup. Over time this fills the disk. Either use `tempfile.NamedTemporaryFile()` or clean up after download.                                                              |
| 4   | **No error handling on API calls**                    | `utils.py:69-85`   | `SendRequest()` has no try/except. A Gemini API timeout, rate limit, or invalid key will crash the app with an unhandled exception. Wrap in try/except and return a user-friendly error.                                                |
| 5   | **Hardcoded model name**                              | `utils.py:82`      | `"models/gemini-2.5-flash"` is hardcoded. Move to a constant or environment variable for easier model updates.                                                                                                                          |
| 6   | **Prompt variables use numbered names**               | `prompts.py`       | `prompt1` through `prompt7` are non-descriptive. Use meaningful names like `PROMPT_JD_INSIGHTS`, `PROMPT_SKILLS_GAP`, etc.                                                                                                              |
| 7   | **`test.py` is not a test**                           | `test.py`          | This file is a manual API connectivity check, not an automated test. Either rename it (e.g., `check_api.py`) or replace it with actual unit tests using pytest.                                                                         |
| 8   | **latin-1 encoding lossy for non-Western characters** | `utils.py:111`     | `.encode("latin-1", "replace").decode("latin-1")` silently replaces non-Latin characters with `?`. This breaks resumes with names/content in non-Western scripts. Use a Unicode-capable PDF library or `FPDF2` with UTF-8 font support. |
| 9   | **API key exposed in `.env`**                         | `.env`             | The `.env` file contains a real Google API key in plaintext. While `.gitignore` lists `.env`, this key should be rotated immediately and `.env.example` should be provided with a placeholder instead.                                  |

### A3. Existing Feature Improvements

| #   | Improvement                                      | Feature                        | Details                                                                                                                                                                                                                |
| --- | ------------------------------------------------ | ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Resume Match % lacks structured output**       | Resume Percentage Match        | The AI returns free-form text. The prompt should request a specific JSON or markdown structure (e.g., `Overall Match: 73%` followed by a breakdown table) for consistent, parseable results.                           |
| 2   | **Generated PDFs look unprofessional**           | Optimize Resume / Cover Letter | Courier 10pt with 10mm margins produces visually poor output. Use a proportional font (Helvetica/Arial), proper heading hierarchy, and better spacing.                                                                 |
| 3   | **Cover letter uses placeholder text in prompt** | Generate Cover Letter          | `prompt7` contains `[Company Name]` and `[specific project, technology, or industry]` as literal placeholders rather than instructing the model to extract them from the JD. This can produce template-looking output. |
| 4   | **Optimize Resume prompt has a placeholder**     | Generate Optimized Resume      | `prompt6` contains `[insert domain]` literally in the text — this should either be removed or dynamically populated from the JD.                                                                                       |
| 5   | **No side-by-side before/after comparison**      | Optimize Resume                | Users can't compare their original resume with the optimized version. Displaying both in columns (`st.columns(2)`) would be valuable.                                                                                  |

---

## Section B — New Feature Suggestions

### Feature 1: Interactive Resume Score Dashboard

**Problem it solves:**
Currently, users get text-only analysis results that are hard to scan and impossible to compare across iterations. A user who optimizes their resume has no quick way to see if their score improved — they must re-read paragraphs of AI text.

**Proposed solution:**
After any analysis is run, display a structured dashboard at the top of the results area showing:

- **Overall ATS Score**: A numeric score (0–100) displayed as a circular gauge or progress bar.
- **Category Breakdown**: Individual scores for Keywords Match, Skills Alignment, Formatting, Experience Relevance — shown as horizontal bar charts.
- **Key Action Items**: Top 3 bulleted improvements extracted from the AI response.

**Implementation approach:**

1. Modify the prompts (`prompt3`, `prompt4`, `prompt5`) to request a structured JSON response with numeric scores and categories alongside the text analysis.
2. In `app.py`, parse the JSON portion of the AI response.
3. Use `st.metric()` for the overall score, `st.progress()` bars for category breakdowns, and `st.info()` blocks for action items.
4. Store scores in `st.session_state` so users can compare before/after optimization scores.

No new dependencies required — all components are native Streamlit.

---

### Feature 2: Multi-Format Resume Upload (DOCX + Image-Based PDFs)

**Problem it solves:**
The app only accepts PDF files and only extracts machine-readable text. Users with `.docx` resumes must manually convert to PDF first. Users with scanned/image-based PDF resumes get empty or garbled text extraction, leading to useless AI analysis with no error message explaining why.

**Proposed solution:**

- Accept `.docx` files alongside `.pdf` in the file uploader.
- For DOCX: extract text using `python-docx`.
- For image-based PDFs: detect when `PyPDF2` extracts little/no text, then fall back to OCR using `pytesseract` + `pdf2image` (already in `requirements.txt` but unused).
- Show a clear warning if text extraction yields very little content, asking the user to try a different format.

**Implementation approach:**

1. Update `st.file_uploader` to accept `["pdf", "docx"]`.
2. Add a `ExtractDOCX(file)` function in `utils.py` using `python-docx`.
3. In `ExtractPDF()`, add a check: if extracted text is < 50 characters, attempt OCR via `pdf2image` → `pytesseract`.
4. Add `python-docx` and `pytesseract` to `requirements.txt`.
5. Display a warning when falling back to OCR, explaining it may be less accurate.

---

### Recommendations

1. **Add `@st.cache_data` to `SendRequest()`** — Cache AI responses keyed on (JD hash + resume hash + prompt) to avoid redundant API calls when users click the same button twice. This reduces latency and API costs with zero UX change.

2. **Adopt `streamlit-extras` for enhanced components** — The `streamlit-extras` package provides `colored_header`, `metric_cards`, and `annotated_text` components that would improve visual hierarchy and make analysis results more scannable, without leaving the Streamlit ecosystem.

3. **Add structured logging with `loguru` or Python `logging`** — Currently there is zero logging. API failures, PDF generation errors, and usage patterns are invisible. Adding basic logging to `SendRequest()` and `CreatePDF()` would support debugging and future analytics.

4. **Use `FPDF2` instead of `FPDF`** — `FPDF2` (the maintained fork) supports Unicode/UTF-8 fonts natively, solving the latin-1 encoding issue that corrupts non-Western characters in generated PDFs. It's a drop-in replacement.

5. **Add a `.env.example` file** — Provide a template `.env.example` with `GOOGLE_API_KEY=your_api_key_here` so new contributors know what environment variables are required without exposing real keys.
