"""Pydantic schemas for uploaded custom resume templates."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


CanonicalSection = Literal[
    "summary",
    "experience",
    "projects",
    "skills",
    "education",
    "certifications",
    "languages",
]

DEFAULT_SECTION_ORDER: list[str] = [
    "summary",
    "experience",
    "projects",
    "skills",
    "education",
    "certifications",
    "languages",
]

DEFAULT_SECTION_LABELS: dict[str, str] = {
    "summary": "PROFESSIONAL SUMMARY",
    "experience": "EXPERIENCE",
    "projects": "PROJECTS",
    "skills": "SKILLS",
    "education": "EDUCATION",
    "certifications": "CERTIFICATIONS",
    "languages": "LANGUAGES",
}


class CustomTemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    template_key: str
    name: str
    source_filename: str
    source_type: str
    section_order: list[str]
    section_labels: dict[str, str]
    header_alignment: Literal["left", "center"]
    font_family: Literal["sans", "serif"]
    accent_color: str
    detected_headings: list[str]
    raw_preview_text: str
    created_at: datetime


class CustomTemplateUploadResponse(BaseModel):
    template: CustomTemplateOut
    parsed_with_ai: bool = False
    message: str


class CustomTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    section_order: list[CanonicalSection] | None = None
    section_labels: dict[str, str] | None = None
    header_alignment: Literal["left", "center"] | None = None
    font_family: Literal["sans", "serif"] | None = None
    accent_color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Template name cannot be empty.")
        return cleaned


class CreateResumeFromTemplateRequest(BaseModel):
    title: str = Field(default="", max_length=200)
    prefill_from_upload: bool = True
