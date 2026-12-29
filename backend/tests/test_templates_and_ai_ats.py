"""Tests for custom resume template upload, format parsing, custom PDF export, and AI ATS checker."""

import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import RGBColor

from app.services.pdf_service import extract_pdf_text


def test_upload_txt_template_and_build_resume_pdf(client):
    sample_txt = (
        "Jordan Rivera\n"
        "jordan.rivera@example.com | +1 555-010-2020\n"
        "https://linkedin.com/in/jordanrivera\n\n"
        "CORE COMPETENCIES\n"
        "Python, FastAPI, SQL\n\n"
        "WORK EXPERIENCE\n"
        "Backend Engineer - Example Co\n\n"
        "ACADEMIC BACKGROUND\n"
        "B.Sc Computer Science\n"
    ).encode("utf-8")

    upload_resp = client.post(
        "/api/templates/upload",
        files={"file": ("my_format.txt", sample_txt, "text/plain")},
        data={"name": "Skills-First Format"},
    )
    assert upload_resp.status_code == 201
    tpl = upload_resp.json()["template"]
    assert tpl["name"] == "Skills-First Format"
    assert tpl["section_order"][0] == "skills"
    assert tpl["section_order"][1] == "experience"
    assert tpl["section_order"][2] == "education"
    assert tpl["section_labels"]["skills"] == "CORE COMPETENCIES"
    assert tpl["template_key"].startswith("custom:")

    # Customize accent color
    upd = client.put(
        f"/api/templates/{tpl['id']}",
        json={"accent_color": "#0f766e", "header_alignment": "center"},
    )
    assert upd.status_code == 200
    assert upd.json()["accent_color"] == "#0f766e"
    assert upd.json()["header_alignment"] == "center"

    # Create resume from uploaded template with factual prefill
    create_resp = client.post(
        f"/api/templates/{tpl['id']}/create-resume",
        json={"title": "Jordan Custom Resume", "prefill_from_upload": True},
    )
    assert create_resp.status_code == 201
    resume = create_resp.json()
    assert resume["template"] == tpl["template_key"]
    assert resume["email"] == "jordan.rivera@example.com"
    assert resume["full_name"] == "Jordan Rivera"

    # Add a skill and experience so both headings appear in the generated PDF
    client.put(
        f"/api/resumes/{resume['id']}",
        json={
            "skills": [{"skill_name": "Python", "category": "Languages"}],
            "experience": [
                {
                    "company": "Example Co",
                    "role": "Backend Engineer",
                    "start_date": "2023",
                    "end_date": "Present",
                    "description": "- Built FastAPI services",
                }
            ],
        },
    )

    pdf_resp = client.get(f"/api/resumes/{resume['id']}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")
    extracted = extract_pdf_text(pdf_resp.content).upper()
    assert "CORE COMPETENCIES" in extracted
    assert "WORK EXPERIENCE" in extracted
    # Skills section must appear BEFORE Work Experience in the exported PDF
    assert extracted.index("CORE COMPETENCIES") < extracted.index("WORK EXPERIENCE")

    # Delete custom template
    del_resp = client.delete(f"/api/templates/{tpl['id']}")
    assert del_resp.status_code == 200


def test_upload_docx_template_extracts_style_and_headings(client):
    doc = Document()
    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_name = p_name.add_run("Taylor Brooks")
    r_name.font.name = "Georgia"
    r_name.font.color.rgb = RGBColor(0x0E, 0x74, 0x90)

    doc.add_paragraph("PROFESSIONAL SUMMARY")
    doc.add_paragraph("Developer focused on Python.")
    doc.add_paragraph("EXPERIENCE")
    doc.add_paragraph("EDUCATION")

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    resp = client.post(
        "/api/templates/upload",
        files={
            "file": (
                "classic_serif.docx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert resp.status_code == 201
    tpl = resp.json()["template"]
    assert tpl["source_type"] == "docx"
    assert tpl["header_alignment"] == "center"
    assert tpl["font_family"] == "serif"
    assert tpl["accent_color"] == "#0e7490"
    assert "summary" in tpl["section_order"][:3]


def test_upload_rejects_unsupported_extension(client):
    resp = client.post(
        "/api/templates/upload",
        files={"file": ("script.exe", b"binary", "application/octet-stream")},
    )
    assert resp.status_code == 400


def test_optimize_resume_fallback(client, sample_resume_payload):
    created = client.post("/api/resumes", json=sample_resume_payload).json()
    opt_resp = client.post(
        "/api/ai/optimize-resume",
        json={"resume_id": created["id"], "job_description": "Python backend engineer"},
    )
    assert opt_resp.status_code == 200
    opt = opt_resp.json()
    assert opt["improved_summary"]
    assert opt["used_fallback"] is True


def test_ai_chat_endpoint_with_resume_context(client, sample_resume_payload):
    created = client.post("/api/resumes", json=sample_resume_payload).json()
    resp = client.post(
        "/api/ai/chat",
        json={
            "resume_id": created["id"],
            "messages": [{"role": "user", "content": "Review my resume"}],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["reply"]
    assert data["resume_title"] == sample_resume_payload["title"]
    assert data["used_fallback"] is True  # isolated test env has no API key
