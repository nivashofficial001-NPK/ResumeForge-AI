"""Deterministic, explainable ATS analysis engine.

All calculations are rule-based and transparent:
- Keyword coverage = (matched unique keywords / total unique required keywords) * 100
- No fabricated requirements, no fabricated user skills, and never claims to be
  a real commercial ATS score.
"""

import re
from collections import Counter

from app.schemas.ats import ATSAnalyzeResponse, SectionCheck


ATS_DISCLAIMER = (
    "This is a transparent, rule-based readiness check generated locally by ResumeForge AI. "
    "It does not represent the proprietary score of any real Applicant Tracking System (ATS)."
)

# Common English and job-posting filler words excluded from keyword extraction
STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can", "could",
        "did", "do", "does", "done", "each", "for", "from", "get", "got", "had", "has", "have",
        "having", "he", "her", "here", "him", "his", "how", "if", "in", "into", "is", "it", "its",
        "just", "like", "may", "might", "more", "most", "must", "my", "no", "not", "now", "of",
        "on", "only", "or", "other", "our", "out", "over", "own", "per", "same", "shall", "she",
        "should", "so", "some", "such", "than", "that", "the", "their", "them", "then", "there",
        "these", "they", "this", "those", "through", "to", "too", "under", "up", "us", "very",
        "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom", "why",
        "will", "with", "within", "without", "would", "you", "your", "about", "across", "after",
        "all", "also", "any", "because", "before", "between", "both", "during", "etc", "every",
        "following", "including", "job", "role", "position", "company", "team", "work", "working",
        "experience", "years", "year", "strong", "ability", "skills", "skill", "using", "use",
        "used", "plus", "good", "great", "excellent", "well", "high", "new", "make", "help",
        "build", "building", "looking", "seeking", "ideal", "candidate", "required", "requirements",
        "preferred", "nice", "qualifications", "responsibilities", "duties", "benefits", "salary",
        "equal", "opportunity", "employer", "apply", "please", "join", "full", "time", "part",
        "remote", "hybrid", "onsite", "day", "days", "week", "month", "related", "equivalent",
        "minimum", "least", "degree", "bachelor", "master", "phd", "education", "field",
        "knowledge", "understanding", "familiarity", "proficiency", "proficient", "solid",
        "proven", "track", "record", "demonstrated", "environment", "fast", "paced", "self",
        "motivated", "detail", "oriented", "player", "communicate", "communication", "written",
        "verbal", "interpersonal", "solve", "solving", "problem", "problems", "solutions",
        "develop", "developing", "development", "design", "designing", "maintain", "support",
        "ensure", "deliver", "manage", "collaborate", "across", "various", "multiple",
    }
)

