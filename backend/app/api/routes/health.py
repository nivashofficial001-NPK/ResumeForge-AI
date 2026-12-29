"""Health check and dashboard summary endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.db.models import ActivityLog, Job
from app.schemas.common import ActivityOut, DashboardResponse
from app.services.ai_service import check_gemini_status
from app.services.resume_service import get_setting_value, list_resumes, to_summary

router = APIRouter(tags=["Health & Dashboard"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
    }


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(db: Session = Depends(get_db)) -> DashboardResponse:
    settings = get_settings()
    resumes = list_resumes(db)
    total_jobs = db.scalar(select(func.count(Job.id))) or 0
    activities = list(
        db.scalars(select(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(10)).all()
    )

    api_key = get_setting_value(db, "gemini_api_key", "") or settings.gemini_api_key
    gemini_model = get_setting_value(db, "gemini_model", settings.gemini_model)
    ai_status = await check_gemini_status(api_key, gemini_model)

    return DashboardResponse(
        total_resumes=len(resumes),
        total_jobs_saved=total_jobs,
        recent_resumes=[to_summary(r) for r in resumes[:6]],
        recent_activity=[ActivityOut.model_validate(a) for a in activities],
        ai_available=ai_status.available,
        ai_model=gemini_model,
    )
