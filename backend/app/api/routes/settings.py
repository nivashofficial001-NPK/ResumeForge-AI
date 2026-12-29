"""Local settings, Gemini API key storage (masked on read), data export, and deletion endpoints."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.db.models import Job, Resume
from app.schemas.ai import SettingsOut, SettingsUpdate
from app.schemas.common import MessageResponse
from app.schemas.resume import ResumeOut
from app.services.ai_service import mask_api_key, validate_gemini_model
from app.services.resume_service import (
    clear_all_user_data,
    get_setting_value,
    list_resumes,
    set_setting_value,
)

router = APIRouter(prefix="/settings", tags=["Settings"])


def _build_settings_response(db: Session) -> SettingsOut:
    settings = get_settings()
    db_path_str = settings.sqlite_db_path
    db_exists = False
    db_size = 0
    if db_path_str and db_path_str != ":memory:":
        p = Path(db_path_str)
        if p.exists():
            db_exists = True
            db_size = p.stat().st_size

    total_resumes = db.scalar(select(func.count(Resume.id))) or 0
    total_jobs = db.scalar(select(func.count(Job.id))) or 0

    stored_key = get_setting_value(db, "gemini_api_key", "") or settings.gemini_api_key
    model = get_setting_value(db, "gemini_model", settings.gemini_model)

    return SettingsOut(
        gemini_model=model,
        gemini_api_key_configured=bool(stored_key.strip()),
        gemini_api_key_masked=mask_api_key(stored_key),
        gemini_timeout_seconds=settings.gemini_timeout_seconds,
        app_name=settings.app_name,
        app_version=settings.app_version,
        database_exists=db_exists,
        database_size_bytes=db_size,
        total_resumes=total_resumes,
        total_jobs=total_jobs,
        privacy_note=(
            "All resumes, job descriptions, uploaded templates, and settings are stored strictly "
            "in a local SQLite database on your machine. Your Gemini API key is never returned in "
            "plain text or logged. Content is sent to Google Gemini only when you click an AI action."
        ),
    )


@router.get("", response_model=SettingsOut)
def get_app_settings(db: Session = Depends(get_db)) -> SettingsOut:
    return _build_settings_response(db)


@router.put("", response_model=SettingsOut)
def update_app_settings(payload: SettingsUpdate, db: Session = Depends(get_db)) -> SettingsOut:
    try:
        clean_model = validate_gemini_model(payload.gemini_model)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    set_setting_value(db, "gemini_model", clean_model)

    if payload.clear_api_key:
        set_setting_value(db, "gemini_api_key", "")
    elif payload.gemini_api_key is not None and payload.gemini_api_key.strip():
        set_setting_value(db, "gemini_api_key", payload.gemini_api_key.strip())

    return _build_settings_response(db)


@router.get("/export", response_model=list[ResumeOut])
def export_all_resumes_json(db: Session = Depends(get_db)) -> list[ResumeOut]:
    resumes = list_resumes(db)
    return [ResumeOut.model_validate(r) for r in resumes]


@router.delete("/data", response_model=MessageResponse)
def delete_all_data(db: Session = Depends(get_db)) -> MessageResponse:
    clear_all_user_data(db)
    return MessageResponse(message="All local resumes, saved jobs, and activity logs have been deleted.")
