"""ATS-readable A4 PDF generator using ReportLab with 3 distinct templates."""

import html
import io
from collections import defaultdict

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.db.models import CustomTemplate, Resume
from app.schemas.template import DEFAULT_SECTION_LABELS, DEFAULT_SECTION_ORDER
from app.services.template_parser import to_custom_template_out


def _esc(text: str) -> str:
    return html.escape(text.strip())


def _safe_link(url: str, label: str, color: str = "#1d4ed8") -> str:
    clean = url.strip()
    if not clean or not (clean.startswith("http://") or clean.startswith("https://")):
        return _esc(label)
    return f'<a href="{html.escape(clean, quote=True)}" color="{color}">{_esc(label)}</a>'


def _bullet_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        cleaned = raw.strip().lstrip("•-*").strip()
        if cleaned:
            lines.append(cleaned)
    return lines


def _grouped_skills(resume: Resume) -> list[tuple[str, list[str]]]:
    groups: dict[str, list[str]] = defaultdict(list)
    for skill in resume.skills:
        name = skill.skill_name.strip()
        if name:
            cat = skill.category.strip() or "Technical"
            groups[cat].append(name)
    return list(groups.items())


def _build_template_styles(template: str) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()

    if template == "classic":
        return {
            "name": ParagraphStyle(
                "ClassicName",
                parent=base["Normal"],
                fontName="Times-Bold",
                fontSize=20,
                leading=24,
                textColor=colors.HexColor("#111827"),
                alignment=TA_CENTER,
                spaceAfter=3,
            ),
            "contact": ParagraphStyle(
                "ClassicContact",
                parent=base["Normal"],
                fontName="Times-Roman",
                fontSize=9.5,
                leading=13,
                textColor=colors.HexColor("#374151"),
                alignment=TA_CENTER,
                spaceAfter=8,
            ),
            "heading": ParagraphStyle(
                "ClassicHeading",
                parent=base["Normal"],
                fontName="Times-Bold",
                fontSize=11,
                leading=14,
                textColor=colors.HexColor("#111827"),
                spaceBefore=10,
                spaceAfter=2,
            ),
            "body": ParagraphStyle(
                "ClassicBody",
                parent=base["Normal"],
                fontName="Times-Roman",
                fontSize=9.8,
                leading=13.5,
                textColor=colors.HexColor("#1f2937"),
                alignment=TA_LEFT,
            ),
            "item_title": ParagraphStyle(
                "ClassicItemTitle",
                parent=base["Normal"],
                fontName="Times-Bold",
                fontSize=10.2,
                leading=13,
                textColor=colors.HexColor("#111827"),
            ),
            "item_meta": ParagraphStyle(
                "ClassicItemMeta",
                parent=base["Normal"],
                fontName="Times-Italic",
                fontSize=9.3,
                leading=12.5,
                textColor=colors.HexColor("#4b5563"),
            ),
            "bullet": ParagraphStyle(
                "ClassicBullet",
                parent=base["Normal"],
                fontName="Times-Roman",
                fontSize=9.5,
                leading=13,
                leftIndent=12,
                firstLineIndent=-7,
                textColor=colors.HexColor("#1f2937"),
                spaceAfter=1.5,
            ),
        }

    if template == "minimal":
        return {
            "name": ParagraphStyle(
                "MinimalName",
                parent=base["Normal"],
                fontName="Helvetica-Bold",
                fontSize=19,
                leading=23,
                textColor=colors.HexColor("#0f172a"),
                spaceAfter=3,
            ),
            "contact": ParagraphStyle(
                "MinimalContact",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=8.8,
                leading=12.5,
                textColor=colors.HexColor("#475569"),
                spaceAfter=8,
            ),
            "heading": ParagraphStyle(
                "MinimalHeading",
                parent=base["Normal"],
                fontName="Helvetica-Bold",
                fontSize=9.5,
                leading=12,
                textColor=colors.HexColor("#334155"),
                spaceBefore=11,
                spaceAfter=3,
            ),
            "body": ParagraphStyle(
                "MinimalBody",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=9.2,
                leading=13,
                textColor=colors.HexColor("#1e293b"),
            ),
            "item_title": ParagraphStyle(
                "MinimalItemTitle",
                parent=base["Normal"],
                fontName="Helvetica-Bold",
                fontSize=9.6,
                leading=12.5,
                textColor=colors.HexColor("#0f172a"),
            ),
            "item_meta": ParagraphStyle(
                "MinimalItemMeta",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=8.7,
                leading=12,
                textColor=colors.HexColor("#64748b"),
            ),
            "bullet": ParagraphStyle(
                "MinimalBullet",
                parent=base["Normal"],
                fontName="Helvetica",
                fontSize=9.1,
                leading=12.8,
                leftIndent=11,
                firstLineIndent=-6,
                textColor=colors.HexColor("#1e293b"),
                spaceAfter=1.5,
            ),
        }

    # Default: "modern" (Modern Professional)
    return {
        "name": ParagraphStyle(
            "ModernName",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=21,
            leading=25,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=3,
        ),
        "contact": ParagraphStyle(
            "ModernContact",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155"),
            spaceAfter=6,
        ),
        "heading": ParagraphStyle(
            "ModernHeading",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13.5,
            textColor=colors.HexColor("#1d4ed8"),
            spaceBefore=11,
            spaceAfter=2,
        ),
        "body": ParagraphStyle(
            "ModernBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.4,
            leading=13.3,
            textColor=colors.HexColor("#1e293b"),
        ),
        "item_title": ParagraphStyle(
            "ModernItemTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.9,
            leading=13,
            textColor=colors.HexColor("#0f172a"),
        ),
        "item_meta": ParagraphStyle(
            "ModernItemMeta",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.9,
            leading=12,
            textColor=colors.HexColor("#475569"),
        ),
        "bullet": ParagraphStyle(
            "ModernBullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=13,
            leftIndent=12,
            firstLineIndent=-7,
            textColor=colors.HexColor("#1e293b"),
            spaceAfter=1.8,
        ),
    }


