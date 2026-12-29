"""Safe parser for user-uploaded resume/template files (.pdf, .docx, .txt, .md).

Extracts structural format cues (section ordering, heading labels, font style,
header alignment, accent color) and optional factual contact details for draft creation.
"""

import io
import json
import logging
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pypdf import PdfReader

from app.db.models import CustomTemplate
from app.schemas.template import (
    DEFAULT_SECTION_LABELS,
    DEFAULT_SECTION_ORDER,
    CustomTemplateOut,
)

logger = logging.getLogger(__name__)

MAX_TEMPLATE_BYTES = 5 * 1024 * 1024  # 5 MB strict cap
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

# Maps canonical section keys to common resume heading aliases
SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("summary", re.compile(r"(?i)^(professional\s+summary|executive\s+summary|career\s+summary|personal\s+summary|summary|personal\s+profile|profile|about\s+me|objective|career\s+objective|overview|bio)$")),
    ("experience", re.compile(r"(?i)^(work\s+experience|professional\s+experience|relevant\s+experience|experience|employment(\s+history)?|career\s+history|work\s+history|internships?|positions?\s+held)$")),
    ("projects", re.compile(r"(?i)^(projects|key\s+projects|personal\s+projects|selected\s+projects|academic\s+projects|technical\s+projects|portfolio)$")),
    ("skills", re.compile(r"(?i)^(technical\s+skills|core\s+skills|key\s+skills|skills|core\s+competencies|competencies|technologies|tech\s+stack|skills\s*&\s*tools|expertise|areas?\s+of\s+expertise|proficiencies|tools?\s*&\s*technologies)$")),
    ("education", re.compile(r"(?i)^(education|academic\s+background|academic\s+history|educational\s+background|qualifications|academics|training(\s*&\s*education)?)$")),
    ("certifications", re.compile(r"(?i)^(certifications?|licenses?\s*&\s*certifications?|certificates?|awards?\s*&\s*certifications?|courses?(\s*&\s*certifications?)?|credentials?)$")),
    ("languages", re.compile(r"(?i)^(languages?|spoken\s+languages?|language\s+proficiency)$")),
]


def _safe_filename(raw: str) -> str:
    name = Path(raw or "template.txt").name
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", name).strip("_")
    return (cleaned or "template.txt")[:180]


def _extract_pdf_accent_color(page) -> str:
    """Inspect non-grayscale RGB fill/stroke colors in a PDF page content stream."""
    try:
        contents = page.get_contents()
        if not contents:
            return "#1d4ed8"
        raw = contents.get_data().decode("latin-1", errors="ignore")
        matches = re.findall(r"\b(0?\.\d+|1(?:\.0+)?|0)\s+(0?\.\d+|1(?:\.0+)?|0)\s+(0?\.\d+|1(?:\.0+)?|0)\s+(?:rg|RG)\b", raw)
        counts: dict[str, int] = {}
        for r_s, g_s, b_s in matches:
            r = int(round(float(r_s) * 255))
            g = int(round(float(g_s) * 255))
            b = int(round(float(b_s) * 255))
            # Skip near-black, near-white, and pure neutral grays
            spread = max(r, g, b) - min(r, g, b)
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if spread < 18 or lum > 235 or lum < 22:
                continue
            hex_col = f"#{r:02x}{g:02x}{b:02x}"
            counts[hex_col] = counts.get(hex_col, 0) + 1
        if counts:
            return max(counts, key=counts.get)  # type: ignore[arg-type]
    except Exception:
        pass
    return "#1d4ed8"


def _extract_from_pdf(data: bytes) -> tuple[str, str, str, str]:
    reader = PdfReader(io.BytesIO(data))
    text_parts = [page.extract_text() or "" for page in reader.pages[:10]]
    text = "\n".join(text_parts).strip()

    header_alignment = "left"
    font_family = "sans"
    accent_color = "#1d4ed8"

    if reader.pages:
        first_page = reader.pages[0]
        accent_color = _extract_pdf_accent_color(first_page)

        # Inspect font family names in page resources
        try:
            fonts_ref = first_page.get("/Resources", {}).get("/Font", {})
            font_names: list[str] = []
            if hasattr(fonts_ref, "get_object"):
                fonts_dict = fonts_ref.get_object()
                for f_obj in fonts_dict.values():
                    fo = f_obj.get_object() if hasattr(f_obj, "get_object") else f_obj
                    bf = str(fo.get("/BaseFont", "")).lower()
                    if bf:
                        font_names.append(bf)
            serif_markers = ("times", "georgia", "garamond", "cambria", "palatino", "serif", "baskerville", "minion")
            if any(any(m in fn for m in serif_markers) for fn in font_names):
                font_family = "serif"
        except Exception:
            pass

        # Detect centered header using visitor_text X-position on the very first non-empty line
        try:
            page_width = float(first_page.mediabox.width)
            header_xs: list[float] = []

            def _visitor(txt: str, _cm, tm, _font_dict, _font_size):
                if txt and txt.strip() and len(header_xs) < 4:
                    x = float(tm[4])
                    if x > 0:
                        header_xs.append(x)

            first_page.extract_text(visitor_text=_visitor)
            if header_xs and page_width > 0:
                avg_x = sum(header_xs[:2]) / min(2, len(header_xs))
                if avg_x > page_width * 0.27:
                    header_alignment = "center"
        except Exception:
            pass

    return text, header_alignment, font_family, accent_color


