"""Google Gemini API integration with strict honesty guardrails and graceful fallback.

API keys are never hard-coded, logged, or returned unmasked to the frontend.
"""

import json
import logging
import re

import httpx

from app.core.config import get_settings
from app.db.models import Resume
from app.schemas.ai import (
    AIChatResponse,
    AIImproveResponse,
    AIStatusResponse,
    AITaskType,
    ActionVerbsResponse,
    BulletOptimization,
    ChatMessage,
    FullResumeGenerateRequest,
    ResumeOptimizeResponse,
)
from app.schemas.resume import (
    CertificationBase,
    EducationBase,
    ExperienceBase,
    LanguageBase,
    ProjectBase,
    ResumeCreate,
    SkillBase,
    _validate_template_id,
)
from app.schemas.ats import AISectionFeedback, ATSAIAnalyzeResponse, ATSAnalyzeResponse
from app.services.ats_service import (
    STRONG_ACTION_VERBS_BY_CATEGORY,
    WEAK_ACTION_VERBS,
    check_weak_verbs,
)

logger = logging.getLogger(__name__)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
VALID_MODEL_RE = re.compile(r"^[a-zA-Z0-9._-]+$")

SYSTEM_GUARDRAIL = (
    "You are an ethical resume writing assistant inside ResumeForge AI. "
    "Strict rules you must follow:\n"
    "1. NEVER invent, fabricate, or assume employment history, degrees, certifications, skills, "
    "achievements, metrics, percentages, dollar figures, or years of experience.\n"
    "2. Use ONLY the facts provided by the user.\n"
    "3. Improve clarity, conciseness, grammar, and active phrasing without exaggerating.\n"
    "4. Return only the improved content without preambles or meta-commentary."
)

TASK_PROMPTS: dict[AITaskType, str] = {
    "improve_summary": (
        "Rewrite the following professional summary so it is crisp, clear, and ATS-friendly. "
        "Keep every fact strictly faithful to the source text."
    ),
    "rewrite_bullets": (
        "Rewrite the following resume experience bullet points using strong, accurate action verbs "
        "and concise phrasing. Do NOT add metrics or tools that were not mentioned."
    ),
    "action_verbs": (
        "Suggest stronger, accurate action verbs for the following resume text and show a revised "
        "version using only facts present in the original."
    ),
    "skills_description": (
        "Organize and describe the following user-provided skills cleanly for a resume without "
        "adding any new skills not explicitly listed."
    ),
    "grammar_clarity": (
        "Fix grammar, punctuation, and clarity issues in the following resume text while keeping "
        "the exact meaning and factual details intact."
    ),
}


def mask_api_key(api_key: str) -> str:
    """Return a non-sensitive masked preview of a Gemini API key."""
    key = api_key.strip()
    if not key:
        return ""
    if len(key) <= 8:
        return "••••"
    return f"{key[:4]}••••{key[-4:]}"


def validate_gemini_model(model: str) -> str:
    cleaned = model.strip()
    if cleaned.startswith("models/"):
        cleaned = cleaned[len("models/") :]
    if not cleaned or not VALID_MODEL_RE.match(cleaned):
        raise ValueError("Invalid Gemini model name. Example: gemini-3.5-flash-lite")
    return cleaned


def _extract_gemini_text(payload: dict) -> str:
    candidates = payload.get("candidates") or []
    if not candidates:
        return ""
    parts = candidates[0].get("content", {}).get("parts") or []
    return "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict)).strip()


