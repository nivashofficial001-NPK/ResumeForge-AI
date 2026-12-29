"""Tests for the uploaded resume ATS Score Checker endpoints."""


def test_upload_resume_ats_check_fallback(client):
    content = (
        "Priya Nair\n"
        "priya@example.com | +91 98765 43210\n"
        "Summary\nPython developer building REST APIs with FastAPI and SQL.\n"
        "Experience\n- Helped build API endpoints with FastAPI.\n"
        "Education\nB.Tech Computer Science\n"
        "Skills\nPython, FastAPI, SQL, Docker, Git\n"
        "Projects\n- Built ResumeForge AI\n"
    ).encode("utf-8")

    resp = client.post(
        "/api/ats-checker/upload",
        files={"file": ("priya_resume.txt", content, "text/plain")},
        data={"job_description": "Required: Python, FastAPI, PostgreSQL, Docker, Kubernetes."},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["filename"] == "priya_resume.txt"
    assert 0 <= data["overall_score"] <= 100
    assert data["grade"] in {"Excellent", "Strong", "Fair", "Needs Improvement"}
    assert "python" in data["matched_keywords"]
    assert "kubernetes" in data["missing_keywords"]
    assert len(data["section_feedback"]) >= 5
    assert len(data["action_plan"]) >= 3


def test_upload_resume_rejects_bad_extension(client):
    resp = client.post(
        "/api/ats-checker/upload",
        files={"file": ("virus.exe", b"binary", "application/octet-stream")},
    )
    assert resp.status_code == 400


def test_check_saved_resume_ats(client, sample_resume_payload):
    created = client.post("/api/resumes", json=sample_resume_payload).json()
    resp = client.post(
        "/api/ats-checker/saved",
        json={"resume_id": created["id"], "job_description": "Python FastAPI SQL"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert 0 <= data["overall_score"] <= 100
    assert data["used_fallback"] is True
    assert data["resume_text"]


def test_fix_resume_issues_endpoint_saves_fixed_resume(client):
    resp = client.post(
        "/api/ats-checker/fix-issues",
        json={
            "filename": "weak_resume.txt",
            "resume_text": (
                "Rohan Das\nrohan@example.com\n"
                "helped build python backend apis with fastapi and sql\n"
                "worked on unit tests using pytest"
            ),
            "issues": ["Missing Summary section", "Passive verbs detected"],
            "action_plan": ["Add clear section headings"],
            "template": "modern",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["resume"]["id"]
    assert data["resume"]["email"] == "rohan@example.com"
    assert len(data["changes_made"]) >= 1
    assert len(data["diffs"]) >= 1
    assert data["diffs"][0]["before"]
    assert data["diffs"][0]["after"]

    # Saved resume must be retrievable via GET /api/resumes/{id}
    fetched = client.get(f"/api/resumes/{data['resume']['id']}")
    assert fetched.status_code == 200
