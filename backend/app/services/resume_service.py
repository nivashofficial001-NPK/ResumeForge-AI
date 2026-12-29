"""Resume CRUD, serialization, completeness scoring, and privacy-safe activity logging."""

import re
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    ActivityLog,
    AppSetting,
    Certification,
    Education,
    Experience,
    Job,
    Language,
    Project,
    Resume,
    Skill,
)
from app.schemas.resume import ResumeCreate, ResumeSummaryOut, ResumeUpdate


def log_activity(db: Session, action: str, entity_title: str, resume_id: str | None = None) -> None:
    """Record minimal non-sensitive action metadata for the dashboard feed."""
    entry = ActivityLog(action=action, entity_title=entity_title[:200], resume_id=resume_id)
    db.add(entry)


def _resume_query():
    return select(Resume).options(
        selectinload(Resume.education),
        selectinload(Resume.experience),
        selectinload(Resume.skills),
        selectinload(Resume.projects),
        selectinload(Resume.certifications),
        selectinload(Resume.languages),
    )


def list_resumes(db: Session) -> list[Resume]:
    return list(db.scalars(_resume_query().order_by(Resume.updated_at.desc())).all())


def get_resume(db: Session, resume_id: str) -> Resume | None:
    return db.scalars(_resume_query().where(Resume.id == resume_id)).first()


def calculate_completeness(resume: Resume) -> int:
    """Calculate a transparent 0-100 profile completeness percentage."""
    checks = [
        bool(resume.full_name.strip()),
        bool(resume.email.strip()),
        bool(resume.phone.strip()),
        bool(resume.location.strip()),
        bool(resume.summary.strip()),
        any(e.institution.strip() or e.degree.strip() for e in resume.education),
        any(e.company.strip() or e.role.strip() for e in resume.experience),
        any(s.skill_name.strip() for s in resume.skills),
        any(p.project_name.strip() for p in resume.projects),
        bool(resume.linkedin.strip() or resume.github.strip()),
    ]
    return round((sum(checks) / len(checks)) * 100)


def to_summary(resume: Resume) -> ResumeSummaryOut:
    return ResumeSummaryOut(
        id=resume.id,
        title=resume.title,
        full_name=resume.full_name,
        template=resume.template,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
        skills_count=sum(1 for s in resume.skills if s.skill_name.strip()),
        experience_count=sum(1 for e in resume.experience if e.company.strip() or e.role.strip()),
        completeness=calculate_completeness(resume),
    )


def _replace_children(resume: Resume, data: dict) -> None:
    if "education" in data and data["education"] is not None:
        resume.education = [
            Education(**item, sort_order=idx) for idx, item in enumerate(data["education"])
        ]
    if "experience" in data and data["experience"] is not None:
        resume.experience = [
            Experience(**item, sort_order=idx) for idx, item in enumerate(data["experience"])
        ]
    if "skills" in data and data["skills"] is not None:
        resume.skills = [Skill(**item, sort_order=idx) for idx, item in enumerate(data["skills"])]
    if "projects" in data and data["projects"] is not None:
        resume.projects = [
            Project(**item, sort_order=idx) for idx, item in enumerate(data["projects"])
        ]
    if "certifications" in data and data["certifications"] is not None:
        resume.certifications = [
            Certification(**item, sort_order=idx) for idx, item in enumerate(data["certifications"])
        ]
    if "languages" in data and data["languages"] is not None:
        resume.languages = [
            Language(**item, sort_order=idx) for idx, item in enumerate(data["languages"])
        ]


def create_resume(db: Session, payload: ResumeCreate) -> Resume:
    data = payload.model_dump()
    child_keys = ("education", "experience", "skills", "projects", "certifications", "languages")
    children = {k: data.pop(k) for k in child_keys}

    resume = Resume(**data)
    _replace_children(resume, children)
    db.add(resume)
    db.flush()
    log_activity(db, "created", resume.title, resume.id)
    db.commit()
    return get_resume(db, resume.id)  # type: ignore[return-value]


def update_resume(db: Session, resume: Resume, payload: ResumeUpdate) -> Resume:
    data = payload.model_dump(exclude_unset=True)
    child_keys = ("education", "experience", "skills", "projects", "certifications", "languages")
    children = {k: data.pop(k) for k in child_keys if k in data}

    for field, value in data.items():
        if value is not None:
            setattr(resume, field, value)

    if children:
        _replace_children(resume, children)

    log_activity(db, "updated", resume.title, resume.id)
    db.commit()
    return get_resume(db, resume.id)  # type: ignore[return-value]


