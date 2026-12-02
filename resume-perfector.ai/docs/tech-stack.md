# Tech Stack

## 1. Current Stack

- UI: Streamlit
- UI Enhancements: `streamlit-extras`
- AI: Google Gemini via `google-genai` (`genai.Client`, default `models/gemini-2.5-flash`)
- File Parsing: `PyPDF2`, `python-docx` (paragraphs and tables)
- OCR: `pdf2image`, `pytesseract` (bounded to 5 pages; requires `tesseract-ocr` and `poppler-utils`)
- PDF Generation: `fpdf2` (in-memory byte generation)
- Persistence: SQLite via Python stdlib `sqlite3` (6 tables, `PRAGMA foreign_keys = ON`)
- Deterministic Baseline & Eval: Python stdlib lexical/TF-cosine scorer (`services/baseline_scorer.py`) + `eval/`
- Testing & Linting: `pytest`, `ruff`, GitHub Actions CI
- Config: `python-dotenv` + `st.secrets` fallback
- Logging: Python `logging`
- Language: Python 3.11+

## 2. Services & Modules

- `data/store.py`: SQLite schema, migrations, PBKDF2 password hashing, strict `user_id` tenant isolation
- `services/schemas.py`: JSON extraction, `[0, 100]` score clamping, and payload validation
- `services/baseline_scorer.py`: Deterministic keyword coverage and TF-cosine baseline
- `services/application_pack.py`: In-memory ZIP archive generation
- `services/versioning.py`: `difflib` unified diff helper
- `views/tracker.py`: Application tracker board with CRUD, filters, and artifact re-download
- `eval/evaluate_scoring.py`: Offline synthetic benchmark runner
