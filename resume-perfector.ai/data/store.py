import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = str(_REPO_ROOT / "resume_perfector.db")
DB_PATH = os.getenv("DB_PATH") or DEFAULT_DB_PATH
STATUS_VALUES = ("Saved", "Applied", "Interview", "Offer", "Rejected")
PBKDF2_ALGORITHM = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 260_000


def _utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def _resolve_db_path(db_path=None):
    if db_path is not None:
        return str(db_path)
    return os.getenv("DB_PATH") or DB_PATH


def _require_user_id(user_id):
    if user_id is None or not str(user_id).strip():
        raise ValueError("user_id is required for scoped database operations.")
    return str(user_id).strip()


def _connect(db_path=None):
    resolved = _resolve_db_path(db_path)
    if resolved != ":memory:":
        Path(resolved).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(resolved)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _ensure_column(conn, table_name, column_name, column_def):
    existing = {
        row["name"]
        for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in existing:
        conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")


def init_db(db_path=None):
    with closing(_connect(db_path)) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                link TEXT,
                status TEXT NOT NULL DEFAULT 'Saved',
                date_applied TEXT,
                follow_up_date TEXT,
                notes TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                application_id INTEGER,
                doc_type TEXT NOT NULL,
                filename TEXT NOT NULL,
                storage_path TEXT,
                content_bytes BLOB,
                mime_type TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                application_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                event_date TEXT NOT NULL,
                note TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS score_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                application_id INTEGER,
                analysis_type TEXT NOT NULL,
                overall_score INTEGER NOT NULL,
                keywords_match INTEGER NOT NULL,
                skills_alignment INTEGER NOT NULL,
                formatting INTEGER NOT NULL,
                experience_relevance INTEGER NOT NULL,
                job_hash TEXT NOT NULL,
                resume_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resume_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                application_id INTEGER,
                label TEXT NOT NULL,
                content TEXT NOT NULL,
                source_type TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
            )
            """
        )

        # Lightweight migrations for existing local SQLite databases
        for table in (
            "applications",
            "documents",
            "events",
            "score_history",
            "resume_versions",
        ):
            _ensure_column(conn, table, "user_id", "TEXT")
        _ensure_column(conn, "documents", "content_bytes", "BLOB")
        _ensure_column(conn, "documents", "mime_type", "TEXT")

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_applications_user_id ON applications(user_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_documents_user_id ON documents(user_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_events_user_id ON events(user_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_score_history_created_at ON score_history(created_at)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_score_history_user_id ON score_history(user_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_resume_versions_application_id ON resume_versions(application_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_resume_versions_user_id ON resume_versions(user_id)"
        )


def _hash_password(password, salt=None, iterations=PBKDF2_ITERATIONS):
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")
    salt_hex = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_hex.encode("utf-8"),
        iterations,
    ).hex()
    return f"{PBKDF2_ALGORITHM}${iterations}${salt_hex}${digest}"


def _verify_password(password, stored_hash):
    if not password or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4:
        return False
    algorithm, iter_str, salt_hex, expected_digest = parts
    if algorithm != PBKDF2_ALGORITHM:
        return False
    try:
        iterations = int(iter_str)
    except ValueError:
        return False
    computed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_hex.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(computed, expected_digest)


def _sanitize_user(row):
    if not row:
        return None
    return {
        "id": row["id"],
        "email": row["email"],
        "display_name": row["display_name"],
        "created_at": row["created_at"],
    }


def create_user(email, password, display_name=None, db_path=None):
    cleaned_email = (email or "").strip().lower()
    if not cleaned_email or "@" not in cleaned_email or "." not in cleaned_email.split("@")[-1]:
        raise ValueError("A valid email address is required.")
    if not isinstance(password, str) or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if display_name is not None and not display_name.strip():
        raise ValueError("Display name cannot be empty.")

    cleaned_name = (display_name or "").strip() or cleaned_email.split("@")[0]

    with closing(_connect(db_path)) as conn, conn:
        cursor = conn.execute(
            """
            INSERT INTO users (email, password_hash, display_name, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                cleaned_email,
                _hash_password(password),
                cleaned_name,
                _utc_now_iso(),
            ),
        )
        return cursor.lastrowid


def verify_user(email, password, db_path=None):
    cleaned_email = (email or "").strip().lower()
    if not cleaned_email or not password:
        return None
    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (cleaned_email,),
        ).fetchone()
    if not row:
        return None
    if not _verify_password(password, row["password_hash"]):
        return None
    return _sanitize_user(row)


def get_user_by_id(user_id, db_path=None):
    with closing(_connect(db_path)) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _sanitize_user(row)


