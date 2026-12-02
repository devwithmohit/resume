import sqlite3
import hashlib
from contextlib import closing
from datetime import datetime, timezone

DB_PATH = "resume_perfector.db"
STATUS_VALUES = ("Saved", "Applied", "Interview", "Offer", "Rejected")


def _utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=DB_PATH):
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
                user_id TEXT,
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
                user_id TEXT,
                application_id INTEGER,
                doc_type TEXT NOT NULL,
                filename TEXT NOT NULL,
                storage_path TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                application_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                event_date TEXT NOT NULL,
                note TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS score_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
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
                FOREIGN KEY(application_id) REFERENCES applications(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS resume_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                application_id INTEGER,
                label TEXT NOT NULL,
                content TEXT NOT NULL,
                source_type TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(application_id) REFERENCES applications(id)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_score_history_created_at ON score_history(created_at)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_resume_versions_application_id ON resume_versions(application_id)"
        )


def _hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_user(email, password, display_name=None, db_path=DB_PATH):
    with closing(_connect(db_path)) as conn, conn:
        cursor = conn.execute(
            """
            INSERT INTO users (email, password_hash, display_name, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                email.strip().lower(),
                _hash_password(password),
                (display_name or "").strip() or None,
                _utc_now_iso(),
            ),
        )
        return cursor.lastrowid


def verify_user(email, password, db_path=DB_PATH):
    with closing(_connect(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    if not row:
        return None
    if row["password_hash"] != _hash_password(password):
        return None
    return dict(row)


def get_user_by_id(user_id, db_path=DB_PATH):
    with closing(_connect(db_path)) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def create_application(
    company,
    role,
    link=None,
    status="Saved",
    date_applied=None,
    follow_up_date=None,
    notes=None,
    user_id=None,
    db_path=DB_PATH,
):
    if status not in STATUS_VALUES:
        raise ValueError("Invalid status value")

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
                user_id,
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


def list_applications(status=None, db_path=DB_PATH):
    query = "SELECT * FROM applications"
    params = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def list_applications_scoped(status=None, user_id=None, db_path=DB_PATH):
    clauses = []
    params = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if user_id:
        clauses.append("user_id = ?")
        params.append(str(user_id))

    query = "SELECT * FROM applications"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_application(application_id, user_id=None, db_path=DB_PATH):
    query = "SELECT * FROM applications WHERE id = ?"
    params = [application_id]
    if user_id:
        query += " AND user_id = ?"
        params.append(str(user_id))

    with closing(_connect(db_path)) as conn:
        row = conn.execute(query, params).fetchone()
    return dict(row) if row else None


def update_application_status(application_id, status, user_id=None, db_path=DB_PATH):
    if status not in STATUS_VALUES:
        raise ValueError("Invalid status value")

    query = """
            UPDATE applications
            SET status = ?, updated_at = ?
            WHERE id = ?
            """
    params = [status, _utc_now_iso(), application_id]
    if user_id:
        query = query.rstrip() + " AND user_id = ?"
        params.append(str(user_id))

    with closing(_connect(db_path)) as conn, conn:
        conn.execute(query, params)


def add_event(
    application_id, event_type, event_date, note=None, user_id=None, db_path=DB_PATH
):
    with closing(_connect(db_path)) as conn, conn:
        conn.execute(
            """
            INSERT INTO events (user_id, application_id, event_type, event_date, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, application_id, event_type, event_date, note, _utc_now_iso()),
        )


def list_events(application_id=None, db_path=DB_PATH):
    query = "SELECT * FROM events"
    params = []
    if application_id is not None:
        query += " WHERE application_id = ?"
        params.append(application_id)
    query += " ORDER BY event_date DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def list_events_scoped(application_id=None, user_id=None, db_path=DB_PATH):
    clauses = []
    params = []
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)
    if user_id:
        clauses.append("user_id = ?")
        params.append(str(user_id))

    query = "SELECT * FROM events"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY event_date DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def save_document_metadata(
    application_id,
    doc_type,
    filename,
    storage_path=None,
    user_id=None,
    db_path=DB_PATH,
):
    with closing(_connect(db_path)) as conn, conn:
        conn.execute(
            """
            INSERT INTO documents (user_id, application_id, doc_type, filename, storage_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, application_id, doc_type, filename, storage_path, _utc_now_iso()),
        )


def list_documents(application_id=None, db_path=DB_PATH):
    query = "SELECT * FROM documents"
    params = []
    if application_id is not None:
        query += " WHERE application_id = ?"
        params.append(application_id)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def list_documents_scoped(application_id=None, user_id=None, db_path=DB_PATH):
    clauses = []
    params = []
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)
    if user_id:
        clauses.append("user_id = ?")
        params.append(str(user_id))

    query = "SELECT * FROM documents"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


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
    db_path=DB_PATH,
):
    with closing(_connect(db_path)) as conn, conn:
        conn.execute(
            """
            INSERT INTO score_history (
                user_id, application_id, analysis_type, overall_score,
                keywords_match, skills_alignment, formatting, experience_relevance,
                job_hash, resume_hash, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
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


def list_score_history(application_id=None, db_path=DB_PATH):
    query = "SELECT * FROM score_history"
    params = []
    if application_id is not None:
        query += " WHERE application_id = ?"
        params.append(application_id)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def list_score_history_scoped(application_id=None, user_id=None, db_path=DB_PATH):
    clauses = []
    params = []
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)
    if user_id:
        clauses.append("user_id = ?")
        params.append(str(user_id))

    query = "SELECT * FROM score_history"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def save_resume_version(
    label,
    content,
    source_type,
    application_id=None,
    user_id=None,
    db_path=DB_PATH,
):
    with closing(_connect(db_path)) as conn, conn:
        conn.execute(
            """
            INSERT INTO resume_versions (user_id, application_id, label, content, source_type, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, application_id, label, content, source_type, _utc_now_iso()),
        )


def list_resume_versions(application_id=None, db_path=DB_PATH):
    query = "SELECT * FROM resume_versions"
    params = []
    if application_id is not None:
        query += " WHERE application_id = ?"
        params.append(application_id)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def list_resume_versions_scoped(application_id=None, user_id=None, db_path=DB_PATH):
    clauses = []
    params = []
    if application_id is not None:
        clauses.append("application_id = ?")
        params.append(application_id)
    if user_id:
        clauses.append("user_id = ?")
        params.append(str(user_id))

    query = "SELECT * FROM resume_versions"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY created_at DESC"

    with closing(_connect(db_path)) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_resume_version(version_id, user_id=None, db_path=DB_PATH):
    query = "SELECT * FROM resume_versions WHERE id = ?"
    params = [version_id]
    if user_id:
        query += " AND user_id = ?"
        params.append(str(user_id))

    with closing(_connect(db_path)) as conn:
        row = conn.execute(query, params).fetchone()
    return dict(row) if row else None
