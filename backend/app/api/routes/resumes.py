"""CRUD, duplicate, and ATS-readable PDF export endpoints for resumes."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import CustomTemplate
from app.schemas.common import MessageResponse
from app.schemas.resume import ResumeCreate, ResumeOut, ResumeSummaryOut, ResumeUpdate
from app.services.pdf_service import generate_resume_pdf
from app.services.resume_service import (
    create_resume,
    delete_resume,
    duplicate_resume,
    get_resume,
    list_resumes,
    log_activity,
    sanitize_filename,
    to_summary,
    update_resume,
)

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.get("", response_model=list[ResumeSummaryOut])
def get_all_resumes(db: Session = Depends(get_db)) -> list[ResumeSummaryOut]:
    resumes = list_resumes(db)
    return [to_summary(r) for r in resumes]


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def create_new_resume(payload: ResumeCreate, db: Session = Depends(get_db)) -> ResumeOut:
    resume = create_resume(db, payload)
    return ResumeOut.model_validate(resume)


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume_by_id(resume_id: str, db: Session = Depends(get_db)) -> ResumeOut:
    resume = get_resume(db, resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return ResumeOut.model_validate(resume)


@router.put("/{resume_id}", response_model=ResumeOut)
def update_resume_by_id(
    resume_id: str, payload: ResumeUpdate, db: Session = Depends(get_db)
) -> ResumeOut:
    resume = get_resume(db, resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    updated = update_resume(db, resume, payload)
    return ResumeOut.model_validate(updated)


@router.delete("/{resume_id}", response_model=MessageResponse)
def delete_resume_by_id(resume_id: str, db: Session = Depends(get_db)) -> MessageResponse:
    resume = get_resume(db, resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    delete_resume(db, resume)
    return MessageResponse(message="Resume deleted successfully.")


@router.post("/{resume_id}/duplicate", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def duplicate_resume_by_id(resume_id: str, db: Session = Depends(get_db)) -> ResumeOut:
    resume = get_resume(db, resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    copy = duplicate_resume(db, resume)
    return ResumeOut.model_validate(copy)


@router.get("/{resume_id}/pdf")
def export_resume_pdf(
    resume_id: str,
    template: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
) -> Response:
    resume = get_resume(db, resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    selected_tpl = (template or resume.template or "modern").strip()
    custom_template_obj = None
    tpl_slug = selected_tpl

    if selected_tpl.startswith("custom:"):
        custom_id = selected_tpl[len("custom:") :]
        custom_template_obj = db.get(CustomTemplate, custom_id)
        tpl_slug = "custom" if custom_template_obj else "modern"
    elif selected_tpl not in {"modern", "classic", "minimal"}:
        selected_tpl = "modern"
        tpl_slug = "modern"

    pdf_bytes = generate_resume_pdf(
        resume,
        template_override=selected_tpl,
        custom_template=custom_template_obj,
    )
    stem = sanitize_filename(resume.full_name or resume.title, fallback="resume")
    filename = f"{stem}_{tpl_slug}.pdf"

    log_activity(db, "exported_pdf", resume.title, resume.id)
    db.commit()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