def _verify_application_ownership(conn, application_id, uid):
    if application_id is None:
        return None
    row = conn.execute(
        "SELECT id FROM applications WHERE id = ? AND user_id = ?",
        (application_id, uid),
    ).fetchone()
    if row is None:
        raise ValueError("Referenced application does not exist or belongs to another user.")
    return row["id"]


def create_application(
    company,
    role,
    link=None,
    status="Saved",
    date_applied=None,
    follow_up_date=None,
    notes=None,
    user_id=None,
    db_path=None,
):
    uid = _require_user_id(user_id)
    if status not in STATUS_VALUES:
        raise ValueError("Invalid status value")
    if not (company or "").strip() or not (role or "").strip():
        raise ValueError("Company and role are required.")

    now = _utc_now_iso()
    with closing(_connect(db_path)) as conn, conn:
        cursor = conn.execute(
            """
            INSERT INTO applications (
                user_id, company, role, link, status,
                date_applied, follow_up_date, notes,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                company.strip(),
                role.strip(),
                (link or "").strip() or None,
                status,
                date_applied,
                follow_up_date,
                (notes or "").strip() or None,
                now,
                now,
            ),
        )
        return cursor.lastrowid


def list_applications_scoped(status=None, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    clauses = ["user_id = ?"]
    params = [uid]
    if status:
        clauses.append("status = ?")
        params.append(status)

    query = "SELECT * FROM applications WHERE " + " AND ".join(clauses) + " ORDER BY created_at DESC"
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_application(application_id, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM applications WHERE id = ? AND user_id = ?",
            (application_id, uid),
        ).fetchone()
    return dict(row) if row else None


def update_application(
    application_id,
    user_id=None,
    company=None,
    role=None,
    link=None,
    status=None,
    date_applied=None,
    follow_up_date=None,
    notes=None,
    db_path=None,
):
    uid = _require_user_id(user_id)
    existing = get_application(application_id, user_id=uid, db_path=db_path)
    if existing is None:
        return False

    new_company = (company if company is not None else existing["company"]).strip()
    new_role = (role if role is not None else existing["role"]).strip()
    if not new_company or not new_role:
        raise ValueError("Company and role are required.")

    new_status = status if status is not None else existing["status"]
    if new_status not in STATUS_VALUES:
        raise ValueError("Invalid status value")

    new_link = (link if link is not None else (existing.get("link") or "")).strip() or None
    new_notes = (notes if notes is not None else (existing.get("notes") or "")).strip() or None

    with closing(_connect(db_path)) as conn, conn:
        cursor = conn.execute(
            """
            UPDATE applications
            SET company = ?, role = ?, link = ?, status = ?,
                date_applied = ?, follow_up_date = ?, notes = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                new_company,
                new_role,
                new_link,
                new_status,
                date_applied,
                follow_up_date,
                new_notes,
                _utc_now_iso(),
                application_id,
                uid,
            ),
        )
        return cursor.rowcount > 0


