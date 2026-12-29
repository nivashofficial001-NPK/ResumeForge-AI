# ResumeForge AI — Architecture Guide

This document explains how ResumeForge AI is structured in plain, beginner-friendly language.

## High-Level Design

ResumeForge AI follows a clean **two-tier local-first architecture**:

1. **Frontend (`frontend/`)**: A React + TypeScript single-page application served by Vite. It handles forms, validation, live A4 resume previewing, template switching, and charts/progress indicators.
2. **Backend (`backend/`)**: A FastAPI Python server that validates incoming data, saves resumes to a local SQLite database, runs deterministic ATS and job-matching algorithms, builds downloadable A4 PDFs with ReportLab, and optionally calls a local Ollama server for AI rewriting.

```
frontend/src/
├── components/
│   ├── layout/      # Dark navy Sidebar and responsive AppLayout shell
│   ├── resume/      # Live A4 preview wrapper + 3 template components
│   └── ui/          # Accessible shadcn/ui-style primitives (Button, Card, Dialog, etc.)
├── lib/             # API client (Axios), Zod validation, sample defaults, utils
├── pages/           # Dashboard, ResumeBuilder, AtsAnalyzer, JobMatcher, AiAssistant, Settings
└── types/           # TypeScript interfaces mirroring backend Pydantic schemas

backend/app/
├── api/routes/      # Thin HTTP controllers (health, resumes, ats, jobs, ai, settings)
├── core/            # Pydantic Settings (.env) and privacy-safe logging
├── db/              # SQLAlchemy engine (FKs enabled), ORM models
├── schemas/         # Request/response validation models (Pydantic v2)
└── services/        # Core business logic (CRUD, ATS, Job Matcher, PDF, Ollama AI)
```

## Database Schema (SQLite + Alembic)

All tables use **UUID primary keys** (`String(36)`) and SQLite **foreign keys with `ON DELETE CASCADE`** so deleting a resume automatically cleans up every linked record:

- `resumes` — Primary profile metadata, contact URLs, summary, selected template, timestamps.
- `education` — Degrees, institutions, dates, descriptions (`resume_id` FK).
- `experience` — Roles, companies, dates, bullet descriptions (`resume_id` FK).
- `skills` — Skill names and categories (`resume_id` FK).
- `projects` — Project names, tech stacks, links, descriptions (`resume_id` FK).
- `certifications` — Credential name, issuer, date, URL (`resume_id` FK).
- `languages` — Spoken/written language and proficiency (`resume_id` FK).
- `jobs` — Saved job descriptions compared against a resume (`resume_id` FK).
- `activity_logs` — Minimal non-sensitive metadata (action + resume title + timestamp) for the Dashboard feed.
- `app_settings` — Non-secret local preferences (`ollama_base_url`, `ollama_model`).

Schema evolution is managed with **Alembic** (`backend/alembic/versions/0001_initial_schema.py`).

## Deterministic ATS Engine (`ats_service.py`)

Instead of calling an opaque AI model or claiming to replicate a proprietary ATS, the analyzer uses clear, reproducible rules:

1. **Normalization**: Lowercases text, unifies punctuation/bullets, preserves tech symbols (`C++`, `C#`, `.NET`, `CI/CD`).
2. **Keyword extraction**: Identifies known technical/domain terms plus frequent meaningful words (excluding stop words) with duplicate protection.
3. **Coverage formula**: `matched_unique_keywords / total_unique_keywords * 100`.
4. **Section & formatting checks**: Checks presence of contact info, summary, experience, education, skills, and projects; flags word count extremes, dense paragraphs, or missing bullets.
5. **Action verb suggestions**: Highlights passive phrases (e.g., `"helped"`, `"worked on"`) and offers honest active alternatives.

## Job Description Matcher (`job_matcher.py`)

Splits job description lines into **required** vs **preferred** buckets using section headers (`Requirements`, `Preferred`, `Nice to have`) and inline clauses (`Required: ... Preferred: ...`). Compares each bucket separately against the resume without fabricating skills or requirements.

## PDF Generation (`pdf_service.py`)

Uses **ReportLab Platypus** (`SimpleDocTemplate` with A4 dimensions, consistent margins, `KeepTogether` blocks so headings do not orphan across page breaks, clickable `<a>` links, and clean text flow). A helper `extract_pdf_text()` uses `pypdf` in automated tests to confirm generated PDFs stay 100% text-extractable.

## Google Gemini API Integration (`ai_service.py`)

Calls `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` via `httpx` with strict anti-hallucination system instructions, configurable model (default `gemini-2.5-flash`), and request timeouts. API keys are read from SQLite settings or `.env`, never logged, and always masked on read. If no key is set or the request fails, the service returns deterministic rule-based suggestions so the user is never blocked.
