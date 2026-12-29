"""Real-world style ATS readiness reviewer combining deterministic checks with Gemini AI."""

import logging

from app.core.config import get_settings
from app.schemas.ats_checker import (
    ATSFileCheckResponse,
    ATSFixRequest,
    ATSFixResponse,
    ATSSectionFeedback,
    ATSSubScores,
    BeforeAfterDiff,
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
from app.services.ai_service import (
    _call_gemini,
    _clean_safe_email,
    _clean_safe_url,
    _extract_json_object,
)
from app.services.template_parser import extract_basic_prefill
from app.services.ats_service import (
    _check_formatting,
    _check_sections,
    analyze_resume_ats,
    check_weak_verbs,
    extract_known_skills,
)

logger = logging.getLogger(__name__)

ATS_HONEST_DISCLAIMER = (
    "This score estimates real-world ATS readiness using industry-standard parsing, keyword, "
    "and formatting criteria analyzed with Google Gemini AI. Individual employers use different "
    "proprietary ATS tools (e.g., Workday, Greenhouse, Taleo), so treat this as a practical guide."
)


def _grade_from_score(score: int) -> str:
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Strong"
    if score >= 55:
        return "Fair"
    return "Needs Improvement"


def _clamp(val: int | float, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, int(round(val))))


def _build_fallback_review(
    resume_text: str,
    filename: str,
    job_description: str,
    model: str,
    reason: str,
) -> ATSFileCheckResponse:
    word_count = len(resume_text.split())
    section_checks = _check_sections(resume_text)
    completeness = _clamp((sum(1 for c in section_checks if c.present) / len(section_checks)) * 100)
    fmt_issues = _check_formatting(resume_text)
    formatting = _clamp(95 - len(fmt_issues) * 15)
    weak = check_weak_verbs(resume_text)
    clarity = _clamp(90 - len(weak) * 8)

    matched: list[str] = []
    missing: list[str] = []
    if job_description.strip():
        det = analyze_resume_ats(resume_text, job_description)
        keywords = _clamp(det.keyword_score)
        matched = det.matched_keywords
        missing = det.missing_keywords
    else:
        found_skills = extract_known_skills(resume_text)
        matched = found_skills[:20]
        keywords = _clamp(min(90, 45 + len(found_skills) * 5))

    overall = _clamp(formatting * 0.25 + keywords * 0.30 + clarity * 0.20 + completeness * 0.25)

    strengths = [f"{c.section} section detected." for c in section_checks if c.present][:6]
    if not fmt_issues:
        strengths.append("Clean linear formatting with no obvious ATS parsing blockers.")
    issues = list(fmt_issues)
    for c in section_checks:
        if not c.present:
            issues.append(f"Missing {c.section}: {c.note}")
    if weak:
        issues.append(f"Passive wording detected ({', '.join(weak[:5])}). Replace with active verbs.")

    sec_feedback = [
        ATSSectionFeedback(
            section=c.section,
            status="good" if c.present else "missing",
            feedback=c.note,
        )
        for c in section_checks
    ]

    action_plan = [
        "Use a single-column layout with clear standard section headings.",
        "Highlight skills you genuinely possess using exact industry terminology.",
        "Start experience bullets with strong, accurate action verbs.",
        "Verify your exported PDF has selectable plain text (no image-only text).",
    ]
    if missing:
        action_plan.insert(
            0,
            f"Consider addressing missing job terms only if you genuinely have experience: {', '.join(missing[:6])}.",
        )

    return ATSFileCheckResponse(
        filename=filename,
        word_count=word_count,
        overall_score=overall,
        grade=_grade_from_score(overall),
        sub_scores=ATSSubScores(
            formatting=formatting,
            keywords=keywords,
            clarity=clarity,
            completeness=completeness,
        ),
        summary=reason,
        strengths=strengths or ["Readable text was successfully extracted from your file."],
        issues=issues or ["No major structural issues detected."],
        matched_keywords=matched,
        missing_keywords=missing,
        section_feedback=sec_feedback,
        action_plan=action_plan,
        model=model,
        used_fallback=True,
        disclaimer=ATS_HONEST_DISCLAIMER,
        resume_text=resume_text[:15000],
    )