def update_application_status(application_id, status, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    if status not in STATUS_VALUES:
        raise ValueError("Invalid status value")

    with closing(_connect(db_path)) as conn, conn:
        cursor = conn.execute(
            """
            UPDATE applications
            SET status = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (status, _utc_now_iso(), application_id, uid),
        )
        return cursor.rowcount > 0


def delete_application(application_id, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn, conn:
        app_row = conn.execute(
            "SELECT id FROM applications WHERE id = ? AND user_id = ?",
            (application_id, uid),
        ).fetchone()
        if app_row is None:
            return False

        conn.execute(
            "DELETE FROM events WHERE application_id = ? AND user_id = ?",
            (application_id, uid),
        )
        conn.execute(
            "DELETE FROM documents WHERE application_id = ? AND user_id = ?",
            (application_id, uid),
        )
        conn.execute(
            "DELETE FROM resume_versions WHERE application_id = ? AND user_id = ?",
            (application_id, uid),
        )
        conn.execute(
            "DELETE FROM score_history WHERE application_id = ? AND user_id = ?",
            (application_id, uid),
        )
        cursor = conn.execute(
            "DELETE FROM applications WHERE id = ? AND user_id = ?",
            (application_id, uid),
        )
        return cursor.rowcount > 0


def add_event(
    application_id, event_type, event_date, note=None, user_id=None, db_path=None
):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn, conn:
        _verify_application_ownership(conn, application_id, uid)
        cursor = conn.execute(
            """
            INSERT INTO events (user_id, application_id, event_type, event_date, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (uid, application_id, event_type, event_date, note, _utc_now_iso()),
        )
        return cursor.lastrowid


def list_events_scoped(application_id=None, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    clauses = ["user_id = ?"]
    params = [uid]
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)

    query = "SELECT * FROM events WHERE " + " AND ".join(clauses) + " ORDER BY event_date DESC"
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def save_document_metadata(
    application_id,
    doc_type,
    filename,
    storage_path=None,
    user_id=None,
    content_bytes=None,
    mime_type=None,
    db_path=None,
):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn, conn:
        if application_id is not None:
            _verify_application_ownership(conn, application_id, uid)
        cursor = conn.execute(
            """
            INSERT INTO documents (
                user_id, application_id, doc_type, filename,
                storage_path, content_bytes, mime_type, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                application_id,
                doc_type,
                filename,
                storage_path,
                sqlite3.Binary(content_bytes) if content_bytes is not None else None,
                mime_type,
                _utc_now_iso(),
            ),
        )
        return cursor.lastrowid


def list_documents_scoped(application_id=None, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    clauses = ["user_id = ?"]
    params = [uid]
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)

    query = (
        "SELECT id, user_id, application_id, doc_type, filename, storage_path, mime_type, "
        "(content_bytes IS NOT NULL) AS has_content, created_at "
        "FROM documents WHERE " + " AND ".join(clauses) + " ORDER BY created_at DESC"
    )
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_document(document_id, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND user_id = ?",
            (document_id, uid),
        ).fetchone()
    if not row:
        return None
    result = dict(row)
    if result.get("content_bytes") is not None:
        result["content_bytes"] = bytes(result["content_bytes"])
    return result


def save_score_run(
    analysis_type,
    overall_score,
    keywords_match,
    skills_alignment,
    formatting,
    experience_relevance,
    job_hash,
    resume_hash,
    application_id=None,
    user_id=None,
    db_path=None,
):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn, conn:
        if application_id is not None:
            _verify_application_ownership(conn, application_id, uid)
        cursor = conn.execute(
            """
            INSERT INTO score_history (
                user_id, application_id, analysis_type, overall_score,
                keywords_match, skills_alignment, formatting, experience_relevance,
                job_hash, resume_hash, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                application_id,
                analysis_type,
                int(overall_score),
                int(keywords_match),
                int(skills_alignment),
                int(formatting),
                int(experience_relevance),
                job_hash,
                resume_hash,
                _utc_now_iso(),
            ),
        )
        return cursor.lastrowid


def list_score_history_scoped(application_id=None, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    clauses = ["user_id = ?"]
    params = [uid]
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)

    query = "SELECT * FROM score_history WHERE " + " AND ".join(clauses) + " ORDER BY created_at DESC"
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def save_resume_version(
    label,
    content,
    source_type,
    application_id=None,
    user_id=None,
    db_path=None,
):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn, conn:
        if application_id is not None:
            _verify_application_ownership(conn, application_id, uid)
        cursor = conn.execute(
            """
            INSERT INTO resume_versions (user_id, application_id, label, content, source_type, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (uid, application_id, label, content, source_type, _utc_now_iso()),
        )
        return cursor.lastrowid


def list_resume_versions_scoped(application_id=None, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    clauses = ["user_id = ?"]
    params = [uid]
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)

    query = "SELECT * FROM resume_versions WHERE " + " AND ".join(clauses) + " ORDER BY created_at DESC"
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_resume_version(version_id, user_id=None, db_path=None):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM resume_versions WHERE id = ? AND user_id = ?",
            (version_id, uid),
        ).fetchone()
    return dict(row) if row else None


def export_user_data(user_id, db_path=None):
    uid = _require_user_id(user_id)
    return {
        "user_id": uid,
        "exported_at": _utc_now_iso(),
        "applications": list_applications_scoped(user_id=uid, db_path=db_path),
        "events": list_events_scoped(user_id=uid, db_path=db_path),
        "documents": list_documents_scoped(user_id=uid, db_path=db_path),
        "score_history": list_score_history_scoped(user_id=uid, db_path=db_path),
        "resume_versions": list_resume_versions_scoped(user_id=uid, db_path=db_path),
    }


def delete_user_data(user_id, delete_account=False, db_path=None):
    uid = _require_user_id(user_id)
    with closing(_connect(db_path)) as conn, conn:
        conn.execute("DELETE FROM events WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM documents WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM resume_versions WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM score_history WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM applications WHERE user_id = ?", (uid,))
        if delete_account and uid.isdigit():
            conn.execute("DELETE FROM users WHERE id = ?", (int(uid),))
    return True
