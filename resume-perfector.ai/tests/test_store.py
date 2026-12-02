import sqlite3

import pytest
from data import store


def test_user_creation_and_pbkdf2_hashing(temp_db):
    user_id = store.create_user(
        "  Alice@Example.COM ",
        "StrongPass123",
        display_name=" Alice ",
        db_path=temp_db,
    )
    assert isinstance(user_id, int)

    verified = store.verify_user("alice@example.com", "StrongPass123", db_path=temp_db)
    assert verified is not None
    assert verified["email"] == "alice@example.com"
    assert verified["display_name"] == "Alice"
    assert "password_hash" not in verified

    fetched = store.get_user_by_id(user_id, db_path=temp_db)
    assert fetched is not None
    assert "password_hash" not in fetched

    assert store.verify_user("alice@example.com", "WrongPass123", db_path=temp_db) is None

    # Verify salted PBKDF2 format in raw DB
    with sqlite3.connect(temp_db) as conn:
        raw_hash = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user_id,)
        ).fetchone()[0]
    assert raw_hash.startswith("pbkdf2_sha256$260000$")
    assert len(raw_hash.split("$")) == 4


def test_user_validation_rejects_weak_inputs(temp_db):
    with pytest.raises(ValueError):
        store.create_user("invalid-email", "StrongPass123", db_path=temp_db)
    with pytest.raises(ValueError):
        store.create_user("bob@example.com", "short", db_path=temp_db)
    with pytest.raises(ValueError):
        store.create_user("bob@example.com", "StrongPass123", display_name="   ", db_path=temp_db)


def test_strict_tenant_isolation_and_missing_user_id(temp_db):
    with pytest.raises(ValueError):
        store.list_applications_scoped(user_id=None, db_path=temp_db)
    with pytest.raises(ValueError):
        store.list_applications_scoped(user_id="", db_path=temp_db)

    app_a = store.create_application(
        company="Acme", role="ML Engineer", user_id="user_a", db_path=temp_db
    )
    app_b = store.create_application(
        company="Beta", role="Data Scientist", user_id="guest_123", db_path=temp_db
    )

    assert len(store.list_applications_scoped(user_id="user_a", db_path=temp_db)) == 1
    assert len(store.list_applications_scoped(user_id="guest_123", db_path=temp_db)) == 1
    assert store.get_application(app_a, user_id="guest_123", db_path=temp_db) is None
    assert store.get_application(app_b, user_id="user_a", db_path=temp_db) is None

    # Cross-tenant update/delete must fail
    assert not store.update_application_status(app_a, "Applied", user_id="guest_123", db_path=temp_db)
    assert not store.delete_application(app_a, user_id="guest_123", db_path=temp_db)
    assert store.get_application(app_a, user_id="user_a", db_path=temp_db)["status"] == "Saved"


def test_foreign_key_and_cross_tenant_linking_blocked(temp_db):
    with store._connect(temp_db) as conn:
        fk_on = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    assert fk_on == 1

    app_a = store.create_application(
        company="Acme", role="AI Eng", user_id="user_a", db_path=temp_db
    )
    with pytest.raises(ValueError):
        store.add_event(
            application_id=app_a,
            event_type="note",
            event_date="2026-12-01",
            user_id="user_b",
            db_path=temp_db,
        )


def test_application_crud_cascade_and_artifacts(temp_db):
    app_id = store.create_application(
        company="OpenCorp",
        role="GenAI Engineer",
        status="Saved",
        user_id="user_1",
        db_path=temp_db,
    )
    updated = store.update_application(
        app_id,
        user_id="user_1",
        company="OpenCorp AI",
        role="Senior GenAI Engineer",
        status="Applied",
        follow_up_date="2026-12-10",
        notes="Applied via referral",
        db_path=temp_db,
    )
    assert updated is True
    row = store.get_application(app_id, user_id="user_1", db_path=temp_db)
    assert row["company"] == "OpenCorp AI"
    assert row["status"] == "Applied"

    store.add_event(app_id, "applied", "2026-12-01", user_id="user_1", db_path=temp_db)
    doc_id = store.save_document_metadata(
        application_id=app_id,
        doc_type="optimized_resume",
        filename="resume.pdf",
        content_bytes=b"%PDF-1.4 test",
        mime_type="application/pdf",
        user_id="user_1",
        db_path=temp_db,
    )
    store.save_score_run(
        analysis_type="Resume Percentage Match",
        overall_score=84,
        keywords_match=80,
        skills_alignment=85,
        formatting=90,
        experience_relevance=82,
        job_hash="jh",
        resume_hash="rh",
        application_id=app_id,
        user_id="user_1",
        db_path=temp_db,
    )
    store.save_resume_version(
        label="v1",
        content="Resume text",
        source_type="optimized",
        application_id=app_id,
        user_id="user_1",
        db_path=temp_db,
    )

    doc = store.get_document(doc_id, user_id="user_1", db_path=temp_db)
    assert doc is not None
    assert doc["content_bytes"] == b"%PDF-1.4 test"
    assert store.get_document(doc_id, user_id="user_2", db_path=temp_db) is None

    exported = store.export_user_data("user_1", db_path=temp_db)
    assert len(exported["applications"]) == 1
    assert len(exported["score_history"]) == 1

    assert store.delete_application(app_id, user_id="user_1", db_path=temp_db) is True
    assert store.list_events_scoped(user_id="user_1", db_path=temp_db) == []
    assert store.list_documents_scoped(user_id="user_1", db_path=temp_db) == []
    assert store.list_resume_versions_scoped(user_id="user_1", db_path=temp_db) == []
