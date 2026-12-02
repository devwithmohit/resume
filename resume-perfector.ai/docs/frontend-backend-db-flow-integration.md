# Frontend-Backend-DB Flow Integration

## Purpose

This document maps end-to-end flow across Streamlit UI (frontend), Python services (backend logic), and SQLite persistence.

## 1. Layer Responsibilities

- Frontend (app.py + views/\*): render forms, buttons, cards, charts, and user feedback.
- Backend (services/\* + utils.py): AI calls, PDF generation, diff logic, zip packaging.
- Data layer (data/store.py): schema creation and CRUD operations.

## 2. Integration Flows

## 2.1 Job Application Tracker

1. User submits tracker form.
2. Frontend validates required fields.
3. Backend calls data.store.create_application().
4. DB inserts into applications.
5. UI refreshes board columns by status.

## 2.2 Generate Optimized Resume + Save Version

1. User clicks Generate Optimized Resume.
2. Existing flow generates optimized text.
3. Backend stores version snapshot via save_resume_version().
4. Optional link to selected application_id.
5. UI shows comparison and version label.

## 2.3 Persist ATS Score History

1. Analysis prompt returns structured JSON.
2. Frontend parses JSON and renders dashboard.
3. Backend computes job_hash/resume_hash.
4. data.store.save_score_run() writes to score_history.
5. Trend view queries and plots historical records.

## 2.4 Version Diff and Restore

1. User selects two versions.
2. Backend service computes diff output.
3. UI renders before/after with highlights.
4. Restore action sets selected content as active draft.

## 2.5 One-Click Application Pack

1. User clicks Generate Application Pack.
2. Backend runs 3 generation tasks: optimized resume, cover letter, prep notes.
3. services.application_pack creates zip bytes.
4. UI exposes one download button.
5. Metadata saved to documents table.

## 2.6 Auth-Scoped Data (Optional)

1. Auth provider returns user_id after login.
2. Frontend stores user context in session state.
3. Every data call includes user_id filter.
4. DB queries return only user-scoped records.

## 3. Error Handling Strategy

- Frontend: user-friendly warning/error blocks.
- Backend: typed failures with safe fallback messages.
- Data layer: transaction rollback on write failures.
- Logging: operation name + user/application context.

## 4. Minimal Build Sequence

1. Add data/store.py and initialize schema.
2. Integrate tracker form and board.
3. Persist score_history and resume_versions.
4. Add diff and application pack services.
5. Add auth context gates.