# Curated technical and professional multi-word & symbol-bearing terms
KNOWN_SKILLS: list[str] = [
    # Languages
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "golang", "rust",
    "ruby", "php", "swift", "kotlin", "scala", "r", "sql", "bash", "shell", "powershell",
    "html", "html5", "css", "css3", "graphql", "matlab",
    # Frontend
    "react", "next.js", "nextjs", "vue", "vue.js", "angular", "svelte", "redux",
    "tailwind css", "tailwindcss", "bootstrap", "material ui", "shadcn/ui", "webpack",
    "vite", "sass", "responsive design", "accessibility", "wcag", "storybook",
    # Backend & APIs
    "fastapi", "django", "flask", "node.js", "nodejs", "express", "express.js",
    "spring boot", "asp.net", ".net", "laravel", "rails", "ruby on rails", "rest api",
    "restful apis", "rest", "grpc", "websockets", "microservices", "oauth", "jwt",
    "sqlalchemy", "prisma", "pydantic", "celery", "rabbitmq", "kafka",
    # Databases
    "postgresql", "postgres", "mysql", "sqlite", "mongodb", "redis", "elasticsearch",
    "dynamodb", "cassandra", "oracle", "sql server", "supabase", "firebase", "neo4j",
    # Cloud & DevOps
    "aws", "amazon web services", "azure", "gcp", "google cloud", "docker", "kubernetes",
    "terraform", "ansible", "jenkins", "github actions", "gitlab ci", "ci/cd", "linux",
    "nginx", "prometheus", "grafana", "datadog", "helm", "serverless", "lambda",
    # Data & AI/ML
    "machine learning", "deep learning", "nlp", "natural language processing", "llm",
    "generative ai", "rag", "pytorch", "tensorflow", "scikit-learn", "pandas", "numpy",
    "spark", "airflow", "dbt", "tableau", "power bi", "etl", "data analysis",
    "data engineering", "data visualization", "statistics", "ollama", "langchain",
    "openai", "hugging face", "computer vision",
    # Testing & Quality
    "pytest", "jest", "vitest", "react testing library", "cypress", "playwright",
    "selenium", "unit testing", "integration testing", "tdd", "qa", "test automation",
    "postman", "swagger", "openapi",
    # Tools & Practices
    "git", "github", "gitlab", "bitbucket", "jira", "confluence", "figma", "agile",
    "scrum", "kanban", "system design", "object-oriented programming", "oop",
    "functional programming", "security", "cybersecurity", "owasp", "observability",
    "networking", "distributed systems", "product management", "project management",
    "stakeholder management", "technical writing", "ui/ux", "ux design", "seo",
    "excel", "microsoft office", "salesforce", "sap", "erp", "crm",
]

WEAK_ACTION_VERBS: dict[str, list[str]] = {
    "helped": ["Supported", "Contributed to", "Collaborated on", "Assisted in"],
    "worked on": ["Developed", "Built", "Implemented", "Engineered"],
    "responsible for": ["Led", "Managed", "Owned", "Directed"],
    "handled": ["Administered", "Coordinated", "Resolved", "Executed"],
    "made": ["Created", "Designed", "Produced", "Constructed"],
    "did": ["Executed", "Performed", "Completed", "Delivered"],
    "fixed": ["Resolved", "Debugged", "Remediated", "Patched"],
    "assisted": ["Supported", "Enabled", "Facilitated", "Coordinated"],
    "was part of": ["Collaborated within", "Partnered with", "Contributed to"],
    "dealt with": ["Addressed", "Managed", "Resolved", "Triaged"],
}

STRONG_ACTION_VERBS_BY_CATEGORY: dict[str, list[str]] = {
    "Engineering": ["Architected", "Built", "Engineered", "Implemented", "Optimized", "Automated", "Refactored", "Deployed"],
    "Leadership": ["Led", "Mentored", "Directed", "Coordinated", "Guided", "Facilitated", "Championed"],
    "Analysis": ["Analyzed", "Evaluated", "Investigated", "Measured", "Diagnosed", "Audited", "Modeled"],
    "Delivery": ["Delivered", "Launched", "Shipped", "Streamlined", "Standardized", "Integrated", "Migrated"],
    "Collaboration": ["Collaborated", "Partnered", "Aligned", "Presented", "Documented", "Reviewed"],
}


def normalize_text(text: str) -> str:
    """Lowercase and normalize whitespace while preserving tech tokens like C++, C#, Node.js."""
    lowered = text.lower()
    lowered = lowered.replace("\u2013", "-").replace("\u2014", "-").replace("\u2022", " ")
    lowered = re.sub(r"[\r\t]+", " ", lowered)
    lowered = re.sub(r"\s+", " ", lowered)
    return lowered.strip()


def _term_in_text(term: str, normalized_text: str) -> bool:
    """Case-insensitive boundary-aware check supporting symbols like C++, C#, CI/CD, .NET."""
    pattern = r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])"
    return re.search(pattern, normalized_text) is not None


