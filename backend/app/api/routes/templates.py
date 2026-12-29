"""API endpoints for uploading, customizing, and applying resume template formats."""

import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import CustomTemplate
from app.schemas.common import MessageResponse
from app.schemas.resume import ResumeCreate, ResumeOut
from app.schemas.template import (
    CreateResumeFromTemplateRequest,
    CustomTemplateOut,
    CustomTemplateUpdate,
    CustomTemplateUploadResponse,
)
from app.services.resume_service import create_resume, log_activity
from app.services.template_parser import (
    MAX_TEMPLATE_BYTES,
    extract_basic_prefill,
    extract_template_file,
    to_custom_template_out,
)

router = APIRouter(prefix="/templates", tags=["Templates"])


@router.get("", response_model=list[CustomTemplateOut])
def list_custom_templates(db: Session = Depends(get_db)) -> list[CustomTemplateOut]:
    rows = list(db.scalars(select(CustomTemplate).order_by(CustomTemplate.created_at.desc())).all())
    return [to_custom_template_out(r) for r in rows]


@router.get("/{template_id}", response_model=CustomTemplateOut)
def get_custom_template(template_id: str, db: Session = Depends(get_db)) -> CustomTemplateOut:
    row = db.get(CustomTemplate, template_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")
    return to_custom_template_out(row)


@router.post("/upload", response_model=CustomTemplateUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_template(
    file: UploadFile = File(...),
    name: str = Form(default=""),
    db: Session = Depends(get_db),
) -> CustomTemplateUploadResponse:
    raw_bytes = await file.read(MAX_TEMPLATE_BYTES + 1)
    if len(raw_bytes) > MAX_TEMPLATE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Template file exceeds the 5 MB limit.",
        )

    try:
        parsed = extract_template_file(file.filename or "template.txt", raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    display_name = name.strip() or Path(parsed["source_filename"]).stem.replace("_", " ").title()
    display_name = display_name[:160] or "Uploaded Template"

    row = CustomTemplate(
        name=display_name,
        source_filename=parsed["source_filename"],
        source_type=parsed["source_type"],
        section_order_json=json.dumps(parsed["section_order"]),
        section_labels_json=json.dumps(parsed["section_labels"]),
        header_alignment=parsed["header_alignment"],
        font_family=parsed["font_family"],
        accent_color=parsed["accent_color"],
        detected_headings_json=json.dumps(parsed["detected_headings"]),
        raw_preview_text=parsed["raw_preview_text"],
    )
    db.add(row)
    db.flush()
    log_activity(db, "uploaded_template", display_name, None)
    db.commit()
    db.refresh(row)

    out = to_custom_template_out(row)
    detected_count = len(out.detected_headings)
    msg = (
        f"Uploaded '{out.name}'. Detected {detected_count} section heading(s) and extracted "
        "layout formatting for building ATS-friendly resumes."
    )
    return CustomTemplateUploadResponse(template=out, parsed_with_ai=False, message=msg)


@router.put("/{template_id}", response_model=CustomTemplateOut)
def update_custom_template(
    template_id: str,
    payload: CustomTemplateUpdate,
    db: Session = Depends(get_db),
) -> CustomTemplateOut:
    row = db.get(CustomTemplate, template_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")

    if payload.name is not None:
        row.name = payload.name
    if payload.section_order is not None:
        # Preserve uniqueness and keep order exact
        unique_order = list(dict.fromkeys(payload.section_order))
        row.section_order_json = json.dumps(unique_order)
    if payload.section_labels is not None:
        try:
            existing = json.loads(row.section_labels_json) or {}
        except json.JSONDecodeError:
            existing = {}
        for k, v in payload.section_labels.items():
            if v.strip():
                existing[k] = v.strip()[:60]
        row.section_labels_json = json.dumps(existing)
    if payload.header_alignment is not None:
        row.header_alignment = payload.header_alignment
    if payload.font_family is not None:
        row.font_family = payload.font_family
    if payload.accent_color is not None:
        row.accent_color = payload.accent_color

    db.commit()
    db.refresh(row)
    return to_custom_template_out(row)


@router.delete("/{template_id}", response_model=MessageResponse)
def delete_custom_template(template_id: str, db: Session = Depends(get_db)) -> MessageResponse:
    row = db.get(CustomTemplate, template_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")
    db.delete(row)
    db.commit()
    return MessageResponse(message="Template deleted successfully.")


@router.post(
    "/{template_id}/create-resume",
    response_model=ResumeOut,
    status_code=status.HTTP_201_CREATED,
)
def create_resume_from_template(
    template_id: str,
    payload: CreateResumeFromTemplateRequest,
    db: Session = Depends(get_db),
) -> ResumeOut:
    row = db.get(CustomTemplate, template_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")

    prefill = extract_basic_prefill(row.raw_preview_text) if payload.prefill_from_upload else {}
    title = payload.title.strip() or f"{row.name} Resume"
    create_payload = ResumeCreate(
        title=title[:200],
        full_name=prefill.get("full_name", ""),
        email=prefill.get("email", ""),
        phone=prefill.get("phone", ""),
        linkedin=prefill.get("linkedin", ""),
        github=prefill.get("github", ""),
        summary=prefill.get("summary", ""),
        template=f"custom:{row.id}",
    )
    resume = create_resume(db, create_payload)
    return ResumeOut.model_validate(resume)
