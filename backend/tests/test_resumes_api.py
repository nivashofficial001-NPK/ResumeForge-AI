"""Integration tests for Resume CRUD, validation, duplicate, settings, and error handling."""


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_resume_crud_lifecycle(client, sample_resume_payload):
    # Create
    create_resp = client.post("/api/resumes", json=sample_resume_payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    resume_id = created["id"]
    assert created["title"] == sample_resume_payload["title"]
    assert len(created["experience"]) == 1
    assert len(created["skills"]) == 7
    assert len(created["languages"]) == 2

    # List
    list_resp = client.get("/api/resumes")
    assert list_resp.status_code == 200
    assert any(r["id"] == resume_id for r in list_resp.json())

    # Get
    get_resp = client.get(f"/api/resumes/{resume_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["full_name"] == "Aarav Sharma"

    # Update
    update_resp = client.put(
        f"/api/resumes/{resume_id}",
        json={"title": "Updated Python Resume", "template": "classic"},
    )
    assert update_resp.status_code == 200
    updated = update_resp.json()
    assert updated["title"] == "Updated Python Resume"
    assert updated["template"] == "classic"
    # Unchanged child sections stay intact
    assert len(updated["skills"]) == 7

    # Duplicate
    dup_resp = client.post(f"/api/resumes/{resume_id}/duplicate")
    assert dup_resp.status_code == 201
    dup = dup_resp.json()
    assert dup["id"] != resume_id
    assert "(Copy)" in dup["title"]

    # Delete original
    del_resp = client.delete(f"/api/resumes/{resume_id}")
    assert del_resp.status_code == 200

    # Confirm 404 after delete
    missing_resp = client.get(f"/api/resumes/{resume_id}")
    assert missing_resp.status_code == 404


def test_resume_invalid_inputs(client):
    # Blank title
    resp = client.post("/api/resumes", json={"title": "   "})
    assert resp.status_code == 422

    # Invalid email
    resp = client.post("/api/resumes", json={"title": "Bad Email", "email": "not-an-email"})
    assert resp.status_code == 422

    # Invalid template
    resp = client.post("/api/resumes", json={"title": "Bad Template", "template": "neon"})
    assert resp.status_code == 422

    # Missing resume update/delete
    assert client.put("/api/resumes/nonexistent-id", json={"title": "X"}).status_code == 404
    assert client.delete("/api/resumes/nonexistent-id").status_code == 404


def test_settings_and_data_clear(client, sample_resume_payload):
    client.post("/api/resumes", json=sample_resume_payload)

    settings_resp = client.get("/api/settings")
    assert settings_resp.status_code == 200
    assert settings_resp.json()["total_resumes"] == 1

    bad_model = client.put(
        "/api/settings", json={"gemini_model": "bad model/name!"}
    )
    assert bad_model.status_code == 400

    good_update = client.put(
        "/api/settings",
        json={"gemini_model": "gemini-2.5-pro", "gemini_api_key": "AIzaSyTestSecretKey9876"},
    )
    assert good_update.status_code == 200
    data = good_update.json()
    assert data["gemini_model"] == "gemini-2.5-pro"
    assert data["gemini_api_key_configured"] is True
    assert data["gemini_api_key_masked"] == "AIza••••9876"
    # Raw key must never be returned in API response
    assert "AIzaSyTestSecretKey9876" not in str(data)

    cleared = client.put(
        "/api/settings",
        json={"gemini_model": "gemini-2.5-flash", "clear_api_key": True},
    )
    assert cleared.status_code == 200
    assert cleared.json()["gemini_api_key_configured"] is False

    export_resp = client.get("/api/settings/export")
    assert export_resp.status_code == 200
    assert len(export_resp.json()) == 1

    clear_resp = client.delete("/api/settings/data")
    assert clear_resp.status_code == 200
    assert client.get("/api/resumes").json() == []