def extract_known_skills(text: str) -> list[str]:
    """Extract recognized technical/domain skills cleanly without duplicates."""
    norm = normalize_text(text)
    found: list[str] = []
    seen: set[str] = set()
    # Sort longest first so "react testing library" is checked alongside "react"
    for skill in sorted(KNOWN_SKILLS, key=len, reverse=True):
        if skill in seen:
            continue
        if _term_in_text(skill, norm):
            # Avoid matching plain single-letter "r" unless written clearly like "r," / "r/" / "language r"
            if skill == "r" and not re.search(r"\b(r programming|language r|r/python|r,\s*python|python,\s*r)\b", norm):
                continue
            # Canonicalize common aliases lightly without losing original meaning
            canonical = {
                "nodejs": "node.js",
                "nextjs": "next.js",
                "postgres": "postgresql",
                "tailwindcss": "tailwind css",
                "restful apis": "rest api",
            }.get(skill, skill)
            if canonical not in seen:
                seen.add(canonical)
                found.append(canonical)
    return sorted(found)


def extract_keywords(job_description: str, max_keywords: int = 30) -> list[str]:
    """Extract unique, high-signal keywords from a job description."""
    norm = normalize_text(job_description)
    keywords: list[str] = []
    seen: set[str] = set()

    # 1. Include all recognized skills first
    for skill in extract_known_skills(job_description):
        if skill not in seen:
            seen.add(skill)
            keywords.append(skill)

    # 2. Add frequent meaningful single words from the JD that aren't stop words
    tokens = re.findall(r"\b[a-z][a-z0-9+#./-]{2,}\b", norm)
    counts = Counter(
        t.strip(".,;:/-")
        for t in tokens
        if t.strip(".,;:/-") not in STOP_WORDS and len(t.strip(".,;:/-")) >= 3
    )

    for word, freq in counts.most_common(40):
        if len(keywords) >= max_keywords:
            break
        if word in STOP_WORDS or word in seen or word.isdigit():
            continue
        # Only add general words that appear at least twice, or if we have very few skills
        if freq >= 2 or len(keywords) < 8:
            seen.add(word)
            keywords.append(word)

    return keywords[:max_keywords]


def check_weak_verbs(text: str) -> list[str]:
    """Identify passive or weak phrasing in resume text."""
    norm = normalize_text(text)
    found: list[str] = []
    for weak in WEAK_ACTION_VERBS:
        if _term_in_text(weak, norm):
            found.append(weak)
    return found


def build_action_verb_suggestions(text: str) -> list[str]:
    weak_found = check_weak_verbs(text)
    suggestions: list[str] = []
    for weak in weak_found:
        replacements = ", ".join(WEAK_ACTION_VERBS[weak][:3])
        suggestions.append(f'Consider replacing "{weak}" with stronger verbs like: {replacements}.')
    return suggestions


