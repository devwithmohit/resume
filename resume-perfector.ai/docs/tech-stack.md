# Tech Stack

## 1. Current Stack

- UI: Streamlit
- UI Enhancements: streamlit-extras
- AI: Google Gemini via google-generativeai
- File Parsing: PyPDF2, python-docx
- OCR: pdf2image, pytesseract
- PDF Generation: fpdf2
- Config: python-dotenv
- Logging: Python logging
- Language: Python 3.11+

## 2. Stack Additions for New Features

## Persistence and Data

- SQLite (builtin sqlite3) for local-first structured storage
- Optional future migration: PostgreSQL for multi-user production

## Services

- difflib (stdlib) for resume version diff
- zipfile (stdlib) for application pack archive generation
- hashlib (stdlib) for job/resume hash keys

## Optional Auth

- Supabase Auth or Firebase Auth for user login and tenancy

## 3. Why This Stack

- Minimal new dependencies.
- Fast local development.
- Easy production upgrade path.
- Strong fit with Streamlit + Python architecture.

## 4. Suggested Folder Structure

- data/store.py
- services/application_pack.py
- services/versioning.py
- views/tracker.py
- docs/api-contract-and-db-schema.md
- docs/frontend-backend-db-flow-integration.md
- docs/user-flow.md
- docs/tech-stack.md

## 5. Build and Ops Notes

- Initialize DB schema at app startup.
- Keep AI responses JSON-structured for reliable parsing.
- Add indexes before growth.
- Keep logs structured with operation context.
- Add tests for DB CRUD, parsing, and diff logic.
