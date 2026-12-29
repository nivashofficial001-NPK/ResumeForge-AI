"""SQLAlchemy ORM models for ResumeForge AI."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Resume(Base):
    """Primary resume record storing personal details, summary, and template choice."""

    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="Untitled Resume")
    full_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    email: Mapped[str] = mapped_column(String(254), nullable=False, default="")
    phone: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    location: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    linkedin: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    github: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    template: Mapped[str] = mapped_column(String(80), nullable=False, default="modern")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    education: Mapped[list["Education"]] = relationship(
        "Education",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Education.sort_order",
    )
    experience: Mapped[list["Experience"]] = relationship(
        "Experience",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Experience.sort_order",
    )
    skills: Mapped[list["Skill"]] = relationship(
        "Skill",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Skill.sort_order",
    )
    projects: Mapped[list["Project"]] = relationship(
        "Project",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Project.sort_order",
    )
    certifications: Mapped[list["Certification"]] = relationship(
        "Certification",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Certification.sort_order",
    )
    languages: Mapped[list["Language"]] = relationship(
        "Language",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Language.sort_order",
    )
    jobs: Mapped[list["Job"]] = relationship(
        "Job",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="Job.created_at.desc()",
    )


class Education(Base):
    """Education entries linked to a resume."""

    __tablename__ = "education"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    institution: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    degree: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    field: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    start_date: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    end_date: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="education")


class Experience(Base):
    """Work experience entries linked to a resume."""

    __tablename__ = "experience"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    start_date: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    end_date: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="experience")


class Skill(Base):
    """Technical or domain skill linked to a resume."""

    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(120), nullable=False, default="Technical")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="skills")


class Project(Base):
    """Project entries linked to a resume."""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    technologies: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    project_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="projects")


class Certification(Base):
    """Certification entries linked to a resume."""

    __tablename__ = "certifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    issuer: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    issue_date: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    credential_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="certifications")


class Language(Base):
    """Spoken/written languages linked to a resume."""

    __tablename__ = "languages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    proficiency: Mapped[str] = mapped_column(String(60), nullable=False, default="Professional")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="languages")


class Job(Base):
    """Saved job descriptions compared against a resume."""

    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    company: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    job_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="jobs")


class ActivityLog(Base):
    """Privacy-safe local activity feed storing only action metadata."""

    __tablename__ = "activity_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    resume_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AppSetting(Base):
    """Local user preferences (such as Gemini model and API key)."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class CustomTemplate(Base):
    """User-uploaded resume template format storing extracted section order and styling cues."""

    __tablename__ = "custom_templates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(16), nullable=False)
    section_order_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    section_labels_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    header_alignment: Mapped[str] = mapped_column(String(16), nullable=False, default="left")
    font_family: Mapped[str] = mapped_column(String(16), nullable=False, default="sans")
    accent_color: Mapped[str] = mapped_column(String(16), nullable=False, default="#1d4ed8")
    detected_headings_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    raw_preview_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
