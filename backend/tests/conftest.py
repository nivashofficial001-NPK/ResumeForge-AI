"""Shared pytest fixtures using an isolated temporary SQLite database."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.config import get_settings
from app.db.database import Base
from app.main import app


@pytest.fixture(autouse=True)
def _isolate_gemini_env(monkeypatch):
    """Ensure automated tests never accidentally read a live key from .env."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def test_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _enable_fks(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(test_session):
    def override_get_db():
        try:
            yield test_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_resume_payload() -> dict:
    return {
        "title": "Backend Python Developer Resume",
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma@example.com",
        "phone": "+91 98765 43210",
        "location": "Bengaluru, India",
        "linkedin": "https://linkedin.com/in/aaravsharma",
        "github": "https://github.com/aaravsharma",
        "summary": (
            "Software engineer focused on Python backend services, REST APIs, and relational "
            "databases with a strong interest in maintainable local-first tools."
        ),
        "template": "modern",
        "education": [
            {
                "institution": "National Institute of Technology",
                "degree": "Bachelor of Technology",
                "field": "Computer Science",
                "start_date": "2019",
                "end_date": "2023",
                "description": "Coursework in Data Structures, DBMS, and Operating Systems.",
            }
        ],
        "experience": [
            {
                "company": "Acme Cloud Systems",
                "role": "Backend Software Engineer",
                "start_date": "Jul 2023",
                "end_date": "Present",
                "description": (
                    "- Built REST API endpoints with FastAPI and SQLAlchemy.\n"
                    "- Wrote automated pytest suites for CRUD and validation logic.\n"
                    "- Helped deploy containerized services using Docker."
                ),
            }
        ],
        "skills": [
            {"skill_name": "Python", "category": "Languages"},
            {"skill_name": "SQL", "category": "Languages"},
            {"skill_name": "FastAPI", "category": "Backend"},
            {"skill_name": "SQLAlchemy", "category": "Backend"},
            {"skill_name": "PostgreSQL", "category": "Databases"},
            {"skill_name": "Docker", "category": "DevOps"},
            {"skill_name": "pytest", "category": "Testing"},
        ],
        "projects": [
            {
                "project_name": "ResumeForge AI",
                "description": "- Created a local-first resume builder with PDF export and ATS checks.",
                "technologies": "Python, FastAPI, React, SQLite, ReportLab",
                "project_url": "https://github.com/aaravsharma/resumeforge",
            }
        ],
        "certifications": [
            {
                "name": "AWS Cloud Practitioner",
                "issuer": "Amazon Web Services",
                "issue_date": "2024",
                "credential_url": "https://aws.amazon.com/certification",
            }
        ],
        "languages": [
            {"language_name": "English", "proficiency": "Fluent"},
            {"language_name": "Hindi", "proficiency": "Native"},
        ],
    }