async def run_ats_file_review(
    resume_text: str,
    filename: str,
    job_description: str,
    api_key: str,
    model: str,
) -> ATSFileCheckResponse:
    """Analyze an uploaded (or saved) resume using Gemini AI with deterministic guardrails."""
    settings = get_settings()
    word_count = len(resume_text.split())

    if not api_key.strip():
        return _build_fallback_review(
            resume_text,
            filename,
            job_description,
            model,
            "No Gemini API key configured — showing a deterministic ATS readiness estimate.",
        )

    det_info = ""
    if job_description.strip():
        det = analyze_resume_ats(resume_text, job_description)
        det_info = (
            f"\nDETERMINISTIC BASELINE AGAINST JOB DESCRIPTION:\n"
            f"- Keyword Coverage: {det.keyword_score}% ({len(det.matched_keywords)}/{det.total_keywords_considered})\n"
            f"- Matched Keywords: {', '.join(det.matched_keywords[:20])}\n"
            f"- Missing Keywords: {', '.join(det.missing_keywords[:20])}\n"
            f"- Section Completeness: {det.section_score}%\n"
        )
    else:
        skills_found = extract_known_skills(resume_text)
        det_info = (
            "\nNo job description was supplied, so evaluate general real-world ATS readiness.\n"
            f"- Detected skills/keywords: {', '.join(skills_found[:25]) or 'Few standard keywords detected'}\n"
        )

    jd_block = (
        f"\nTARGET JOB DESCRIPTION:\n{job_description.strip()[:6000]}\n"
        if job_description.strip()
        else ""
    )

    prompt = (
        "Act as an experienced technical recruiter and real-world ATS screening specialist.\n"
        "Carefully evaluate the RESUME text below for ATS parsing safety, structure, keyword strength, "
        "clarity, and completeness.\n"
        f"{det_info}\n"
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "overall_score": integer 0-100,\n'
        '  "sub_scores": {\n'
        '    "formatting": integer 0-100,\n'
        '    "keywords": integer 0-100,\n'
        '    "clarity": integer 0-100,\n'
        '    "completeness": integer 0-100\n'
        "  },\n"
        '  "summary": "2-3 sentence honest recruiter-style verdict",\n'
        '  "strengths": ["specific strength", ...],\n'
        '  "issues": ["specific issue or gap", ...],\n'
        '  "matched_keywords": ["keyword found", ...],\n'
        '  "missing_keywords": ["important missing keyword (only mention genuinely relevant terms)", ...],\n'
        '  "section_feedback": [{"section": "Summary|Experience|Education|Skills|Projects|Contact", "status": "good|improve|missing", "feedback": "specific concise note"}],\n'
        '  "action_plan": ["prioritized step to improve ATS score truthfully", ...]\n'
        "}\n\n"
        "STRICT RULES:\n"
        "- Be realistic and fair (do not inflate weak resumes or unfairly penalize strong ones).\n"
        "- Never advise fabricating experience, degrees, certifications, metrics, or skills.\n"
        "- Do not claim this score is from a specific proprietary vendor ATS.\n\n"
        f"RESUME FILE ({filename}, {word_count} words):\n{resume_text[:10000]}\n"
        f"{jd_block}"
    )

    try:
        raw = await _call_gemini(
            api_key=api_key,
            model=model,
            prompt=prompt,
            json_mode=True,
            timeout_seconds=float(settings.gemini_timeout_seconds),
        )
        parsed = _extract_json_object(raw)
        if not parsed:
            raise ValueError("Gemini did not return valid JSON.")

        sub_raw = parsed.get("sub_scores") if isinstance(parsed.get("sub_scores"), dict) else {}
        overall = _clamp(parsed.get("overall_score", 70))
        sub_scores = ATSSubScores(
            formatting=_clamp(sub_raw.get("formatting", overall)),
            keywords=_clamp(sub_raw.get("keywords", overall)),
            clarity=_clamp(sub_raw.get("clarity", overall)),
            completeness=_clamp(sub_raw.get("completeness", overall)),
        )

        sec_fb: list[ATSSectionFeedback] = []
        for item in parsed.get("section_feedback") or []:
            if not isinstance(item, dict) or not item.get("feedback"):
                continue
            raw_status = str(item.get("status", "improve")).lower()
            status = raw_status if raw_status in {"good", "improve", "missing"} else "improve"
            sec_fb.append(
                ATSSectionFeedback(
                    section=str(item.get("section", "Section"))[:60],
                    status=status,  # type: ignore[arg-type]
                    feedback=str(item.get("feedback", ""))[:400],
                )
            )

        return ATSFileCheckResponse(
            filename=filename,
            word_count=word_count,
            overall_score=overall,
            grade=_grade_from_score(overall),
            sub_scores=sub_scores,
            summary=str(parsed.get("summary", "")).strip()[:1000]
            or "ATS review completed using Google Gemini AI.",
            strengths=[str(x)[:300] for x in (parsed.get("strengths") or []) if x][:8],
            issues=[str(x)[:300] for x in (parsed.get("issues") or []) if x][:8],
            matched_keywords=[str(x)[:60] for x in (parsed.get("matched_keywords") or []) if x][:25],
            missing_keywords=[str(x)[:60] for x in (parsed.get("missing_keywords") or []) if x][:20],
            section_feedback=sec_fb[:8],
            action_plan=[str(x)[:300] for x in (parsed.get("action_plan") or []) if x][:8],
            model=model,
            used_fallback=False,
            disclaimer=ATS_HONEST_DISCLAIMER,
            resume_text=resume_text[:15000],
        )
    except Exception as exc:
        logger.info("Gemini ATS file review unavailable (%s); using fallback.", type(exc).__name__)
        return _build_fallback_review(
            resume_text,
            filename,
            job_description,
            model,
            f"Gemini API was temporarily unavailable ({type(exc).__name__}), so a rule-based ATS review is shown instead.",
        )


