"""Tests for Full AI Resume Generator endpoint."""


def test_generate_full_resume_fallback_and_persistence(client):
    resp = client.post(
        "/api/ai/generate-resume",
        json={
            "full_name": "Kiran Patel",
            "email": "kiran@example.com",
            "phone": "+91 99999 88888",
            "location": "Pune, India",
            "linkedin": "linkedin.com/in/kiranpatel",
            "github": "https://github.com/kiranpatel",
            "target_role": "Python Developer",
            "experience_level": "Fresher / Student",
            "skills_input": "Python, FastAPI, SQL, Docker",
            "education_notes": "B.Tech CS, Pune University, 2021-2025",
            "experience_notes": "Built REST APIs using FastAPI during internship",
            "projects_notes": "Task API: Built CRUD API with SQLite",
            "certifications_notes": "Python Basics Certificate",
            "languages_notes": "English, Hindi",
            "template": "modern",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    resume = data["resume"]
    assert resume["id"]
    assert resume["full_name"] == "Kiran Patel"
    assert resume["email"] == "kiran@example.com"
    assert resume["template"] == "modern"
    assert len(resume["skills"]) >= 3

    # Must persist in SQLite and be retrievable via GET /api/resumes/{id}
    get_resp = client.get(f"/api/resumes/{resume['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["full_name"] == "Kiran Patel"


def test_generate_full_resume_requires_name_and_role(client):
    resp = client.post("/api/ai/generate-resume", json={"full_name": "", "target_role": ""})
    assert resp.status_code == 422
