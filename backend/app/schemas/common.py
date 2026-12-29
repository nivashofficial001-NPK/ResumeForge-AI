"""Shared schemas for dashboard, activity, and error responses."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.resume import ResumeSummaryOut


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    action: str
    entity_title: str
    resume_id: str | None = None
    created_at: datetime


class DashboardResponse(BaseModel):
    total_resumes: int
    total_jobs_saved: int
    recent_resumes: list[ResumeSummaryOut]
    recent_activity: list[ActivityOut]
    ai_available: bool
    ai_model: str


class MessageResponse(BaseModel):
    message: str