def _section_divider(template: str) -> HRFlowable:
    if template == "modern":
        return HRFlowable(width="100%", thickness=1.0, color=colors.HexColor("#2563eb"), spaceAfter=5)
    if template == "classic":
        return HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#111827"), spaceAfter=4)
    return HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceAfter=5)


def _row_with_right_date(left_markup: str, right_text: str, styles: dict[str, ParagraphStyle], width: float) -> Table:
    tbl = Table(
        [
            [
                Paragraph(left_markup, styles["item_title"]),
                Paragraph(
                    _esc(right_text),
                    ParagraphStyle(
                        "RightDate",
                        parent=styles["item_meta"],
                        alignment=2,  # TA_RIGHT
                    ),
                ),
            ]
        ],
        colWidths=[width * 0.72, width * 0.28],
    )
    tbl.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]
        )
    )
    return tbl


def generate_resume_pdf(
    resume: Resume,
    template_override: str | None = None,
    custom_template: CustomTemplate | None = None,
) -> bytes:
    """Render a saved Resume ORM object to ATS-readable A4 PDF bytes.

    Supports both built-in templates ('modern', 'classic', 'minimal') and
    user-uploaded CustomTemplate format definitions.
    """
    template = (template_override or resume.template or "modern").lower()

    section_order = list(DEFAULT_SECTION_ORDER)
    section_labels = dict(DEFAULT_SECTION_LABELS)
    accent = "#1d4ed8"
    divider_hex = "#2563eb"
    header_bar_hex = "#0f172a"

    if custom_template is not None:
        meta = to_custom_template_out(custom_template)
        section_order = meta.section_order or list(DEFAULT_SECTION_ORDER)
        section_labels = {**DEFAULT_SECTION_LABELS, **(meta.section_labels or {})}
        accent = meta.accent_color or "#1d4ed8"
        divider_hex = accent
        header_bar_hex = accent
        styles = _build_template_styles("classic" if meta.font_family == "serif" else "modern")
        styles["heading"].textColor = colors.HexColor(accent)
        styles["name"].alignment = TA_CENTER if meta.header_alignment == "center" else TA_LEFT
        styles["contact"].alignment = TA_CENTER if meta.header_alignment == "center" else TA_LEFT
        template = "custom"
    else:
        if template not in {"modern", "classic", "minimal"}:
            template = "modern"
        styles = _build_template_styles(template)
        accent = "#1d4ed8" if template == "modern" else "#334155"
        divider_hex = (
            "#2563eb" if template == "modern" else ("#111827" if template == "classic" else "#cbd5e1")
        )
        header_bar_hex = "#0f172a" if template == "modern" else "#94a3b8"
        if template == "classic":
            section_labels["summary"] = "SUMMARY"

    buffer = io.BytesIO()
    margin = 16 * mm
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=resume.title or resume.full_name or "Resume",
        author=resume.full_name or "ResumeForge AI",
        subject="ATS-Readable Resume",
    )
    content_width = A4[0] - (2 * margin)

    story: list = []

    # Header
    display_name = resume.full_name.strip() or resume.title.strip() or "Your Name"

    contact_parts: list[str] = []
    link_color = "#bfdbfe" if template == "modern" else accent
    if resume.email.strip():
        contact_parts.append(
            f'<a href="mailto:{html.escape(resume.email.strip(), quote=True)}" color="{link_color}">'
            f"{_esc(resume.email)}</a>"
        )
    if resume.phone.strip():
        contact_parts.append(_esc(resume.phone))
    if resume.location.strip():
        contact_parts.append(_esc(resume.location))
    if resume.linkedin.strip():
        contact_parts.append(_safe_link(resume.linkedin, "LinkedIn", link_color))
    if resume.github.strip():
        contact_parts.append(_safe_link(resume.github, "GitHub", link_color))

    if template == "modern":
        # Distinct deep navy header banner matching ModernProfessional.tsx
        banner_rows = [
            [
                Paragraph(
                    _esc(display_name),
                    ParagraphStyle(
                        "BannerName",
                        parent=styles["name"],
                        textColor=colors.white,
                        fontSize=21,
                        leading=25,
                        spaceAfter=4,
                    ),
                )
            ]
        ]
        if contact_parts:
            banner_rows.append(
                [
                    Paragraph(
                        "   |   ".join(contact_parts),
                        ParagraphStyle(
                            "BannerContact",
                            parent=styles["contact"],
                            textColor=colors.HexColor("#dbeafe"),
                            fontSize=8.6,
                            leading=12,
                            spaceAfter=0,
                        ),
                    )
                ]
            )
        banner = Table(banner_rows, colWidths=[content_width])
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0b162c")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 16),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                    ("TOPPADDING", (0, 0), (0, 0), 16),
                    ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
                    ("LINEBELOW", (0, -1), (-1, -1), 3.0, colors.HexColor("#2563eb")),
                ]
            )
        )
        story.append(banner)
        story.append(Spacer(1, 8))
    elif template == "classic":
        # Centered formal serif header with double horizontal rule (ASCII-safe separator for ATS)
        story.append(Paragraph(_esc(display_name), styles["name"]))
        if contact_parts:
            story.append(Paragraph("   |   ".join(contact_parts), styles["contact"]))
        story.append(HRFlowable(width="100%", thickness=1.4, color=colors.HexColor("#111827"), spaceAfter=1.5))
        story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#111827"), spaceAfter=6))
    elif template == "minimal":
        # Split minimalist left-name / right-contact header
        left_p = Paragraph(
            f"{_esc(display_name)}"
            + (f'<br/><font size="8.2" color="#94a3b8">{_esc(resume.location)}</font>' if resume.location.strip() else ""),
            ParagraphStyle("MinName", parent=styles["name"], fontSize=18.5, leading=22, spaceAfter=0),
        )
        right_lines = [x for x in [resume.email.strip(), resume.phone.strip(), resume.linkedin.strip(), resume.github.strip()] if x]
        right_p = Paragraph(
            "<br/>".join(_esc(x) for x in right_lines),
            ParagraphStyle("MinContact", parent=styles["contact"], fontSize=8.0, leading=11.5, alignment=2, spaceAfter=0),
        )
        hdr = Table([[left_p, right_p]], colWidths=[content_width * 0.56, content_width * 0.44])
        hdr.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.7, colors.HexColor("#cbd5e1")),
                ]
            )
        )
        story.append(hdr)
        story.append(Spacer(1, 8))
    else:
        story.append(Paragraph(_esc(display_name), styles["name"]))
        if contact_parts:
            story.append(Paragraph("  |  ".join(contact_parts), styles["contact"]))
        story.append(
            HRFlowable(
                width="100%",
                thickness=1.8,
                color=colors.HexColor(header_bar_hex),
                spaceAfter=4,
            )
        )

    def _divider() -> HRFlowable:
        return HRFlowable(
            width="100%",
            thickness=0.9 if template in {"modern", "custom"} else (0.8 if template == "classic" else 0.5),
            color=colors.HexColor(divider_hex),
            spaceAfter=5,
        )

    def _heading(key: str) -> Paragraph:
        label = (section_labels.get(key) or DEFAULT_SECTION_LABELS.get(key) or key).upper()
        return Paragraph(_esc(label), styles["heading"])

    def _render_section(key: str) -> None:
        if key == "summary" and resume.summary.strip():
            story.append(_heading("summary"))
            story.append(_divider())
            story.append(Paragraph(_esc(resume.summary).replace("\n", "<br/>"), styles["body"]))
        elif key == "experience":
            experiences = [e for e in resume.experience if e.role.strip() or e.company.strip() or e.description.strip()]
            if not experiences:
                return
            story.append(_heading("experience"))
            story.append(_divider())
            for idx, exp in enumerate(experiences):
                block: list = []
                title_parts = [p for p in [exp.role.strip(), exp.company.strip()] if p]
                left_text = _esc(" — ".join(title_parts) if title_parts else "Role")
                date_range = " - ".join(p for p in [exp.start_date.strip(), exp.end_date.strip()] if p)
                block.append(_row_with_right_date(left_text, date_range, styles, content_width))
                for line in _bullet_lines(exp.description):
                    block.append(Paragraph(f"- {_esc(line)}", styles["bullet"]))
                if idx < len(experiences) - 1:
                    block.append(Spacer(1, 5))
                story.append(KeepTogether(block))
        elif key == "projects":
            projects = [p for p in resume.projects if p.project_name.strip() or p.description.strip()]
            if not projects:
                return
            story.append(_heading("projects"))
            story.append(_divider())
            for idx, proj in enumerate(projects):
                block = []
                name_markup = _esc(proj.project_name.strip() or "Project")
                if proj.project_url.strip():
                    name_markup = f"{name_markup}  ({_safe_link(proj.project_url, 'Link', accent)})"
                tech = proj.technologies.strip()
                block.append(_row_with_right_date(name_markup, "", styles, content_width))
                if tech:
                    block.append(Paragraph(f"Technologies: {_esc(tech)}", styles["item_meta"]))
                for line in _bullet_lines(proj.description):
                    block.append(Paragraph(f"- {_esc(line)}", styles["bullet"]))
                if idx < len(projects) - 1:
                    block.append(Spacer(1, 4))
                story.append(KeepTogether(block))
        elif key == "skills":
            grouped = _grouped_skills(resume)
            if not grouped:
                return
            story.append(_heading("skills"))
            story.append(_divider())
            for cat, items in grouped:
                story.append(
                    Paragraph(
                        f"<b>{_esc(cat)}:</b> {_esc(', '.join(items))}",
                        ParagraphStyle("SkillRow", parent=styles["body"], spaceAfter=2),
                    )
                )
        elif key == "education":
            education = [e for e in resume.education if e.institution.strip() or e.degree.strip()]
            if not education:
                return
            story.append(_heading("education"))
            story.append(_divider())
            for idx, edu in enumerate(education):
                block = []
                degree_line = " in ".join(p for p in [edu.degree.strip(), edu.field.strip()] if p)
                date_range = " - ".join(p for p in [edu.start_date.strip(), edu.end_date.strip()] if p)
                block.append(_row_with_right_date(_esc(edu.institution.strip() or "Institution"), date_range, styles, content_width))
                if degree_line:
                    block.append(Paragraph(_esc(degree_line), styles["item_meta"]))
                if edu.description.strip():
                    block.append(Paragraph(_esc(edu.description).replace("\n", "<br/>"), styles["body"]))
                if idx < len(education) - 1:
                    block.append(Spacer(1, 4))
                story.append(KeepTogether(block))
        elif key == "certifications":
            certs = [c for c in resume.certifications if c.name.strip()]
            if not certs:
                return
            story.append(_heading("certifications"))
            story.append(_divider())
            for cert in certs:
                cert_title = _esc(cert.name.strip())
                if cert.credential_url.strip():
                    cert_title = f"{cert_title} ({_safe_link(cert.credential_url, 'Credential', accent)})"
                meta = " - ".join(p for p in [cert.issuer.strip(), cert.issue_date.strip()] if p)
                line = f"{cert_title} — {_esc(meta)}" if meta else cert_title
                story.append(Paragraph(f"- {line}", styles["bullet"]))
        elif key == "languages":
            langs = [l for l in resume.languages if l.language_name.strip()]
            if not langs:
                return
            story.append(_heading("languages"))
            story.append(_divider())
            lang_str = ", ".join(
                f"{l.language_name.strip()} ({l.proficiency.strip()})" if l.proficiency.strip() else l.language_name.strip()
                for l in langs
            )
            story.append(Paragraph(_esc(lang_str), styles["body"]))

    for section_key in section_order:
        _render_section(section_key)

    doc.build(story)
    return buffer.getvalue()


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract readable text from generated PDF bytes for verification."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    chunks = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(chunks).strip()
