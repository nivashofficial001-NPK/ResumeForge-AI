# ResumeForge AI — Testing Guide

## Backend Tests (Pytest)

Run from `backend/`:

```powershell
.\.venv\Scripts\pytest.exe -v
```

### Coverage Areas
- `tests/test_database.py` — UUID primary keys, ORM relationships, and SQLite foreign-key `ON DELETE CASCADE`.
- `tests/test_resumes_api.py` — Health check, full CRUD lifecycle (create, list, get, partial update, duplicate, delete), 422 validation errors, 404 handling, settings update, JSON export, and full data wipe.
- `tests/test_ats_service.py` — Case-insensitive keyword matching, duplicate prevention, exact coverage math, section checks, weak action verb detection, disclaimer text, and API validation.
- `tests/test_job_matcher.py` — Separation of required vs preferred skills (both multi-line headings and inline `Required: ... Preferred: ...`), experience & education extraction, and saved job persistence.
- `tests/test_pdf_service.py` — ReportLab PDF generation for all 3 templates (`modern`, `classic`, `minimal`), text extraction verification using `pypdf`, and download HTTP headers.
- `tests/test_ai_service.py` — Gemini API key masking, missing-key status handling, graceful deterministic fallback on improvement requests, and action verb reporting endpoint.

## Frontend Tests (Vitest + React Testing Library)

Run from `frontend/`:

```powershell
npm.cmd test
npm.cmd run build
```

### Coverage Areas
- `src/__tests__/validation.test.ts` — Zod form validation (valid resume, blank title, invalid email, invalid URL, blank optionals).
- `src/__tests__/ResumePreview.test.tsx` — Live A4 preview rendering and template switching across Modern Professional, Classic ATS, and Minimal Clean.
- `src/__tests__/AtsAnalyzerPage.test.tsx` — ATS result rendering (scores, matched/missing keywords) and API error state display.
- `src/__tests__/DashboardPage.test.tsx` — Dashboard metric/resume rendering and API error state with retry button.

## Notes
- Backend tests run against an isolated in-memory SQLite database with foreign keys enabled so your local `backend/data/resumeforge.db` is never touched.
- Frontend tests mock Axios API modules so they execute deterministically without requiring a running server.
