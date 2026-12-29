"""Pydantic schemas for job description matching and saved jobs."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class JobMatchRequest(BaseModel):
    resume_id: str | None = Field(default=None, max_length=36)
    resume_text: str = Field(default="", max_length=30000)
    job_title: str = Field(default="", max_length=200)
    company: str = Field(default="", max_length=200)
    job_description: str = Field(min_length=1, max_length=30000)
    save_job: bool = False


class JobMatchResponse(BaseModel):
    required_skills: list[str]
    preferred_skills: list[str]
    experience_requirements: list[str]
    education_requirements: list[str]
    important_keywords: list[str]
    matching_skills: list[str]
    matching_preferred_skills: list[str]
    missing_skills: list[str]
    missing_preferred_skills: list[str]
    keyword_coverage: float
    suggestions: list[str]
    saved_job_id: str | None = None
    disclaimer: str


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    resume_id: str
    job_title: str
    company: str
    job_description: str
    created_at: datetime
