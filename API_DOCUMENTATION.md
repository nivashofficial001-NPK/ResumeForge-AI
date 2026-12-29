# ResumeForge AI — API Documentation

Base URL: `http://127.0.0.1:8000/api`  
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

All endpoints return JSON except PDF export (`application/pdf`). Validation errors return HTTP `422` with clean field messages (without echoing raw personal data).

## Health & Dashboard

### `GET /api/health`
Returns server status, app name, and version.

### `GET /api/dashboard`
Returns aggregate counts, up to 6 recent resumes, up to 10 recent activity log entries, and current Ollama AI availability.

## Resumes

### `GET /api/resumes`
Lists saved resumes ordered by `updated_at DESC` with `skills_count`, `experience_count`, and `completeness` (0–100).

### `POST /api/resumes`
Creates a new resume (`201 Created`). Accepts `title` (required), personal fields, `summary`, `template` (`modern` | `classic` | `minimal`), and optional arrays: `education`, `experience`, `skills`, `projects`, `certifications`, `languages`.

### `GET /api/resumes/{resume_id}`
Returns the full resume with all nested sections. Returns `404` if not found.

### `PUT /api/resumes/{resume_id}`
Updates provided top-level fields and replaces any child array explicitly sent in the payload. Omitted child arrays remain intact.

### `DELETE /api/resumes/{resume_id}`
Deletes the resume and cascades deletion to all child records and linked saved jobs.

### `POST /api/resumes/{resume_id}/duplicate`
Creates a deep copy titled `<Original Title> (Copy)` (`201 Created`).

### `GET /api/resumes/{resume_id}/pdf`
Optional query param: `template=modern|classic|minimal|custom:<uuid>`.  
Returns an A4 PDF download with `Content-Disposition: attachment; filename="<sanitized>_<template>.pdf"` and `X-Content-Type-Options: nosniff`.

## Uploaded Templates

### `GET /api/templates`
Lists all user-uploaded custom resume templates.

### `POST /api/templates/upload`
Multipart upload (`file`, optional `name`). Accepts `.pdf`, `.docx`, `.txt`, or `.md` (max 5 MB). Extracts section order, original heading labels, font family, header alignment, and accent color.

### `PUT /api/templates/{template_id}`
Updates template name, section order, heading labels, font family, header alignment, or accent color.

### `DELETE /api/templates/{template_id}`
Deletes an uploaded template.

### `POST /api/templates/{template_id}/create-resume`
Creates a new resume bound to the uploaded template format (`custom:<id>`), optionally prefilling detected contact info and summary.

## ATS Analyzer

### `POST /api/ats/analyze`
Request body:
```json
{
  "resume_id": "optional-uuid",
  "resume_text": "optional plain text if resume_id omitted",
  "job_description": "required job posting text"
}
```
Response includes: `keyword_score`, `matched_keywords`, `missing_keywords`, `total_keywords_considered`, `section_score`, `section_checks`, `formatting_issues`, `action_verb_suggestions`, `recommendations`, and `disclaimer`.

### `POST /api/ats/analyze-ai`
Runs deterministic ATS scoring plus optional local **Ollama AI deep review** (returns `deterministic`, `ai_readiness_score`, `overall_assessment`, `strengths`, `critical_gaps`, `section_feedback`, `bullet_rewrite_tips`, `ats_checklist`, `model`, `used_fallback`, and `notice`). Gracefully falls back when Ollama is offline.

### `POST /api/ai/optimize-resume`
Accepts `{ "resume_id": "...", "job_description": "optional" }` and returns truthful suggested improvements for the resume summary and experience bullets.

## Job Matcher

### `POST /api/jobs/match`
Compares a saved resume (or pasted text) against a job description. Set `"save_job": true` with `resume_id` to persist the comparison in the `jobs` table. Returns `required_skills`, `preferred_skills`, `matching_skills`, `missing_skills`, `matching_preferred_skills`, `missing_preferred_skills`, `experience_requirements`, `education_requirements`, `important_keywords`, `keyword_coverage`, `suggestions`, and `saved_job_id`.

### `GET /api/jobs`
Lists up to 50 saved job descriptions.

### `DELETE /api/jobs/{job_id}`
Deletes a saved job description.

## AI Assistant

### `GET /api/ai/status`
Checks whether a Gemini API key is configured and valid for the selected model.

### `POST /api/ai/improve`
Tasks: `improve_summary`, `rewrite_bullets`, `action_verbs`, `skills_description`, `grammar_clarity`.  
Returns `{ task, model, output, used_fallback, notice }`. Gracefully falls back when no Gemini API key is configured or the API is unavailable.

### `POST /api/ai/action-verbs`
Detects weak phrases in supplied text and returns categorized strong action verbs.

## Settings & Data Controls

### `GET /api/settings`
Returns `gemini_model`, `gemini_api_key_configured`, `gemini_api_key_masked`, app metadata, SQLite file existence/size, resume/job counts, and privacy note. Raw API keys are never returned.

### `PUT /api/settings`
Updates `gemini_model`, optionally saves a new `gemini_api_key`, or clears it with `clear_api_key: true`.

### `GET /api/settings/export`
Exports all saved resumes and nested sections as a JSON array.

### `DELETE /api/settings/data`
Deletes all resumes, saved jobs, and activity records from the local SQLite database.