def _check_sections(resume_text: str) -> list[SectionCheck]:
    norm = normalize_text(resume_text)
    email_present = bool(re.search(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", norm))
    phone_present = bool(re.search(r"(\+?\d[\d\s().-]{7,}\d)", norm))
    summary_present = any(k in norm for k in ("summary", "objective", "profile"))
    exp_present = any(k in norm for k in ("experience", "employment", "work history"))
    edu_present = any(k in norm for k in ("education", "university", "college", "bachelor", "master", "b.sc", "b.tech"))
    skills_present = any(k in norm for k in ("skills", "technologies", "technical stack", "proficiencies"))
    projects_present = any(k in norm for k in ("projects", "portfolio"))

    return [
        SectionCheck(
            section="Contact Email",
            present=email_present,
            note="Email address detected." if email_present else "Add a valid email address so recruiters can reach you.",
        ),
        SectionCheck(
            section="Phone Number",
            present=phone_present,
            note="Phone number detected." if phone_present else "Consider adding a phone number.",
        ),
        SectionCheck(
            section="Professional Summary",
            present=summary_present,
            note="Summary section detected." if summary_present else "Add a concise 2-3 sentence summary tailored to your genuine experience.",
        ),
        SectionCheck(
            section="Work Experience",
            present=exp_present,
            note="Experience section detected." if exp_present else "Add work experience, internships, or relevant roles.",
        ),
        SectionCheck(
            section="Education",
            present=edu_present,
            note="Education section detected." if edu_present else "Include your education or coursework history.",
        ),
        SectionCheck(
            section="Skills",
            present=skills_present,
            note="Skills section detected." if skills_present else "Add a clear Skills section listing technologies you genuinely know.",
        ),
        SectionCheck(
            section="Projects",
            present=projects_present,
            note="Projects section detected." if projects_present else "Adding real projects helps demonstrate applied skills.",
        ),
    ]


def _check_formatting(resume_text: str) -> list[str]:
    issues: list[str] = []
    word_count = len(resume_text.split())
    if word_count < 80:
        issues.append("Resume content is very brief (under 80 words). Add more detail about your real work and skills.")
    elif word_count > 1200:
        issues.append("Resume content exceeds 1,200 words. Consider trimming older or less relevant bullets for readability.")

    if "\t\t" in resume_text or "  |  |" in resume_text:
        issues.append("Multiple consecutive tabs or separators detected; keep layout simple and linear for ATS parsing.")

    if re.search(r"[^\x00-\x7F]{3,}", resume_text):
        issues.append("Unusual non-ASCII symbols detected. Prefer plain text bullets (-) and standard punctuation.")

    long_lines = [line for line in resume_text.splitlines() if len(line.strip()) > 320]
    if long_lines:
        issues.append("Some paragraphs are very long. Break responsibilities into concise bullet points.")

    if not re.search(r"[•\-*]\s+\w+", resume_text) and "\n" in resume_text.strip():
        issues.append("Use consistent bullet points for experience and project highlights to improve scannability.")

    return issues


def analyze_resume_ats(resume_text: str, job_description: str) -> ATSAnalyzeResponse:
    """Run deterministic ATS readiness analysis on resume text vs a job description."""
    norm_resume = normalize_text(resume_text)
    jd_keywords = extract_keywords(job_description, max_keywords=30)

    matched: list[str] = []
    missing: list[str] = []

    for kw in jd_keywords:
        if _term_in_text(kw, norm_resume):
            matched.append(kw)
        else:
            missing.append(kw)

    total = len(jd_keywords)
    keyword_score = round((len(matched) / total) * 100, 1) if total > 0 else 0.0

    section_checks = _check_sections(resume_text)
    section_score = round(
        (sum(1 for c in section_checks if c.present) / len(section_checks)) * 100, 1
    )

    formatting_issues = _check_formatting(resume_text)
    action_verb_suggestions = build_action_verb_suggestions(resume_text)

    recommendations: list[str] = []
    if missing:
        sample = ", ".join(missing[:6])
        recommendations.append(
            f"The job description mentions these terms not found in your resume: {sample}. "
            "Only include them if you genuinely have experience with them."
        )
    elif total > 0:
        recommendations.append("All extracted keywords from the job description appear in your resume text.")

    for check in section_checks:
        if not check.present:
            recommendations.append(f"Missing section ({check.section}): {check.note}")

    if action_verb_suggestions:
        recommendations.append(
            "Strengthen passive phrases in your bullet points using active, accurate verbs describing your real contributions."
        )

    if formatting_issues:
        recommendations.append("Review the formatting checks to ensure your resume stays clean and easy to parse.")

    return ATSAnalyzeResponse(
        keyword_score=keyword_score,
        matched_keywords=matched,
        missing_keywords=missing,
        total_keywords_considered=total,
        section_score=section_score,
        section_checks=section_checks,
        formatting_issues=formatting_issues,
        action_verb_suggestions=action_verb_suggestions,
        recommendations=recommendations,
        disclaimer=ATS_DISCLAIMER,
    )
