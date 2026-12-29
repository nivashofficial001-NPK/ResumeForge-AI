"""Tests for Google Gemini API integration, key masking, and graceful fallback."""

import pytest

from app.services.ai_service import check_gemini_status, mask_api_key, run_ai_improvement


def test_mask_api_key():
    assert mask_api_key("") == ""
    assert mask_api_key("short") == "••••"
    assert mask_api_key("AIzaSyDummyKeyValue1234") == "AIza••••1234"


@pytest.mark.asyncio
async def test_ai_status_when_api_key_missing():
    status = await check_gemini_status("", "gemini-2.5-flash")
    assert status.available is False
    assert status.provider == "gemini"
    assert status.api_key_configured is False
    assert "api key" in status.message.lower()


@pytest.mark.asyncio
async def test_ai_improve_graceful_fallback_without_key():
    res = await run_ai_improvement(
        task="rewrite_bullets",
        text="helped build REST APIs using FastAPI\nworked on unit tests",
        target_role="Backend Engineer",
        api_key="",
        model="gemini-2.5-flash",
    )
    assert res.used_fallback is True
    assert "REST APIs" in res.output
    assert "gemini" in res.notice.lower()


def test_ai_action_verbs_endpoint(client):
    resp = client.post(
        "/api/ai/action-verbs",
        json={"text": "I helped the team and worked on backend scripts."},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "helped" in data["weak_verbs_found"]
    assert "worked on" in data["weak_verbs_found"]
    assert "Engineering" in data["suggested_verbs"]
