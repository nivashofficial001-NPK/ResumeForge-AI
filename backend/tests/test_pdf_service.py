"""Tests for ReportLab PDF generation and text extraction across all 3 templates."""

import pytest

from app.services.pdf_service import extract_pdf_text, generate_resume_pdf
from app.services.resume_service import create_resume
from app.schemas.resume import ResumeCreate


@pytest.mark.parametrize("template", ["modern", "classic", "minimal"])
def test_pdf_generation_and_text_extraction(test_session, sample_resume_payload, template):
    payload = dict(sample_resume_payload)
    payload["template"] = template
    resume = create_resume(test_session, ResumeCreate(**payload))

    pdf_bytes = generate_resume_pdf(resume)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000

    extracted = extract_pdf_text(pdf_bytes)
    assert "Aarav Sharma" in extracted
    assert "EXPERIENCE" in extracted.upper()
    assert "EDUCATION" in extracted.upper()
    assert "SKILLS" in extracted.upper()
    assert "FastAPI" in extracted
    assert "PROJECTS" in extracted.upper()


def test_pdf_download_endpoint_headers(client, sample_resume_payload):
    created = client.post("/api/resumes", json=sample_resume_payload).json()
    resp = client.get(f"/api/resumes/{created['id']}/pdf?template=classic")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert "attachment;" in resp.headers["content-disposition"]
    assert resp.headers["content-disposition"].endswith('classic.pdf"')
    assert resp.content.startswith(b"%PDF")