def delete_resume(db: Session, resume: Resume) -> None:
    title = resume.title
    resume_id = resume.id
    db.delete(resume)
    log_activity(db, "deleted", title, resume_id)
    db.commit()


def duplicate_resume(db: Session, source: Resume) -> Resume:
    copy_title = f"{source.title} (Copy)"[:200]
    new_resume = Resume(
        title=copy_title,
        full_name=source.full_name,
        email=source.email,
        phone=source.phone,
        location=source.location,
        linkedin=source.linkedin,
        github=source.github,
        summary=source.summary,
        template=source.template,
    )
    new_resume.education = [
        Education(
            institution=e.institution,
            degree=e.degree,
            field=e.field,
            start_date=e.start_date,
            end_date=e.end_date,
            description=e.description,
            sort_order=e.sort_order,
        )
        for e in source.education
    ]
    new_resume.experience = [
        Experience(
            company=e.company,
            role=e.role,
            start_date=e.start_date,
            end_date=e.end_date,
            description=e.description,
            sort_order=e.sort_order,
        )
        for e in source.experience
    ]
    new_resume.skills = [
        Skill(skill_name=s.skill_name, category=s.category, sort_order=s.sort_order)
        for s in source.skills
    ]
    new_resume.projects = [
        Project(
            project_name=p.project_name,
            description=p.description,
            technologies=p.technologies,
            project_url=p.project_url,
            sort_order=p.sort_order,
        )
        for p in source.projects
    ]
    new_resume.certifications = [
        Certification(
            name=c.name,
            issuer=c.issuer,
            issue_date=c.issue_date,
            credential_url=c.credential_url,
            sort_order=c.sort_order,
        )
        for c in source.certifications
    ]
    new_resume.languages = [
        Language(language_name=l.language_name, proficiency=l.proficiency, sort_order=l.sort_order)
        for l in source.languages
    ]
    db.add(new_resume)
    db.flush()
    log_activity(db, "duplicated", new_resume.title, new_resume.id)
    db.commit()
    return get_resume(db, new_resume.id)  # type: ignore[return-value]


def resume_to_plain_text(resume: Resume) -> str:
    """Flatten a resume ORM object into structured plain text for ATS/Job analysis."""
    parts: list[str] = []
    if resume.full_name:
        parts.append(resume.full_name)
    contact = " | ".join(
        x for x in [resume.email, resume.phone, resume.location, resume.linkedin, resume.github] if x
    )
    if contact:
        parts.append(contact)
    if resume.summary:
        parts.append(f"Summary\n{resume.summary}")
    if resume.experience:
        parts.append("Experience")
        for exp in resume.experience:
            parts.append(f"{exp.role} at {exp.company} ({exp.start_date} - {exp.end_date})")
            if exp.description:
                parts.append(exp.description)
    if resume.education:
        parts.append("Education")
        for edu in resume.education:
            parts.append(
                f"{edu.degree} in {edu.field} - {edu.institution} ({edu.start_date} - {edu.end_date})"
            )
            if edu.description:
                parts.append(edu.description)
    if resume.skills:
        skill_list = ", ".join(s.skill_name for s in resume.skills if s.skill_name.strip())
        if skill_list:
            parts.append(f"Skills\n{skill_list}")
    if resume.projects:
        parts.append("Projects")
        for proj in resume.projects:
            parts.append(f"{proj.project_name} - {proj.technologies}")
            if proj.description:
                parts.append(proj.description)
    if resume.certifications:
        parts.append("Certifications")
        for cert in resume.certifications:
            parts.append(f"{cert.name} - {cert.issuer} ({cert.issue_date})")
    if resume.languages:
        langs = ", ".join(
            f"{l.language_name} ({l.proficiency})" for l in resume.languages if l.language_name.strip()
        )
        if langs:
            parts.append(f"Languages\n{langs}")
    return "\n".join(parts)


def sanitize_filename(name: str, fallback: str = "resume") -> str:
    """Produce a safe ASCII filename stem for PDF downloads."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip()).strip("_")
    return (cleaned or fallback)[:80]


def clear_all_user_data(db: Session) -> None:
    """Delete all resumes, jobs, and activity logs from local storage."""
    db.query(Job).delete()
    db.query(Resume).delete()
    db.query(ActivityLog).delete()
    db.commit()


def get_setting_value(db: Session, key: str, default: str) -> str:
    row = db.get(AppSetting, key)
    return row.value if row else default


def set_setting_value(db: Session, key: str, value: str) -> None:
    row = db.get(AppSetting, key)
    if row:
        row.value = value
    else:
        db.add(AppSetting(key=key, value=value))
    db.commit()
