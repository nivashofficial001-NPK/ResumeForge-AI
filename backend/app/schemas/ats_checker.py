"""Pydantic schemas for the Gemini-powered resume file ATS Score Checker."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.resume import ResumeOut


class ATSSubScores(BaseModel):
    formatting: int = Field(ge=0, le=100)
    keywords: int = Field(ge=0, le=100)
    clarity: int = Field(ge=0, le=100)
    completeness: int = Field(ge=0, le=100)


class ATSSectionFeedback(BaseModel):
    section: str
    status: Literal["good", "improve", "missing"]
    feedback: str


class ATSFileCheckResponse(BaseModel):
    filename: str
    word_count: int
    overall_score: int = Field(ge=0, le=100)
    grade: str
    sub_scores: ATSSubScores
    summary: str
    strengths: list[str]
    issues: list[str]
    matched_keywords: list[str]
    missing_keywords: list[str]
    section_feedback: list[ATSSectionFeedback]
    action_plan: list[str]
    model: str
    used_fallback: bool = False
    disclaimer: str
    resume_text: str = ""


class SavedResumeATSRequest(BaseModel):
    resume_id: str = Field(min_length=1, max_length=36)
    job_description: str = Field(default="", max_length=20000)


class ATSFixRequest(BaseModel):
    filename: str = Field(default="resume", max_length=200)
    resume_text: str = Field(min_length=1, max_length=20000)
    issues: list[str] = Field(default_factory=list, max_length=20)
    action_plan: list[str] = Field(default_factory=list, max_length=20)
    job_description: str = Field(default="", max_length=20000)
    template: str = Field(default="modern", max_length=80)


class BeforeAfterDiff(BaseModel):
    section: str
    reason: str
    before: str
    after: str


class ATSFixResponse(BaseModel):
    resume: ResumeOut
    changes_made: list[str]
    diffs: list[BeforeAfterDiff] = Field(default_factory=list)
    model: str
    used_fallback: bool = False
    notice: str
