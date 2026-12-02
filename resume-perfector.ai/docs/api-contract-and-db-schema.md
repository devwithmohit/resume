# API Contract and DB Schema

## Purpose

This document defines the internal service-layer contracts and SQLite schema implemented in `data/store.py` and `services/`.

## 1. Internal Service Contracts

### 1.1 Auth & Tenant Scoping (`data/store.py`)

- `create_user(email, password, display_name=None)`: Validates email, non-empty display name (when provided), and password length (>= 8); stores salted `pbkdf2_sha256` hash (260,000 iterations).
- `verify_user(email, password)`: Verifies PBKDF2 hash with `hmac.compare_digest`; returns sanitized user dict without `password_hash`.
- `get_user_by_id(user_id)`: Returns sanitized user dict without `password_hash`.
- **Mandatory `user_id`**: Every read, write, update, and delete operation requires a non-empty `user_id` (authenticated user ID or isolated `guest_<uuid>` session namespace).

### 1.2 Application Tracker CRUD (`data/store.py`)

- `create_application(company, role, ..., user_id)`: Validates status (`Saved`, `Applied`, `Interview`, `Offer`, `Rejected`) and returns `application_id`.
- `list_applications_scoped(status=None, user_id)`: Lists applications belonging to `user_id`.
- `get_application(application_id, user_id)`: Ownership-checked fetch.
- `update_application(application_id, user_id, ...)`: Ownership-checked full edit.
- `update_application_status(application_id, status, user_id)`: Ownership-checked status move.
- `delete_application(application_id, user_id)`: Ownership-checked delete cascading to linked `events`, `documents`, `resume_versions`, and `score_history`.

### 1.3 Documents, Scores & Versions (`data/store.py`)

- `save_document_metadata(..., content_bytes=None, mime_type=None, user_id=...)` & `get_document(document_id, user_id)`: Persists and retrieves PDF/ZIP artifacts directly in SQLite (`documents.content_bytes`).
- `save_score_run(..., user_id)` & `list_score_history_scoped(application_id=None, user_id)`: Persists validated `[0, 100]` scores.
- `save_resume_version(..., user_id)`, `list_resume_versions_scoped(...)`, `get_resume_version(...)`: Manages resume snapshots.
- `export_user_data(user_id)` & `delete_user_data(user_id, delete_account=False)`: Full user data portability and deletion.

### 1.4 AI Validation & Baseline (`services/schemas.py`, `services/baseline_scorer.py`)

- `validate_score_payload(raw)`, `validate_comparison_payload(raw)`, `validate_autofixer_payload(raw)`: Extracts JSON and clamps numeric scores to `[0, 100]`.
- `compute_deterministic_match(jd_text, resume_text)`: Deterministic lexical keyword coverage & TF-cosine baseline.

---

## 2. SQLite Schema (`PRAGMA foreign_keys = ON`)

### 2.1 `users`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `email` TEXT UNIQUE NOT NULL
- `password_hash` TEXT NOT NULL (`pbkdf2_sha256$iterations$salt$digest`)
- `display_name` TEXT
- `created_at` TEXT NOT NULL

### 2.2 `applications`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` TEXT NOT NULL
- `company` TEXT NOT NULL
- `role` TEXT NOT NULL
- `link` TEXT NULL
- `status` TEXT NOT NULL DEFAULT `'Saved'`
- `date_applied` TEXT NULL
- `follow_up_date` TEXT NULL
- `notes` TEXT NULL
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL

### 2.3 `documents`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` TEXT NOT NULL
- `application_id` INTEGER NULL (`FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE`)
- `doc_type` TEXT NOT NULL
- `filename` TEXT NOT NULL
- `storage_path` TEXT NULL
- `content_bytes` BLOB NULL
- `mime_type` TEXT NULL
- `created_at` TEXT NOT NULL

### 2.4 `events`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` TEXT NOT NULL
- `application_id` INTEGER NOT NULL (`FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE`)
- `event_type` TEXT NOT NULL
- `event_date` TEXT NOT NULL
- `note` TEXT NULL
- `created_at` TEXT NOT NULL

### 2.5 `score_history`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` TEXT NOT NULL
- `application_id` INTEGER NULL (`FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE`)
- `analysis_type` TEXT NOT NULL
- `overall_score`, `keywords_match`, `skills_alignment`, `formatting`, `experience_relevance` INTEGER NOT NULL (0-100)
- `job_hash` TEXT NOT NULL
- `resume_hash` TEXT NOT NULL
- `created_at` TEXT NOT NULL

### 2.6 `resume_versions`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` TEXT NOT NULL
- `application_id` INTEGER NULL (`FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE`)
- `label` TEXT NOT NULL
- `content` TEXT NOT NULL
- `source_type` TEXT NOT NULL
- `created_at` TEXT NOT NULL

## 3. Indexes

- `idx_applications_status` on `applications(status)`
- `idx_applications_user_id` on `applications(user_id)`
- `idx_documents_user_id` on `documents(user_id)`
- `idx_events_user_id` on `events(user_id)`
- `idx_score_history_created_at` on `score_history(created_at)`
- `idx_score_history_user_id` on `score_history(user_id)`
- `idx_resume_versions_application_id` on `resume_versions(application_id)`
- `idx_resume_versions_user_id` on `resume_versions(user_id)`
