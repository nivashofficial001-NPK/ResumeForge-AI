"""Pydantic schemas for the deterministic ATS analyzer."""

from pydantic import BaseModel, Field


class ATSAnalyzeRequest(BaseModel):
    resume_id: str | None = Field(default=None, max_length=36)
    resume_text: str = Field(default="", max_length=30000)
    job_description: str = Field(min_length=1, max_length=30000)


class SectionCheck(BaseModel):
    section: str
    present: bool
    note: str


class ATSAnalyzeResponse(BaseModel):
    keyword_score: float
    matched_keywords: list[str]
    missing_keywords: list[str]
    total_keywords_considered: int
    section_score: float
    section_checks: list[SectionCheck]
    formatting_issues: list[str]
    action_verb_suggestions: list[str]
    recommendations: list[str]
    disclaimer: str


class AISectionFeedback(BaseModel):
    section: str
    advice: str


class ATSAIAnalyzeResponse(BaseModel):
    deterministic: ATSAnalyzeResponse
    ai_readiness_score: int = Field(ge=0, le=100)
    overall_assessment: str
    strengths: list[str]
    critical_gaps: list[str]
    section_feedback: list[AISectionFeedback]
    bullet_rewrite_tips: list[str]
    ats_checklist: list[str]
    model: str
    used_fallback: bool = False
    notice: str
