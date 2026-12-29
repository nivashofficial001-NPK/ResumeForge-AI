"""Job description parser and matcher.

Clearly separates required vs. preferred skills using explicit section headings
and cue phrases, without fabricating requirements.
"""

import re

from app.schemas.job import JobMatchResponse
from app.services.ats_service import (
    ATS_DISCLAIMER,
    _term_in_text,
    extract_keywords,
    extract_known_skills,
    normalize_text,
)


PREFERRED_HEADER_PATTERNS = re.compile(
    r"(?i)^\s*(preferred|nice to have|bonus|plus|desired|optional|good to have|additional qualifications)"
)
REQUIRED_HEADER_PATTERNS = re.compile(
    r"(?i)^\s*(required|requirements|minimum qualifications|basic qualifications|must have|"
    r"what you bring|skills|technical skills|qualifications|key responsibilities|who you are)"
)


def _split_required_and_preferred_text(job_description: str) -> tuple[str, str]:
    """Split JD lines into required-context and preferred-context buckets."""
    required_lines: list[str] = []
    preferred_lines: list[str] = []
    mode = "required"

    for raw_line in job_description.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Handle inline "Preferred: ..." / "Nice to have: ..." clauses on the same line as required skills
        inline_split = re.split(
            r"(?i)(?=\b(?:preferred|nice to have|bonus|good to have|optional)\s*:)",
            line,
            maxsplit=1,
        )
        if len(inline_split) == 2 and inline_split[0].strip():
            required_lines.append(inline_split[0].strip())
            preferred_lines.append(inline_split[1].strip())
            continue

        # Detect heading transitions
        if len(line) <= 70:
            if PREFERRED_HEADER_PATTERNS.search(line):
                mode = "preferred"
                preferred_lines.append(line)
                continue
            if REQUIRED_HEADER_PATTERNS.search(line):
                mode = "required"
                required_lines.append(line)
                continue

        # Detect inline preferred cues on a single bullet
        lower_line = line.lower()
        if any(
            cue in lower_line
            for cue in (
                "nice to have",
                "is a plus",
                "preferred",
                "bonus if",
                "would be a plus",
            )
        ):
            preferred_lines.append(line)
        elif mode == "preferred":
            preferred_lines.append(line)
        else:
            required_lines.append(line)

    return "\n".join(required_lines), "\n".join(preferred_lines)


def _extract_experience_requirements(job_description: str) -> list[str]:
    matches: list[str] = []
    seen: set[str] = set()
    for line in job_description.splitlines():
        cleaned = line.strip(" -•*\t")
        if not cleaned:
            continue
        if re.search(r"\b\d+\s*\+?\s*(?:to\s*\d+\s*)?years?\b", cleaned, re.IGNORECASE):
            short = cleaned[:200]
            if short.lower() not in seen:
                seen.add(short.lower())
                matches.append(short)
    return matches[:8]


def _extract_education_requirements(job_description: str) -> list[str]:
    matches: list[str] = []
    seen: set[str] = set()
    edu_regex = re.compile(
        r"\b(bachelor'?s?|master'?s?|ph\.?d\.?|associate'?s?|degree in|computer science|"
        r"engineering degree|equivalent experience|b\.sc|m\.sc|b\.tech|m\.tech)\b",
        re.IGNORECASE,
    )
    for line in job_description.splitlines():
        cleaned = line.strip(" -•*\t")
        if not cleaned:
            continue
        if edu_regex.search(cleaned):
            short = cleaned[:200]
            if short.lower() not in seen:
                seen.add(short.lower())
                matches.append(short)
    return matches[:6]


def match_job_description(resume_text: str, job_description: str) -> JobMatchResponse:
    """Compare a resume against a pasted job description transparently."""
    norm_resume = normalize_text(resume_text)
    req_text, pref_text = _split_required_and_preferred_text(job_description)

    required_skills = extract_known_skills(req_text)
    preferred_skills_raw = extract_known_skills(pref_text)
    # Keep preferred separate from required so nothing is double-counted
    preferred_skills = [s for s in preferred_skills_raw if s not in required_skills]

    matching_required = [s for s in required_skills if _term_in_text(s, norm_resume)]
    missing_required = [s for s in required_skills if not _term_in_text(s, norm_resume)]

    matching_preferred = [s for s in preferred_skills if _term_in_text(s, norm_resume)]
    missing_preferred = [s for s in preferred_skills if not _term_in_text(s, norm_resume)]

    # Keyword coverage uses required skills if detected, otherwise top extracted keywords
    important_keywords = extract_keywords(job_description, max_keywords=25)
    basis = required_skills if required_skills else important_keywords
    basis_matched = [kw for kw in basis if _term_in_text(kw, norm_resume)]
    keyword_coverage = round((len(basis_matched) / len(basis)) * 100, 1) if basis else 0.0

    experience_reqs = _extract_experience_requirements(job_description)
    education_reqs = _extract_education_requirements(job_description)

    suggestions: list[str] = []
    if missing_required:
        suggestions.append(
            f"Missing required skills from resume text: {', '.join(missing_required[:8])}. "
            "Highlight any of these only if you genuinely have hands-on experience."
        )
    elif required_skills:
        suggestions.append("Your resume covers all detected required skills listed in this job description.")

    if missing_preferred:
        suggestions.append(
            f"Optional/preferred skills not currently listed: {', '.join(missing_preferred[:6])}. "
            "Include them only if applicable to your background."
        )

    if experience_reqs:
        suggestions.append(
            "Verify your work experience dates and project timelines clearly reflect your actual years of experience."
        )

    if education_reqs:
        suggestions.append(
            "Make sure your Education section clearly states your real degree, field of study, or relevant coursework."
        )

    if not required_skills and not preferred_skills:
        suggestions.append(
            "Few standard technical skill names were detected. Review the important keywords list below to verify wording."
        )

    return JobMatchResponse(
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        experience_requirements=experience_reqs,
        education_requirements=education_reqs,
        important_keywords=important_keywords,
        matching_skills=matching_required,
        matching_preferred_skills=matching_preferred,
        missing_skills=missing_required,
        missing_preferred_skills=missing_preferred,
        keyword_coverage=keyword_coverage,
        suggestions=suggestions,
        disclaimer=ATS_DISCLAIMER,
    )
