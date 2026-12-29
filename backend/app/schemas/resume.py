"""Pydantic schemas for resumes and nested sections."""

import re
from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


BUILTIN_TEMPLATES = {"modern", "classic", "minimal"}
CUSTOM_TEMPLATE_RE = re.compile(r"^custom:[0-9a-fA-F-]{36}$")


def _validate_template_id(value: str) -> str:
    cleaned = value.strip()
    if cleaned in BUILTIN_TEMPLATES or CUSTOM_TEMPLATE_RE.match(cleaned):
        return cleaned
    raise ValueError("Template must be 'modern', 'classic', 'minimal', or a valid uploaded custom template.")


def _validate_optional_url(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        return ""
    # Allow user to omit scheme only if they typed something like linkedin.com/in/...
    parsed = urlparse(cleaned)
    if not parsed.scheme:
        cleaned = f"https://{cleaned}"
        parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must be a valid http or https address.")
    return cleaned


class EducationBase(BaseModel):
    institution: str = Field(default="", max_length=200)
    degree: str = Field(default="", max_length=200)
    field: str = Field(default="", max_length=200)
    start_date: str = Field(default="", max_length=50)
    end_date: str = Field(default="", max_length=50)
    description: str = Field(default="", max_length=4000)


class EducationOut(EducationBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    sort_order: int = 0


class ExperienceBase(BaseModel):
    company: str = Field(default="", max_length=200)
    role: str = Field(default="", max_length=200)
    start_date: str = Field(default="", max_length=50)
    end_date: str = Field(default="", max_length=50)
    description: str = Field(default="", max_length=6000)


class ExperienceOut(ExperienceBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    sort_order: int = 0


class SkillBase(BaseModel):
    skill_name: str = Field(default="", max_length=120)
    category: str = Field(default="Technical", max_length=120)


class SkillOut(SkillBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    sort_order: int = 0


class ProjectBase(BaseModel):
    project_name: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=4000)
    technologies: str = Field(default="", max_length=500)
    project_url: str = Field(default="", max_length=500)

    @field_validator("project_url")
    @classmethod
    def check_url(cls, value: str) -> str:
        return _validate_optional_url(value)


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    sort_order: int = 0


class CertificationBase(BaseModel):
    name: str = Field(default="", max_length=200)
    issuer: str = Field(default="", max_length=200)
    issue_date: str = Field(default="", max_length=50)
    credential_url: str = Field(default="", max_length=500)

    @field_validator("credential_url")
    @classmethod
    def check_url(cls, value: str) -> str:
        return _validate_optional_url(value)


class CertificationOut(CertificationBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    sort_order: int = 0


class LanguageBase(BaseModel):
    language_name: str = Field(default="", max_length=100)
    proficiency: str = Field(default="Professional", max_length=60)


class LanguageOut(LanguageBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    sort_order: int = 0


class ResumeBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    full_name: str = Field(default="", max_length=200)
    email: str = Field(default="", max_length=254)
    phone: str = Field(default="", max_length=60)
    location: str = Field(default="", max_length=200)
    linkedin: str = Field(default="", max_length=500)
    github: str = Field(default="", max_length=500)
    summary: str = Field(default="", max_length=5000)
    template: str = Field(default="modern", max_length=80)

    @field_validator("template")
    @classmethod
    def check_template(cls, value: str) -> str:
        return _validate_template_id(value)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Resume title cannot be empty.")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            return ""
        # Reuse EmailStr validation logic via TypeAdapter only when non-empty
        from pydantic import TypeAdapter

        return str(TypeAdapter(EmailStr).validate_python(cleaned))

    @field_validator("linkedin", "github")
    @classmethod
    def validate_profile_urls(cls, value: str) -> str:
        return _validate_optional_url(value)


class ResumeCreate(ResumeBase):
    education: list[EducationBase] = Field(default_factory=list, max_length=30)
    experience: list[ExperienceBase] = Field(default_factory=list, max_length=40)
    skills: list[SkillBase] = Field(default_factory=list, max_length=120)
    projects: list[ProjectBase] = Field(default_factory=list, max_length=30)
    certifications: list[CertificationBase] = Field(default_factory=list, max_length=30)
    languages: list[LanguageBase] = Field(default_factory=list, max_length=20)


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    full_name: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=60)
    location: str | None = Field(default=None, max_length=200)
    linkedin: str | None = Field(default=None, max_length=500)
    github: str | None = Field(default=None, max_length=500)
    summary: str | None = Field(default=None, max_length=5000)
    template: str | None = Field(default=None, max_length=80)

    @field_validator("template")
    @classmethod
    def check_optional_template(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_template_id(value)
    education: list[EducationBase] | None = Field(default=None, max_length=30)
    experience: list[ExperienceBase] | None = Field(default=None, max_length=40)
    skills: list[SkillBase] | None = Field(default=None, max_length=120)
    projects: list[ProjectBase] | None = Field(default=None, max_length=30)
    certifications: list[CertificationBase] | None = Field(default=None, max_length=30)
    languages: list[LanguageBase] | None = Field(default=None, max_length=20)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Resume title cannot be empty.")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return ""
        from pydantic import TypeAdapter

        return str(TypeAdapter(EmailStr).validate_python(cleaned))

    @field_validator("linkedin", "github")
    @classmethod
    def validate_profile_urls(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_optional_url(value)


class ResumeSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    full_name: str
    template: str
    updated_at: datetime
    created_at: datetime
    skills_count: int = 0
    experience_count: int = 0
    completeness: int = 0


class ResumeOut(ResumeBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime
    updated_at: datetime
    education: list[EducationOut] = Field(default_factory=list)
    experience: list[ExperienceOut] = Field(default_factory=list)
    skills: list[SkillOut] = Field(default_factory=list)
    projects: list[ProjectOut] = Field(default_factory=list)
    certifications: list[CertificationOut] = Field(default_factory=list)
    languages: list[LanguageOut] = Field(default_factory=list)