def _fallback_fixed_resume(req: ATSFixRequest) -> tuple[ResumeCreate, list[str], list[BeforeAfterDiff]]:
    """Safe rule-based cleanup used if Gemini is unavailable."""
    try:
        tpl = _validate_template_id(req.template)
    except ValueError:
        tpl = "modern"
    prefill = extract_basic_prefill(req.resume_text)
    skills = [
        SkillBase(skill_name=s, category="Technical")
        for s in extract_known_skills(req.resume_text)[:30]
    ]
    cleaned_lines = [
        ln.strip(" •-*") for ln in req.resume_text.splitlines() if ln.strip()
    ]
    bullets = "\n".join(f"- {ln}" for ln in cleaned_lines[:20])
    resume = ResumeCreate(
        title=f"{req.filename.rsplit('.', 1)[0]} (ATS Fixed)"[:200],
        full_name=prefill.get("full_name", "") or "Your Name",
        email=_clean_safe_email(prefill.get("email", "")),
        phone=prefill.get("phone", ""),
        linkedin=_clean_safe_url(prefill.get("linkedin", "")),
        github=_clean_safe_url(prefill.get("github", "")),
        summary=prefill.get("summary", ""),
        template=tpl,
        skills=skills,
        experience=[ExperienceBase(role="Experience Summary", company="", description=bullets)] if bullets else [],
    )
    changes = [
        "Organized extracted text into a clean single-column ATS-readable layout.",
        "Detected and grouped technical skills into a dedicated Skills section.",
    ]
    diffs = [
        BeforeAfterDiff(
            section="Formatting & Structure",
            reason="Standardized plain-text lines into ATS-friendly bullet points.",
            before="\n".join(cleaned_lines[:4])[:400] or req.resume_text[:400],
            after="\n".join(f"- {ln}" for ln in cleaned_lines[:4])[:400] or bullets[:400],
        )
    ]
    if skills:
        diffs.append(
            BeforeAfterDiff(
                section="Skills",
                reason="Grouped detected skills into a clear dedicated section.",
                before="(Embedded in raw resume text)",
                after=", ".join(s.skill_name for s in skills[:12]),
            )
        )
    return resume, changes, diffs