async def _call_gemini(
    *,
    api_key: str,
    model: str,
    prompt: str,
    json_mode: bool = False,
    timeout_seconds: float = 45.0,
) -> str:
    """Send a generateContent request to the Gemini REST API."""
    clean_model = validate_gemini_model(model)
    url = f"{GEMINI_API_BASE}/{clean_model}:generateContent"

    gen_config: dict = {"temperature": 0.2}
    if json_mode:
        gen_config["responseMimeType"] = "application/json"

    body = {
        "system_instruction": {"parts": [{"text": SYSTEM_GUARDRAIL}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": gen_config,
    }

    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        last_exc: Exception | None = None
        for attempt in range(2):
            resp = await client.post(
                url,
                params={"key": api_key.strip()},
                json=body,
            )
            if resp.status_code in {400, 401, 403}:
                raise PermissionError(f"Gemini API rejected the request ({resp.status_code}). Check your API key.")
            if resp.status_code == 404:
                raise ValueError(f"Gemini model '{clean_model}' was not found.")
            if resp.status_code == 429:
                raise RuntimeError("Gemini API rate limit reached. Please wait and try again.")
            if resp.status_code in {500, 502, 503, 504} and attempt == 0:
                last_exc = httpx.HTTPStatusError("Transient Gemini error", request=resp.request, response=resp)
                continue
            resp.raise_for_status()
            text = _extract_gemini_text(resp.json())
            if not text:
                raise ValueError("Gemini returned an empty response.")
            return text
        if last_exc:
            raise last_exc
        raise RuntimeError("Gemini API request failed.")


async def check_gemini_status(api_key: str, model: str) -> AIStatusResponse:
    """Verify whether a Gemini API key is configured and reachable."""
    clean_key = api_key.strip()
    try:
        clean_model = validate_gemini_model(model)
    except ValueError as exc:
        return AIStatusResponse(
            available=False,
            provider="gemini",
            model=model,
            api_key_configured=bool(clean_key),
            message=str(exc),
        )

    if not clean_key:
        return AIStatusResponse(
            available=False,
            provider="gemini",
            model=clean_model,
            api_key_configured=False,
            message=(
                "No Gemini API key configured yet. Add your key in Settings (or GEMINI_API_KEY in .env) "
                "to enable AI rewriting and AI ATS scoring. All non-AI features remain fully available."
            ),
        )

    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(
                f"{GEMINI_API_BASE}/{clean_model}",
                params={"key": clean_key},
            )
            if resp.status_code in {400, 401, 403}:
                return AIStatusResponse(
                    available=False,
                    provider="gemini",
                    model=clean_model,
                    api_key_configured=True,
                    message="Gemini API key appears invalid or lacks permission. Please double-check it in Settings.",
                )
            if resp.status_code == 404:
                return AIStatusResponse(
                    available=False,
                    provider="gemini",
                    model=clean_model,
                    api_key_configured=True,
                    message=f"Gemini model '{clean_model}' was not found. Try 'gemini-3.5-flash-lite'.",
                )
            resp.raise_for_status()
            return AIStatusResponse(
                available=True,
                provider="gemini",
                model=clean_model,
                api_key_configured=True,
                message=f"Connected to Google Gemini API using model '{clean_model}'.",
            )
    except httpx.TimeoutException:
        return AIStatusResponse(
            available=False,
            provider="gemini",
            model=clean_model,
            api_key_configured=True,
            message="Timed out connecting to Gemini API. Non-AI features remain fully available.",
        )
    except httpx.HTTPError:
        return AIStatusResponse(
            available=False,
            provider="gemini",
            model=clean_model,
            api_key_configured=True,
            message="Could not reach Google Gemini API right now. Check your internet connection.",
        )


def _deterministic_fallback(task: AITaskType, text: str) -> str:
    """Provide safe, rule-based editing suggestions when Gemini API is unavailable."""
    cleaned = " ".join(line.strip() for line in text.strip().splitlines() if line.strip())
    weak_found = check_weak_verbs(text)

    if task == "action_verbs":
        lines = []
        if weak_found:
            lines.append("Weak phrases detected:")
            for weak in weak_found:
                alts = ", ".join(WEAK_ACTION_VERBS[weak])
                lines.append(f'- "{weak}" -> {alts}')
        else:
            lines.append("No common weak verbs detected. Consider these strong verbs where accurate:")
            for cat, verbs in STRONG_ACTION_VERBS_BY_CATEGORY.items():
                lines.append(f"- {cat}: {', '.join(verbs[:5])}")
        return "\n".join(lines)

    if task == "rewrite_bullets":
        bullets = [ln.strip().lstrip("•-*").strip() for ln in text.splitlines() if ln.strip()]
        revised = []
        for b in bullets:
            out = b
            for weak, alts in WEAK_ACTION_VERBS.items():
                if out.lower().startswith(weak):
                    out = alts[0] + out[len(weak) :]
                    break
            if out and not out.endswith("."):
                out += "."
            revised.append(f"- {out[0].upper() + out[1:] if out else out}")
        return "\n".join(revised) if revised else cleaned

    if task == "skills_description":
        items = [x.strip() for x in text.replace("\n", ",").split(",") if x.strip()]
        unique_items = list(dict.fromkeys(items))
        return "Skills (user-provided): " + ", ".join(unique_items)

    result = cleaned.replace(" ,", ",").replace(" .", ".")
    if result:
        result = result[0].upper() + result[1:]
        if not result.endswith("."):
            result += "."
    return result


async def run_ai_improvement(
    task: AITaskType,
    text: str,
    target_role: str,
    api_key: str,
    model: str,
) -> AIImproveResponse:
    """Call Google Gemini API to improve writing; gracefully fall back if unavailable."""
    settings = get_settings()
    if not api_key.strip():
        return AIImproveResponse(
            task=task,
            model=model,
            output=_deterministic_fallback(task, text),
            used_fallback=True,
            notice=(
                "No Gemini API key is configured, so a rule-based suggestion is shown instead. "
                "Add your Gemini API key in Settings to enable Gemini AI rewriting."
            ),
        )

    role_clause = (
        f"\nTarget role context (do not invent experience for it): {target_role.strip()}"
        if target_role.strip()
        else ""
    )
    prompt = f"{TASK_PROMPTS[task]}{role_clause}\n\nUSER TEXT:\n{text.strip()}"

    try:
        output = await _call_gemini(
            api_key=api_key,
            model=model,
            prompt=prompt,
            timeout_seconds=float(settings.gemini_timeout_seconds),
        )
        return AIImproveResponse(
            task=task,
            model=model,
            output=output,
            used_fallback=False,
            notice=f"Generated via Google Gemini ({model}). Review carefully to ensure every detail reflects your real experience.",
        )
    except Exception as exc:
        logger.info("Gemini API request failed (%s); returning deterministic fallback.", type(exc).__name__)
        return AIImproveResponse(
            task=task,
            model=model,
            output=_deterministic_fallback(task, text),
            used_fallback=True,
            notice=(
                f"Gemini API is unavailable ({type(exc).__name__}), so a rule-based suggestion is shown instead."
            ),
        )


def get_action_verb_report(text: str, category: str = "") -> ActionVerbsResponse:
    weak_found = check_weak_verbs(text)
    if category and category in STRONG_ACTION_VERBS_BY_CATEGORY:
        verbs = {category: STRONG_ACTION_VERBS_BY_CATEGORY[category]}
    else:
        verbs = STRONG_ACTION_VERBS_BY_CATEGORY
    return ActionVerbsResponse(
        weak_verbs_found=weak_found,
        suggested_verbs=verbs,
        tip="Choose verbs that accurately describe what you actually did—avoid exaggerating your role.",
    )


def _extract_json_object(raw_text: str) -> dict | None:
    """Safely extract the first JSON object from a Gemini response string."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


def _build_fallback_ai_ats(
    deterministic: ATSAnalyzeResponse,
    resume_text: str,
    model: str,
    reason: str,
) -> ATSAIAnalyzeResponse:
    """Transparent rule-based ATS review used whenever Gemini API is unavailable."""
    blended = round((deterministic.keyword_score * 0.65) + (deterministic.section_score * 0.35))
    blended = max(0, min(100, int(blended)))

    strengths: list[str] = []
    present_sections = [c.section for c in deterministic.section_checks if c.present]
    if present_sections:
        strengths.append(f"Detected core sections: {', '.join(present_sections)}.")
    if deterministic.matched_keywords:
        strengths.append(
            f"Matched {len(deterministic.matched_keywords)} job-relevant terms: "
            f"{', '.join(deterministic.matched_keywords[:8])}."
        )
    if not deterministic.formatting_issues:
        strengths.append("Formatting appears clean, concise, and easy for ATS parsers to read.")

    critical_gaps: list[str] = []
    if deterministic.missing_keywords:
        critical_gaps.append(
            f"Job description mentions terms not currently found: {', '.join(deterministic.missing_keywords[:8])}. "
            "Only add those you genuinely know."
        )
    missing_sections = [c.section for c in deterministic.section_checks if not c.present]
    if missing_sections:
        critical_gaps.append(f"Consider adding missing sections: {', '.join(missing_sections)}.")
    for issue in deterministic.formatting_issues:
        critical_gaps.append(issue)

    section_feedback = [
        AISectionFeedback(section=c.section, advice=c.note)
        for c in deterministic.section_checks
        if not c.present
    ]
    if not section_feedback:
        section_feedback.append(
            AISectionFeedback(
                section="Overall Structure",
                advice="All core ATS sections are present. Keep bullet points concise and reverse-chronological.",
            )
        )

    weak_found = check_weak_verbs(resume_text)
    bullet_tips = deterministic.action_verb_suggestions[:5] or [
        "Start each experience bullet with a clear action verb describing your actual contribution.",
        "Keep bullets focused on what you built, improved, or supported—without exaggerating metrics.",
    ]
    if weak_found:
        bullet_tips.append(
            f"Weak verbs flagged ({', '.join(weak_found[:5])}) — replace with accurate active verbs."
        )

    checklist = [
        "Use a single-column A4 layout with standard section headings (no text boxes or tables for prose).",
        "Include exact wording for skills you genuinely possess that appear in the job description.",
        "Use standard hyphen/bullet characters and consistent date formatting (e.g., Jun 2023 - Present).",
        "Keep contact details (email, phone, LinkedIn, GitHub) in the main document body—not inside images.",
        "Verify generated PDF text is selectable and readable by downloading and copying a line.",
    ]

    assessment = (
        f"Rule-based readiness estimate: {blended}/100 "
        "(weighted 65% keyword coverage + 35% section completeness). "
        "Configure your Gemini API key in Settings for deeper AI review and tailored rewrites."
    )

    return ATSAIAnalyzeResponse(
        deterministic=deterministic,
        ai_readiness_score=blended,
        overall_assessment=assessment,
        strengths=strengths or ["Resume text was parsed cleanly."],
        critical_gaps=critical_gaps or ["No major structural gaps detected."],
        section_feedback=section_feedback,
        bullet_rewrite_tips=bullet_tips,
        ats_checklist=checklist,
        model=model,
        used_fallback=True,
        notice=reason,
    )


async def run_gemini_ats_review(
    deterministic: ATSAnalyzeResponse,
    resume_text: str,
    job_description: str,
    api_key: str,
    model: str,
) -> ATSAIAnalyzeResponse:
    """Use Google Gemini API to produce structured ATS readiness feedback alongside deterministic math."""
    settings = get_settings()
    if not api_key.strip():
        return _build_fallback_ai_ats(
            deterministic,
            resume_text,
            model,
            "No Gemini API key is configured, so a rule-based ATS readiness review is shown instead. "
            "Add your Gemini API key in Settings to enable Gemini AI scoring & feedback.",
        )

    prompt = (
        "Analyze the RESUME against the JOB DESCRIPTION for ATS-friendliness and clarity.\n"
        "You are given the deterministic keyword coverage facts below—stay consistent with them.\n"
        f"- Keyword Coverage: {deterministic.keyword_score}% "
        f"({len(deterministic.matched_keywords)}/{deterministic.total_keywords_considered})\n"
        f"- Matched Keywords: {', '.join(deterministic.matched_keywords[:20])}\n"
        f"- Missing Keywords: {', '.join(deterministic.missing_keywords[:20])}\n"
        f"- Section Completeness: {deterministic.section_score}%\n\n"
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "ai_readiness_score": integer 0-100,\n'
        '  "overall_assessment": "2-3 sentence honest evaluation",\n'
        '  "strengths": ["short bullet", ...],\n'
        '  "critical_gaps": ["short bullet", ...],\n'
        '  "section_feedback": [{"section": "Name", "advice": "Actionable advice"}],\n'
        '  "bullet_rewrite_tips": ["Honest improvement tip based ONLY on provided text", ...],\n'
        '  "ats_checklist": ["Concrete check item", ...]\n'
        "}\n\n"
        "STRICT RULES: Never recommend inventing skills, metrics, degrees, or experience. "
        "Do not claim this is a real commercial ATS score.\n\n"
        f"RESUME:\n{resume_text[:8000]}\n\n"
        f"JOB DESCRIPTION:\n{job_description[:6000]}"
    )

    try:
        raw_output = await _call_gemini(
            api_key=api_key,
            model=model,
            prompt=prompt,
            json_mode=True,
            timeout_seconds=float(settings.gemini_timeout_seconds),
        )
        parsed = _extract_json_object(raw_output)
        if not parsed:
            raise ValueError("Gemini response was not valid JSON.")

        score = int(parsed.get("ai_readiness_score", round(deterministic.keyword_score)))
        score = max(0, min(100, score))

        raw_sec = parsed.get("section_feedback") or []
        section_fb = [
            AISectionFeedback(
                section=str(item.get("section", "Section"))[:80],
                advice=str(item.get("advice", ""))[:500],
            )
            for item in raw_sec
            if isinstance(item, dict) and item.get("advice")
        ][:8]

        return ATSAIAnalyzeResponse(
            deterministic=deterministic,
            ai_readiness_score=score,
            overall_assessment=str(parsed.get("overall_assessment", ""))[:1200]
            or "Review completed using Google Gemini.",
            strengths=[str(x)[:300] for x in (parsed.get("strengths") or []) if x][:8],
            critical_gaps=[str(x)[:300] for x in (parsed.get("critical_gaps") or []) if x][:8],
            section_feedback=section_fb,
            bullet_rewrite_tips=[str(x)[:350] for x in (parsed.get("bullet_rewrite_tips") or []) if x][:8],
            ats_checklist=[str(x)[:250] for x in (parsed.get("ats_checklist") or []) if x][:8],
            model=model,
            used_fallback=False,
            notice=(
                f"AI review generated via Google Gemini ({model}). "
                "Verify every suggestion matches your real experience—this is not a commercial ATS score."
            ),
        )
    except Exception as exc:
        logger.info("Gemini ATS review unavailable (%s); using deterministic fallback.", type(exc).__name__)
        return _build_fallback_ai_ats(
            deterministic,
            resume_text,
            model,
            f"Gemini API is unavailable ({type(exc).__name__}), so a rule-based ATS review is shown instead.",
        )


async def optimize_resume_for_ats(
    resume: Resume,
    job_description: str,
    api_key: str,
    model: str,
) -> ResumeOptimizeResponse:
    """Suggest truthful ATS-friendly summary & bullet rewrites for a saved resume."""
    fallback_summary = _deterministic_fallback("improve_summary", resume.summary) if resume.summary.strip() else ""
    fallback_exps = [
        BulletOptimization(
            experience_index=idx,
            role=exp.role,
            company=exp.company,
            improved_description=_deterministic_fallback("rewrite_bullets", exp.description)
            if exp.description.strip()
            else exp.description,
        )
        for idx, exp in enumerate(resume.experience)
    ]

    summary_res = (
        await run_ai_improvement(
            task="improve_summary",
            text=resume.summary,
            target_role=job_description[:200] if job_description.strip() else "",
            api_key=api_key,
            model=model,
        )
        if resume.summary.strip()
        else None
    )

    used_fallback = True if summary_res is None else summary_res.used_fallback
    improved_summary = summary_res.output if summary_res else fallback_summary

    exp_updates: list[BulletOptimization] = []
    for idx, exp in enumerate(resume.experience[:6]):
        if not exp.description.strip():
            continue
        res = await run_ai_improvement(
            task="rewrite_bullets",
            text=exp.description,
            target_role=exp.role,
            api_key=api_key,
            model=model,
        )
        used_fallback = used_fallback and res.used_fallback
        exp_updates.append(
            BulletOptimization(
                experience_index=idx,
                role=exp.role,
                company=exp.company,
                improved_description=res.output,
            )
        )

    tips = [
        "Keep only skills and keywords you genuinely have experience with.",
        "Use clean hyphen bullets starting with strong, accurate action verbs.",
        "Export using a single-column template (Built-in or Uploaded) for reliable ATS parsing.",
    ]

    if not exp_updates:
        exp_updates = fallback_exps

    notice = (
        f"Optimized via Google Gemini ({model}). Review carefully before applying changes."
        if not used_fallback
        else "Gemini API key is not configured or unreachable, so safe rule-based improvements are previewed."
    )

    return ResumeOptimizeResponse(
        improved_summary=improved_summary,
        experience_updates=exp_updates,
        ats_tips=tips,
        model=model,
        used_fallback=used_fallback,
        notice=notice,
    )


def _clean_safe_url(raw: str) -> str:
    value = str(raw or "").strip()
    if not value:
        return ""
    if not value.startswith(("http://", "https://")):
        if "." in value and " " not in value:
            value = f"https://{value}"
        else:
            return ""
    return value[:500]


def _clean_safe_email(raw: str) -> str:
    value = str(raw or "").strip()
    if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
        return value[:254]
    return ""


def _build_fallback_full_resume(req: FullResumeGenerateRequest) -> ResumeCreate:
    """Deterministic fallback structuring user notes without inventing any facts."""
    try:
        tpl = _validate_template_id(req.template)
    except ValueError:
        tpl = "modern"

    skills = [
        SkillBase(skill_name=s.strip()[:120], category="Technical")
        for s in re.split(r"[,;\n]+", req.skills_input)
        if s.strip()
    ][:40]

    skill_names = ", ".join(s.skill_name for s in skills[:6])
    summary = (
        f"{req.target_role.strip()} ({req.experience_level.strip()})"
        + (f" with skills in {skill_names}." if skill_names else ".")
    )

    education: list[EducationBase] = []
    if req.education_notes.strip():
        for line in req.education_notes.splitlines():
            cleaned = line.strip(" -•*\t")
            if cleaned:
                education.append(EducationBase(institution=cleaned[:200]))

    experience: list[ExperienceBase] = []
    if req.experience_notes.strip():
        bullets = "\n".join(
            f"- {ln.strip(' -•*\t')}" for ln in req.experience_notes.splitlines() if ln.strip(" -•*\t")
        )
        experience.append(
            ExperienceBase(
                role=req.target_role.strip()[:200],
                company="",
                description=bullets[:5000],
            )
        )

    projects: list[ProjectBase] = []
    if req.projects_notes.strip():
        for idx, line in enumerate(req.projects_notes.splitlines()):
            cleaned = line.strip(" -•*\t")
            if cleaned:
                parts = cleaned.split(":", 1)
                if len(parts) == 2:
                    projects.append(
                        ProjectBase(
                            project_name=parts[0].strip()[:200],
                            description=f"- {parts[1].strip()}"[:3500],
                        )
                    )
                else:
                    projects.append(
                        ProjectBase(
                            project_name=f"Project {idx + 1}",
                            description=f"- {cleaned}"[:3500],
                        )
                    )

    certifications = [
        CertificationBase(name=ln.strip(" -•*\t")[:200])
        for ln in req.certifications_notes.splitlines()
        if ln.strip(" -•*\t")
    ][:15]

    languages = [
        LanguageBase(language_name=ln.strip(" -•*\t")[:100], proficiency="Professional")
        for ln in re.split(r"[,;\n]+", req.languages_notes)
        if ln.strip(" -•*\t")
    ][:10]

    return ResumeCreate(
        title=f"{req.full_name.strip()} - {req.target_role.strip()}"[:200],
        full_name=req.full_name.strip()[:200],
        email=_clean_safe_email(req.email),
        phone=req.phone.strip()[:60],
        location=req.location.strip()[:200],
        linkedin=_clean_safe_url(req.linkedin),
        github=_clean_safe_url(req.github),
        summary=summary[:1500],
        template=tpl,
        education=education[:15],
        experience=experience[:15],
        skills=skills,
        projects=projects[:15],
        certifications=certifications,
        languages=languages,
    )


async def generate_full_resume_with_gemini(
    req: FullResumeGenerateRequest,
    api_key: str,
    model: str,
) -> tuple[ResumeCreate, bool, str]:
    """Generate a complete, structured, ATS-friendly ResumeCreate using Google Gemini API.

    Strictly uses only details provided by the user—never fabricates companies,
    degrees, certifications, dates, metrics, or skills.
    """
    settings = get_settings()
    try:
        chosen_tpl = _validate_template_id(req.template)
    except ValueError:
        chosen_tpl = "modern"

    if not api_key.strip():
        return (
            _build_fallback_full_resume(req),
            True,
            "No Gemini API key configured, so your details were structured cleanly using the rule-based builder.",
        )

    jd_section = (
        f"\nTARGET JOB DESCRIPTION (use only to highlight matching real skills/keywords—never invent missing ones):\n"
        f"{req.job_description.strip()[:6000]}"
        if req.job_description.strip()
        else ""
    )

    prompt = (
        "Build a complete, polished, ATS-friendly resume in valid JSON using ONLY the user facts below.\n"
        "Strict honesty rules:\n"
        "1. NEVER invent fake company names, job titles, degrees, certifications, dates, URLs, numbers, percentages, or skills not supplied by the user.\n"
        "2. If a field/section has no user information (e.g. no certifications provided), return an empty list [].\n"
        "3. Rewrite notes into crisp, professional, action-verb bullet points (one bullet per line starting with '- ') strictly grounded in what the user wrote.\n"
        "4. Group the user's provided skills into sensible categories (e.g., Languages, Frontend, Backend, Databases, Tools, Cloud, Soft Skills).\n"
        "5. Write a strong, concise 2-3 sentence ATS-friendly professional summary tailored to the target role using only supplied details.\n\n"
        "Return ONLY valid JSON matching this exact structure:\n"
        "{\n"
        '  "title": "Concise resume title",\n'
        '  "summary": "2-3 sentence professional summary",\n'
        '  "experience": [{"company": "", "role": "", "start_date": "", "end_date": "", "description": "- Bullet 1\\n- Bullet 2"}],\n'
        '  "education": [{"institution": "", "degree": "", "field": "", "start_date": "", "end_date": "", "description": ""}],\n'
        '  "skills": [{"skill_name": "", "category": "Languages"}],\n'
        '  "projects": [{"project_name": "", "description": "- Bullet 1", "technologies": "", "project_url": ""}],\n'
        '  "certifications": [{"name": "", "issuer": "", "issue_date": "", "credential_url": ""}],\n'
        '  "languages": [{"language_name": "", "proficiency": "Fluent"}]\n'
        "}\n\n"
        f"USER DETAILS:\n"
        f"- Full Name: {req.full_name.strip()}\n"
        f"- Target Role: {req.target_role.strip()}\n"
        f"- Experience Level: {req.experience_level.strip()}\n"
        f"- Skills: {req.skills_input.strip() or 'Not provided'}\n"
        f"- Education Notes: {req.education_notes.strip() or 'Not provided'}\n"
        f"- Experience / Internship Notes: {req.experience_notes.strip() or 'Not provided'}\n"
        f"- Projects Notes: {req.projects_notes.strip() or 'Not provided'}\n"
        f"- Certifications Notes: {req.certifications_notes.strip() or 'Not provided'}\n"
        f"- Languages Notes: {req.languages_notes.strip() or 'Not provided'}\n"
        f"{jd_section}"
    )

    try:
        raw_output = await _call_gemini(
            api_key=api_key,
            model=model,
            prompt=prompt,
            json_mode=True,
            timeout_seconds=float(settings.gemini_timeout_seconds),
        )
        parsed = _extract_json_object(raw_output)
        if not parsed:
            raise ValueError("Gemini response was not valid JSON.")

        def _safe_list(key: str) -> list[dict]:
            val = parsed.get(key)
            if not isinstance(val, list):
                return []
            return [item for item in val if isinstance(item, dict)]

        education = [
            EducationBase(
                institution=str(e.get("institution", ""))[:200],
                degree=str(e.get("degree", ""))[:200],
                field=str(e.get("field", ""))[:200],
                start_date=str(e.get("start_date", ""))[:50],
                end_date=str(e.get("end_date", ""))[:50],
                description=str(e.get("description", ""))[:3500],
            )
            for e in _safe_list("education")[:20]
        ]

        experience = [
            ExperienceBase(
                company=str(e.get("company", ""))[:200],
                role=str(e.get("role", ""))[:200],
                start_date=str(e.get("start_date", ""))[:50],
                end_date=str(e.get("end_date", ""))[:50],
                description=str(e.get("description", ""))[:5500],
            )
            for e in _safe_list("experience")[:20]
        ]

        skills = [
            SkillBase(
                skill_name=str(s.get("skill_name", "")).strip()[:120],
                category=str(s.get("category", "Technical")).strip()[:120] or "Technical",
            )
            for s in _safe_list("skills")[:80]
            if str(s.get("skill_name", "")).strip()
        ]

        projects = [
            ProjectBase(
                project_name=str(p.get("project_name", ""))[:200],
                description=str(p.get("description", ""))[:3500],
                technologies=str(p.get("technologies", ""))[:500],
                project_url=_clean_safe_url(str(p.get("project_url", ""))),
            )
            for p in _safe_list("projects")[:20]
        ]

        certifications = [
            CertificationBase(
                name=str(c.get("name", ""))[:200],
                issuer=str(c.get("issuer", ""))[:200],
                issue_date=str(c.get("issue_date", ""))[:50],
                credential_url=_clean_safe_url(str(c.get("credential_url", ""))),
            )
            for c in _safe_list("certifications")[:20]
            if str(c.get("name", "")).strip()
        ]

        languages = [
            LanguageBase(
                language_name=str(l.get("language_name", ""))[:100],
                proficiency=str(l.get("proficiency", "Professional"))[:60] or "Professional",
            )
            for l in _safe_list("languages")[:15]
            if str(l.get("language_name", "")).strip()
        ]

        title = str(parsed.get("title", "")).strip() or f"{req.full_name.strip()} - {req.target_role.strip()}"
        resume_create = ResumeCreate(
            title=title[:200],
            full_name=req.full_name.strip()[:200],
            email=_clean_safe_email(req.email),
            phone=req.phone.strip()[:60],
            location=req.location.strip()[:200],
            linkedin=_clean_safe_url(req.linkedin),
            github=_clean_safe_url(req.github),
            summary=str(parsed.get("summary", "")).strip()[:4000],
            template=chosen_tpl,
            education=education,
            experience=experience,
            skills=skills,
            projects=projects,
            certifications=certifications,
            languages=languages,
        )
        return (
            resume_create,
            False,
            f"Full ATS-friendly resume generated via Google Gemini ({model}) and saved to your local database.",
        )
    except Exception as exc:
        logger.info("Gemini full resume generation failed (%s); using fallback.", type(exc).__name__)
        return (
            _build_fallback_full_resume(req),
            True,
            f"Gemini API was unavailable ({type(exc).__name__}), so your resume was structured cleanly using the rule-based builder.",
        )


async def chat_with_gemini(
    messages: list[ChatMessage],
    api_key: str,
    model: str,
    resume_context: str = "",
    resume_title: str | None = None,
) -> AIChatResponse:
    """Interactive multi-turn resume coaching & editing chat powered by Google Gemini."""
    settings = get_settings()
    if not api_key.strip():
        return AIChatResponse(
            reply=(
                "Gemini API key is not configured yet. Open **Settings** and add your Gemini API "
                "key to start interactive AI chat!"
            ),
            model=model,
            used_fallback=True,
            resume_title=resume_title,
            notice="No Gemini API key configured.",
        )

    clean_model = validate_gemini_model(model)
    url = f"{GEMINI_API_BASE}/{clean_model}:generateContent"

    system_text = (
        f"{SYSTEM_GUARDRAIL}\n"
        "You are chatting interactively with the user inside ResumeForge AI. "
        "Be clear, encouraging, concise, and practical. Use short bullet points when helpful."
    )
    if resume_context.strip():
        system_text += (
            f"\n\nACTIVE RESUME CONTEXT ({resume_title or 'Selected Resume'}):\n"
            f"{resume_context.strip()[:9000]}\n"
            "Reference only facts present in this resume. Never invent skills, metrics, or jobs."
        )

    contents = [
        {"role": msg.role, "parts": [{"text": msg.content.strip()}]}
        for msg in messages[-24:]
        if msg.content.strip()
    ]

    body = {
        "system_instruction": {"parts": [{"text": system_text}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.4},
    }

    try:
        async with httpx.AsyncClient(timeout=float(settings.gemini_timeout_seconds)) as client:
            resp = await client.post(url, params={"key": api_key.strip()}, json=body)
            if resp.status_code in {400, 401, 403}:
                raise PermissionError(f"Gemini API rejected the request ({resp.status_code}).")
            if resp.status_code == 404:
                raise ValueError(f"Gemini model '{clean_model}' was not found.")
            if resp.status_code == 429:
                raise RuntimeError("Gemini API rate limit reached.")
            resp.raise_for_status()
            reply = _extract_gemini_text(resp.json())
            if not reply:
                raise ValueError("Gemini returned an empty response.")
            return AIChatResponse(
                reply=reply,
                model=clean_model,
                used_fallback=False,
                resume_title=resume_title,
                notice=f"Powered by Google Gemini ({clean_model}).",
            )
    except Exception as exc:
        logger.info("Gemini chat request failed (%s).", type(exc).__name__)
        return AIChatResponse(
            reply=(
                f"Sorry, I couldn't reach Google Gemini right now ({type(exc).__name__}). "
                "Please check your API key in Settings or try again in a moment."
            ),
            model=clean_model,
            used_fallback=True,
            resume_title=resume_title,
            notice=f"Gemini API error ({type(exc).__name__}).",
        )