def _extract_from_docx(data: bytes) -> tuple[str, str, str, str]:
    doc = Document(io.BytesIO(data))
    lines: list[str] = []
    header_alignment = "left"
    font_family = "sans"
    accent_color = "#1d4ed8"

    serif_names = {"georgia", "times new roman", "garamond", "cambria", "palatino", "serif"}

    non_empty_checked = 0
    for para in doc.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        lines.append(txt)

        if non_empty_checked < 3:
            if para.alignment == WD_ALIGN_PARAGRAPH.CENTER:
                header_alignment = "center"
            non_empty_checked += 1

        for run in para.runs:
            if run.font.name and any(s in run.font.name.lower() for s in serif_names):
                font_family = "serif"
            rgb = run.font.color.rgb if run.font.color else None
            if rgb is not None:
                hex_col = f"#{rgb}".lower()
                if hex_col not in {"#000000", "#111111", "#222222", "#333333", "#ffffff"}:
                    accent_color = hex_col

    return "\n".join(lines).strip(), header_alignment, font_family, accent_color


def _extract_from_text(data: bytes) -> tuple[str, str, str, str]:
    text = data.decode("utf-8", errors="ignore").strip()
    return text, "left", "sans", "#1d4ed8"


def extract_template_file(filename: str, data: bytes) -> dict:
    """Validate and extract text, section ordering, labels, and style cues from an upload."""
    if not data:
        raise ValueError("Uploaded file is empty.")
    if len(data) > MAX_TEMPLATE_BYTES:
        raise ValueError("Template file exceeds the 5 MB limit.")

    safe_name = _safe_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload a .pdf, .docx, .txt, or .md file.")

    if ext == ".pdf":
        raw_text, alignment, font_family, accent_color = _extract_from_pdf(data)
    elif ext == ".docx":
        raw_text, alignment, font_family, accent_color = _extract_from_docx(data)
    else:
        raw_text, alignment, font_family, accent_color = _extract_from_text(data)

    if not raw_text:
        raise ValueError(
            "Could not extract readable text from this file. Scanned image-only PDFs are not supported."
        )

    detected_headings: list[str] = []
    section_order: list[str] = []
    section_labels: dict[str, str] = dict(DEFAULT_SECTION_LABELS)

    for raw_line in raw_text.splitlines():
        candidate = raw_line.strip().strip("#:*_-• ")
        if not candidate or len(candidate) > 48:
            continue
        for key, pattern in SECTION_PATTERNS:
            if pattern.match(candidate):
                detected_headings.append(candidate)
                if key not in section_order:
                    section_order.append(key)
                    section_labels[key] = candidate
                break

    # Append any remaining canonical sections at the end so resumes never lose data
    for key in DEFAULT_SECTION_ORDER:
        if key not in section_order:
            section_order.append(key)

    return {
        "source_filename": safe_name,
        "source_type": ext.lstrip("."),
        "section_order": section_order,
        "section_labels": section_labels,
        "header_alignment": alignment,
        "font_family": font_family,
        "accent_color": accent_color,
        "detected_headings": detected_headings,
        "raw_preview_text": raw_text[:15000],
    }


def to_custom_template_out(row: CustomTemplate) -> CustomTemplateOut:
    try:
        order = json.loads(row.section_order_json) or list(DEFAULT_SECTION_ORDER)
    except json.JSONDecodeError:
        order = list(DEFAULT_SECTION_ORDER)
    try:
        labels = json.loads(row.section_labels_json) or dict(DEFAULT_SECTION_LABELS)
    except json.JSONDecodeError:
        labels = dict(DEFAULT_SECTION_LABELS)
    try:
        headings = json.loads(row.detected_headings_json) or []
    except json.JSONDecodeError:
        headings = []

    return CustomTemplateOut(
        id=row.id,
        template_key=f"custom:{row.id}",
        name=row.name,
        source_filename=row.source_filename,
        source_type=row.source_type,
        section_order=order,
        section_labels=labels,
        header_alignment="center" if row.header_alignment == "center" else "left",
        font_family="serif" if row.font_family == "serif" else "sans",
        accent_color=row.accent_color or "#1d4ed8",
        detected_headings=headings,
        raw_preview_text=row.raw_preview_text,
        created_at=row.created_at,
    )


def extract_basic_prefill(raw_text: str) -> dict:
    """Best-effort factual extraction of header contact info & summary from uploaded resume text.

    Never fabricates fields—leaves missing items blank for the user to complete.
    """
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", raw_text)
    phone_match = re.search(r"(\+?\d[\d\s().-]{7,18}\d)", raw_text)
    linkedin_match = re.search(r"(https?://(?:www\.)?linkedin\.com/[^\s,|]+)", raw_text, re.IGNORECASE)
    github_match = re.search(r"(https?://(?:www\.)?github\.com/[^\s,|]+)", raw_text, re.IGNORECASE)

    full_name = ""
    if lines:
        first = lines[0].strip("#* ")
        if 2 <= len(first) <= 60 and "@" not in first and not any(ch.isdigit() for ch in first):
            full_name = first

    # Pull raw text under SUMMARY heading if detected
    summary = ""
    in_summary = False
    summary_lines: list[str] = []
    for raw_line in raw_text.splitlines():
        cleaned = raw_line.strip().strip("#:*_-• ")
        if not cleaned:
            if in_summary and summary_lines:
                break
            continue
        matched_section = None
        for key, pattern in SECTION_PATTERNS:
            if pattern.match(cleaned):
                matched_section = key
                break
        if matched_section == "summary":
            in_summary = True
            continue
        if matched_section and in_summary:
            break
        if in_summary:
            summary_lines.append(cleaned)
    if summary_lines:
        summary = " ".join(summary_lines)[:1200]

    return {
        "full_name": full_name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "linkedin": linkedin_match.group(1) if linkedin_match else "",
        "github": github_match.group(1) if github_match else "",
        "summary": summary,
    }