async def fix_resume_issues_with_gemini(
    req: ATSFixRequest,
    api_key: str,
    model: str,
) -> tuple[ResumeCreate, list[str], list[BeforeAfterDiff], bool, str]:
    """Use Google Gemini AI to fix real-world ATS issues in the uploaded resume strictly truthfully."""
    settings = get_settings()
    try:
        chosen_tpl = _validate_template_id(req.template)
    except ValueError:
        chosen_tpl = "modern"

    if not api_key.strip():
        res, changes, diffs = _fallback_fixed_resume(req)
        return (
            res,
            changes,
            diffs,
            True,
            "No Gemini API key configured — applied basic structural cleanup using rule-based fallback.",
        )

    issues_block = "\n".join(f"- {x}" for x in req.issues[:12]) or "- Improve overall ATS clarity and formatting."
    plan_block = "\n".join(f"- {x}" for x in req.action_plan[:10])
    jd_block = (
        f"\nTARGET JOB DESCRIPTION (only emphasize matching skills actually present in the resume):\n"
        f"{req.job_description.strip()[:5000]}"
        if req.job_description.strip()
        else ""
    )

    prompt = (
        "You are a senior technical recruiter fixing a user's resume to maximize real-world ATS "
        "parsing accuracy, clarity, and impact.\n"
        "Rewrite and restructure the ORIGINAL RESUME below to resolve the listed ATS ISSUES.\n\n"
        "STRICT TRUTHFULNESS RULES:\n"
        "1. NEVER invent fake companies, fake job titles, fake degrees, fake certifications, fake dates, "
        "fake URLs, fake metrics/percentages, or skills the user does not already have.\n"
        "2. Preserve every real fact, employer, school, project, date, email, phone, and URL from the original.\n"
        "3. Fix passive verbs, grammar, spelling, run-on paragraphs, inconsistent formatting, and unclear headings.\n"
        "4. Group skills into clean categories (e.g., Languages, Backend, Frontend, Databases, Tools).\n"
        "5. Write crisp, action-verb bullet points (one bullet per line starting with '- ').\n"
        "6. If a section is not in the original resume, return an empty list [].\n"
        "7. Populate 'diffs' with 3 to 8 concrete BEFORE/AFTER comparisons quoting actual text from "
        "ORIGINAL RESUME in 'before' (or '(Missing section)' if newly organized from scattered facts) "
        "and your exact improved text in 'after', plus a brief 'reason'.\n\n"
        f"ATS ISSUES TO FIX:\n{issues_block}\n\n"
        + (f"ACTION PLAN:\n{plan_block}\n\n" if plan_block else "")
        + "Return ONLY valid JSON matching this exact structure:\n"
        "{\n"
        '  "changes_made": ["Concise description of real fix applied", ...],\n'
        '  "diffs": [{"section": "Summary|Experience|Skills|Formatting", "reason": "Why this helps ATS", "before": "Exact original text", "after": "Improved replacement text"}],\n'
        '  "title": "Resume title",\n'
        '  "full_name": "",\n'
        '  "email": "",\n'
        '  "phone": "",\n'
        '  "location": "",\n'
        '  "linkedin": "",\n'
        '  "github": "",\n'
        '  "summary": "Polished 2-3 sentence summary",\n'
        '  "experience": [{"company": "", "role": "", "start_date": "", "end_date": "", "description": "- Bullet 1\\n- Bullet 2"}],\n'
        '  "education": [{"institution": "", "degree": "", "field": "", "start_date": "", "end_date": "", "description": ""}],\n'
        '  "skills": [{"skill_name": "", "category": "Languages"}],\n'
        '  "projects": [{"project_name": "", "description": "- Bullet 1", "technologies": "", "project_url": ""}],\n'
        '  "certifications": [{"name": "", "issuer": "", "issue_date": "", "credential_url": ""}],\n'
        '  "languages": [{"language_name": "", "proficiency": "Fluent"}]\n'
        "}\n\n"
        f"ORIGINAL RESUME TEXT:\n{req.resume_text[:12000]}\n"
        f"{jd_block}"
    )

    try:
        raw = await _call_gemini(
            api_key=api_key,
            model=model,
            prompt=prompt,
            json_mode=True,
            timeout_seconds=float(settings.gemini_timeout_seconds),
        )
        parsed = _extract_json_object(raw)
        if not parsed:
            raise ValueError("Gemini returned invalid JSON.")

        def _safe_list(key: str) -> list[dict]:
            val = parsed.get(key)
            return [x for x in val if isinstance(x, dict)] if isinstance(val, list) else []

        prefill = extract_basic_prefill(req.resume_text)
        fixed_title = (
            str(parsed.get("title", "")).strip()
            or f"{str(parsed.get('full_name', '')).strip() or req.filename.rsplit('.', 1)[0]} (ATS Fixed)"
        )

        resume_create = ResumeCreate(
            title=fixed_title[:200],
            full_name=(str(parsed.get("full_name", "")).strip() or prefill.get("full_name", "") or "Your Name")[:200],
            email=_clean_safe_email(str(parsed.get("email", "")) or prefill.get("email", "")),
            phone=(str(parsed.get("phone", "")).strip() or prefill.get("phone", ""))[:60],
            location=str(parsed.get("location", "")).strip()[:200],
            linkedin=_clean_safe_url(str(parsed.get("linkedin", "")) or prefill.get("linkedin", "")),
            github=_clean_safe_url(str(parsed.get("github", "")) or prefill.get("github", "")),
            summary=str(parsed.get("summary", "")).strip()[:4000],
            template=chosen_tpl,
            education=[
                EducationBase(
                    institution=str(e.get("institution", ""))[:200],
                    degree=str(e.get("degree", ""))[:200],
                    field=str(e.get("field", ""))[:200],
                    start_date=str(e.get("start_date", ""))[:50],
                    end_date=str(e.get("end_date", ""))[:50],
                    description=str(e.get("description", ""))[:3500],
                )
                for e in _safe_list("education")[:20]
            ],
            experience=[
                ExperienceBase(
                    company=str(e.get("company", ""))[:200],
                    role=str(e.get("role", ""))[:200],
                    start_date=str(e.get("start_date", ""))[:50],
                    end_date=str(e.get("end_date", ""))[:50],
                    description=str(e.get("description", ""))[:5500],
                )
                for e in _safe_list("experience")[:20]
            ],
            skills=[
                SkillBase(
                    skill_name=str(s.get("skill_name", "")).strip()[:120],
                    category=str(s.get("category", "Technical")).strip()[:120] or "Technical",
                )
                for s in _safe_list("skills")[:80]
                if str(s.get("skill_name", "")).strip()
            ],
            projects=[
                ProjectBase(
                    project_name=str(p.get("project_name", ""))[:200],
                    description=str(p.get("description", ""))[:3500],
                    technologies=str(p.get("technologies", ""))[:500],
                    project_url=_clean_safe_url(str(p.get("project_url", ""))),
                )
                for p in _safe_list("projects")[:20]
            ],
            certifications=[
                CertificationBase(
                    name=str(c.get("name", ""))[:200],
                    issuer=str(c.get("issuer", ""))[:200],
                    issue_date=str(c.get("issue_date", ""))[:50],
                    credential_url=_clean_safe_url(str(c.get("credential_url", ""))),
                )
                for c in _safe_list("certifications")[:20]
                if str(c.get("name", "")).strip()
            ],
            languages=[
                LanguageBase(
                    language_name=str(l.get("language_name", ""))[:100],
                    proficiency=str(l.get("proficiency", "Professional"))[:60] or "Professional",
                )
                for l in _safe_list("languages")[:15]
                if str(l.get("language_name", "")).strip()
            ],
        )

        changes = [str(c)[:250] for c in (parsed.get("changes_made") or []) if c][:10]
        if not changes:
            changes = [
                "Restructured resume sections into clean, ATS-readable format.",
                "Strengthened action verbs and bullet phrasing without inventing facts.",
            ]

        diffs: list[BeforeAfterDiff] = []
        for item in _safe_list("diffs")[:10]:
            after_txt = str(item.get("after", "")).strip()
            if not after_txt:
                continue
            diffs.append(
                BeforeAfterDiff(
                    section=str(item.get("section", "Resume"))[:60],
                    reason=str(item.get("reason", "Improved clarity and ATS readability."))[:260],
                    before=str(item.get("before", "")).strip()[:800] or "(Added from existing resume details)",
                    after=after_txt[:800],
                )
            )
        if not diffs and resume_create.summary:
            diffs.append(
                BeforeAfterDiff(
                    section="Summary",
                    reason="Created a clear, ATS-friendly summary from your original details.",
                    before=extract_basic_prefill(req.resume_text).get("summary") or "(Missing structured summary)",
                    after=resume_create.summary,
                )
            )

        return (
            resume_create,
            changes,
            diffs,
            False,
            f"Fixed ATS issues via Google Gemini ({model}) and saved your updated resume locally.",
        )
    except Exception as exc:
        logger.info("Gemini ATS fix failed (%s); using fallback.", type(exc).__name__)
        res, changes, diffs = _fallback_fixed_resume(req)
        return (
            res,
            changes,
            diffs,
            True,
            f"Gemini API was unavailable ({type(exc).__name__}), so rule-based cleanup was applied.",
        )
