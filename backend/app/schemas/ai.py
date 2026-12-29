"""Pydantic schemas for Google Gemini AI assistance and local settings."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.resume import ResumeOut


AITaskType = Literal[
    "improve_summary",
    "rewrite_bullets",
    "action_verbs",
    "skills_description",
    "grammar_clarity",
]


class AIStatusResponse(BaseModel):
    available: bool
    provider: str = "gemini"
    model: str
    api_key_configured: bool = False
    message: str


class AIImproveRequest(BaseModel):
    task: AITaskType
    text: str = Field(min_length=1, max_length=15000)
    target_role: str = Field(default="", max_length=160)


class AIImproveResponse(BaseModel):
    task: AITaskType
    model: str
    output: str
    used_fallback: bool = False
    notice: str


class ActionVerbsRequest(BaseModel):
    text: str = Field(default="", max_length=10000)
    category: str = Field(default="", max_length=60)


class ActionVerbsResponse(BaseModel):
    weak_verbs_found: list[str]
    suggested_verbs: dict[str, list[str]]
    tip: str


class SettingsOut(BaseModel):
    gemini_model: str
    gemini_api_key_configured: bool
    gemini_api_key_masked: str
    gemini_timeout_seconds: int
    app_name: str
    app_version: str
    storage_type: str = "SQLite (local-only)"
    database_exists: bool
    database_size_bytes: int
    total_resumes: int
    total_jobs: int
    privacy_note: str


class SettingsUpdate(BaseModel):
    gemini_model: str = Field(min_length=1, max_length=120)
    gemini_api_key: str | None = Field(default=None, max_length=300)
    clear_api_key: bool = False


class ResumeOptimizeRequest(BaseModel):
    resume_id: str = Field(min_length=1, max_length=36)
    job_description: str = Field(default="", max_length=30000)


class BulletOptimization(BaseModel):
    experience_index: int
    role: str
    company: str
    improved_description: str


class ResumeOptimizeResponse(BaseModel):
    improved_summary: str
    experience_updates: list[BulletOptimization]
    ats_tips: list[str]
    model: str
    used_fallback: bool = False
    notice: str


class FullResumeGenerateRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: str = Field(default="", max_length=254)
    phone: str = Field(default="", max_length=60)
    location: str = Field(default="", max_length=200)
    linkedin: str = Field(default="", max_length=500)
    github: str = Field(default="", max_length=500)
    target_role: str = Field(min_length=1, max_length=200)
    experience_level: str = Field(default="Fresher / Student", max_length=80)
    skills_input: str = Field(default="", max_length=3000)
    education_notes: str = Field(default="", max_length=3000)
    experience_notes: str = Field(default="", max_length=6000)
    projects_notes: str = Field(default="", max_length=5000)
    certifications_notes: str = Field(default="", max_length=2000)
    languages_notes: str = Field(default="", max_length=1000)
    job_description: str = Field(default="", max_length=15000)
    template: str = Field(default="modern", max_length=80)


class FullResumeGenerateResponse(BaseModel):
    resume: ResumeOut
    model: str
    used_fallback: bool = False
    notice: str


class ChatMessage(BaseModel):
    role: Literal["user", "model"]
    content: str = Field(min_length=1, max_length=10000)


class AIChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)
    resume_id: str | None = Field(default=None, max_length=36)


class AIChatResponse(BaseModel):
    reply: str
    model: str
    used_fallback: bool = False
    resume_title: str | None = None
    notice: str
