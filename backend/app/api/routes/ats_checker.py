"""API routes for uploading a resume file and running Gemini AI ATS score analysis."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.schemas.ats_checker import (
    ATSFileCheckResponse,
    ATSFixRequest,
    ATSFixResponse,
    SavedResumeATSRequest,
)
from app.schemas.resume import ResumeOut
from app.services.ats_checker_service import fix_resume_issues_with_gemini, run_ats_file_review
from app.services.resume_service import (
    create_resume,
    get_resume,
    get_setting_value,
    log_activity,
    resume_to_plain_text,
)
from app.services.template_parser import MAX_TEMPLATE_BYTES, extract_template_file

router = APIRouter(prefix="/ats-checker", tags=["ATS Score Checker"])


def _gemini_creds(db: Session) -> tuple[str, str]:
    settings = get_settings()
    api_key = get_setting_value(db, "gemini_api_key", "") or settings.gemini_api_key
    model = get_setting_value(db, "gemini_model", settings.gemini_model)
    return api_key, model


@router.post("/upload", response_model=ATSFileCheckResponse)
async def check_uploaded_resume(
    file: UploadFile = File(...),
    job_description: str = Form(default=""),
    db: Session = Depends(get_db),
) -> ATSFileCheckResponse:
    raw_bytes = await file.read(MAX_TEMPLATE_BYTES + 1)
    if len(raw_bytes) > MAX_TEMPLATE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Resume file exceeds the 5 MB limit.",
        )

    try:
        parsed = extract_template_file(file.filename or "resume.txt", raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    api_key, model = _gemini_creds(db)
    result = await run_ats_file_review(
        resume_text=parsed["raw_preview_text"],
        filename=parsed["source_filename"],
        job_description=job_description[:20000],
        api_key=api_key,
        model=model,
    )
    log_activity(db, "checked_ats_score", parsed["source_filename"], None)
    db.commit()
    return result


@router.post("/saved", response_model=ATSFileCheckResponse)
async def check_saved_resume(
    payload: SavedResumeATSRequest,
    db: Session = Depends(get_db),
) -> ATSFileCheckResponse:
    resume = get_resume(db, payload.resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    plain_text = resume_to_plain_text(resume)
    if not plain_text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected resume has no content yet. Add details first.",
        )

    api_key, model = _gemini_creds(db)
    result = await run_ats_file_review(
        resume_text=plain_text,
        filename=resume.title,
        job_description=payload.job_description,
        api_key=api_key,
        model=model,
    )
    log_activity(db, "checked_ats_score", resume.title, resume.id)
    db.commit()
    return result


@router.post("/fix-issues", response_model=ATSFixResponse, status_code=status.HTTP_201_CREATED)
async def fix_resume_issues(
    payload: ATSFixRequest,
    db: Session = Depends(get_db),
) -> ATSFixResponse:
    api_key, model = _gemini_creds(db)
    fixed_payload, changes_made, diffs, used_fallback, notice = await fix_resume_issues_with_gemini(
        req=payload,
        api_key=api_key,
        model=model,
    )
    created = create_resume(db, fixed_payload)
    log_activity(db, "fixed_ats_resume", created.title, created.id)
    db.commit()
    return ATSFixResponse(
        resume=ResumeOut.model_validate(created),
        changes_made=changes_made,
        diffs=diffs,
        model=model,
        used_fallback=used_fallback,
        notice=notice,
    )
