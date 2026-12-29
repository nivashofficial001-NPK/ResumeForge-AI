"""Google Gemini AI assistant endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.schemas.ai import (
    AIChatRequest,
    AIChatResponse,
    AIImproveRequest,
    AIImproveResponse,
    AIStatusResponse,
    ActionVerbsRequest,
    ActionVerbsResponse,
    FullResumeGenerateRequest,
    FullResumeGenerateResponse,
    ResumeOptimizeRequest,
    ResumeOptimizeResponse,
)
from app.schemas.resume import ResumeOut
from app.services.ai_service import (
    chat_with_gemini,
    check_gemini_status,
    generate_full_resume_with_gemini,
    get_action_verb_report,
    optimize_resume_for_ats,
    run_ai_improvement,
)
from app.services.resume_service import (
    create_resume,
    get_resume,
    get_setting_value,
    log_activity,
    resume_to_plain_text,
)
from fastapi import HTTPException, status

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


def _resolve_gemini_config(db: Session) -> tuple[str, str]:
    settings = get_settings()
    api_key = get_setting_value(db, "gemini_api_key", "") or settings.gemini_api_key
    model = get_setting_value(db, "gemini_model", settings.gemini_model)
    return api_key, model


@router.get("/status", response_model=AIStatusResponse)
async def ai_status(db: Session = Depends(get_db)) -> AIStatusResponse:
    api_key, model = _resolve_gemini_config(db)
    return await check_gemini_status(api_key, model)


@router.post("/improve", response_model=AIImproveResponse)
async def improve_text(payload: AIImproveRequest, db: Session = Depends(get_db)) -> AIImproveResponse:
    api_key, model = _resolve_gemini_config(db)
    return await run_ai_improvement(
        task=payload.task,
        text=payload.text,
        target_role=payload.target_role,
        api_key=api_key,
        model=model,
    )


@router.post("/action-verbs", response_model=ActionVerbsResponse)
def action_verbs(payload: ActionVerbsRequest) -> ActionVerbsResponse:
    return get_action_verb_report(payload.text, payload.category)


@router.post("/optimize-resume", response_model=ResumeOptimizeResponse)
async def optimize_resume(
    payload: ResumeOptimizeRequest, db: Session = Depends(get_db)
) -> ResumeOptimizeResponse:
    resume = get_resume(db, payload.resume_id)
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    api_key, model = _resolve_gemini_config(db)
    return await optimize_resume_for_ats(
        resume=resume,
        job_description=payload.job_description,
        api_key=api_key,
        model=model,
    )


@router.post("/generate-resume", response_model=FullResumeGenerateResponse, status_code=status.HTTP_201_CREATED)
async def generate_full_resume(
    payload: FullResumeGenerateRequest, db: Session = Depends(get_db)
) -> FullResumeGenerateResponse:
    api_key, model = _resolve_gemini_config(db)
    resume_payload, used_fallback, notice = await generate_full_resume_with_gemini(
        req=payload,
        api_key=api_key,
        model=model,
    )
    created = create_resume(db, resume_payload)
    log_activity(db, "generated_ai_resume", created.title, created.id)
    db.commit()
    return FullResumeGenerateResponse(
        resume=ResumeOut.model_validate(created),
        model=model,
        used_fallback=used_fallback,
        notice=notice,
    )


@router.post("/chat", response_model=AIChatResponse)
async def ai_chat(payload: AIChatRequest, db: Session = Depends(get_db)) -> AIChatResponse:
    api_key, model = _resolve_gemini_config(db)
    resume_context = ""
    resume_title = None

    if payload.resume_id:
        resume = get_resume(db, payload.resume_id)
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        resume_context = resume_to_plain_text(resume)
        resume_title = resume.title

    return await chat_with_gemini(
        messages=payload.messages,
        api_key=api_key,
        model=model,
        resume_context=resume_context,
        resume_title=resume_title,
    )
