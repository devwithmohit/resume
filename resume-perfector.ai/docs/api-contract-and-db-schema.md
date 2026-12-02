# API Contract and DB Schema

## Purpose

This document defines the internal API contracts and SQLite schema required for roadmap features A-F from docs/features.md.

## 1. Internal API Contracts

## 1.1 Application Tracker APIs (internal service layer)

### create_application(payload)

- Input:
  - company: string
  - role: string
  - link: string (optional)
  - status: one of Saved, Applied, Interview, Offer, Rejected
  - date_applied: YYYY-MM-DD (optional)
  - follow_up_date: YYYY-MM-DD (optional)
  - notes: string (optional)
- Output:
  - application_id: integer

### list_applications(filters)

- Input:
  - status: optional string
  - company: optional string
  - role: optional string
- Output:
  - array of application rows

### update_application_status(application_id, status)

- Input:
  - application_id: integer
  - status: enum value
- Output:
  - success: boolean

## 1.2 Score Persistence Contract

### save_score_run(payload)

- Input:
  - application_id: integer (nullable)
  - analysis_type: string
  - overall_score: integer 0-100
  - keywords_match: integer 0-100
  - skills_alignment: integer 0-100
  - formatting: integer 0-100
  - experience_relevance: integer 0-100
  - job_hash: string
  - resume_hash: string
  - created_at: datetime

## 1.3 Versioning Contract

### save_resume_version(payload)

- Input:
  - application_id: integer (nullable)
  - label: string
  - content: text
  - source_type: one of uploaded, optimized, manual_edit

### list_resume_versions(application_id)

- Output:
  - array of versions sorted newest first

### diff_resume_versions(version_a_id, version_b_id)

- Output:
  - unified diff text and line-level sections for UI rendering

## 1.4 Application Pack Contract

### generate_application_pack(payload)

- Input:
  - optimized_resume_text: string
  - cover_letter_text: string
  - prep_notes_text: string
  - prefix: string
- Output:
  - zip_bytes: bytes
  - zip_name: string

---

## 2. SQLite Schema

## 2.1 applications

- id INTEGER PRIMARY KEY AUTOINCREMENT
- user_id TEXT NULL
- company TEXT NOT NULL
- role TEXT NOT NULL
- link TEXT NULL
- status TEXT NOT NULL DEFAULT 'Saved'
- date_applied TEXT NULL
- follow_up_date TEXT NULL
- notes TEXT NULL
- created_at TEXT NOT NULL
- updated_at TEXT NOT NULL

## 2.2 documents

- id INTEGER PRIMARY KEY AUTOINCREMENT
- user_id TEXT NULL
- application_id INTEGER NULL
- doc_type TEXT NOT NULL
- filename TEXT NOT NULL
- storage_path TEXT NULL
- created_at TEXT NOT NULL
- FOREIGN KEY(application_id) REFERENCES applications(id)

## 2.3 events

- id INTEGER PRIMARY KEY AUTOINCREMENT
- user_id TEXT NULL
- application_id INTEGER NOT NULL
- event_type TEXT NOT NULL
- event_date TEXT NOT NULL
- note TEXT NULL
- created_at TEXT NOT NULL
- FOREIGN KEY(application_id) REFERENCES applications(id)

## 2.4 score_history

- id INTEGER PRIMARY KEY AUTOINCREMENT
- user_id TEXT NULL
- application_id INTEGER NULL
- analysis_type TEXT NOT NULL
- overall_score INTEGER NOT NULL
- keywords_match INTEGER NOT NULL
- skills_alignment INTEGER NOT NULL
- formatting INTEGER NOT NULL
- experience_relevance INTEGER NOT NULL
- job_hash TEXT NOT NULL
- resume_hash TEXT NOT NULL
- created_at TEXT NOT NULL
- FOREIGN KEY(application_id) REFERENCES applications(id)

## 2.5 resume_versions

- id INTEGER PRIMARY KEY AUTOINCREMENT
- user_id TEXT NULL
- application_id INTEGER NULL
- label TEXT NOT NULL
- content TEXT NOT NULL
- source_type TEXT NOT NULL
- created_at TEXT NOT NULL
- FOREIGN KEY(application_id) REFERENCES applications(id)

---

## 3. Index Strategy

- idx_applications_status on applications(status)
- idx_applications_company_role on applications(company, role)
- idx_score_history_created_at on score_history(created_at)
- idx_score_history_job_resume on score_history(job_hash, resume_hash)
- idx_resume_versions_application_id on resume_versions(application_id)

---

## 4. Validation Rules

- status must be from approved enum.
- score fields must be integers 0-100.
- date fields stored as ISO date string.
- content fields cannot be empty where required.
