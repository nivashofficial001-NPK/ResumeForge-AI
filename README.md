<div align="center">

<h1>
  ResumeForge AI&nbsp;
  <img src="docs/logo.svg" alt="ResumeForge AI Logo" width="38" height="38" align="absmiddle" />
</h1>

<p>
  A <strong>local-first, privacy-focused, AI-powered ATS-friendly resume builder</strong> built with <strong>React + TypeScript + FastAPI + SQLite + ReportLab</strong>, with optional <strong>Google Gemini API</strong> integration for AI writing assistance, ATS scoring review, and resume optimization.<br />
  All core non-AI features work offline without an API key.
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/TypeScript-5.6-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=0b162c" alt="React" />
  <img src="https://img.shields.io/badge/Vite-6-646CFF?style=for-the-badge&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy" />
  <img src="https://img.shields.io/badge/SQLite-Local_DB-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/Google_Gemini-AI-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Google Gemini" />
  <img src="https://img.shields.io/badge/Pytest-Testing-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest" />
  <img src="https://img.shields.io/badge/Vitest-Testing-6E9F18?style=for-the-badge&logo=vitest&logoColor=white" alt="Vitest" />
  <img src="https://img.shields.io/badge/License-MIT-2563eb?style=for-the-badge" alt="MIT License" />
</p>

</div>

---

## Key Features

- **Dashboard**: Total resumes, saved job matches, quick ATS analyzer access, **AI Build Full Resume** button, recent resumes with completeness bars, and privacy-safe activity feed.
- **Full AI Resume Generator (`/generate`)**: Enter only your key details (name, target role, skills, and brief education/experience/project notes)—Google Gemini automatically writes, structures, categorizes skills, saves to SQLite, displays a live A4 preview, and offers instant **Edit in Builder**, **Download PDF**, and **Check ATS Score** actions.
- **Resume Builder & Live A4 Preview**:
  - Personal info (name, email, phone, location, LinkedIn URL, GitHub URL)
  - Professional summary
  - Add/remove repeatable sections: Work Experience, Education, Technical Skills, Projects, Certifications, and Languages
  - Zod + React Hook Form validation
  - Debounced autosave with clear save status indicator
  - Live A4 preview with zoom controls
- **3 ATS-Readable Templates**:
  - **Modern Professional** (clean sans-serif hierarchy with blue accents)
  - **Classic ATS** (traditional serif centered layout)
  - **Minimal Clean** (airy typography with subtle slate dividers)
- **Resume Template Upload Tab (`/templates`)**: Upload your own `.pdf`, `.docx`, `.txt`, or `.md` resume/template (max 5 MB) to extract section order, heading labels, font style, header alignment, and accent color. Customize the format and click **Build Resume With This Template**—both Live Preview and exported PDF match your template format.
- **PDF Export (ReportLab)**: Clickable links, clean A4 margins, pagination handling, sanitized filenames, and verified text extraction compatibility across all built-in and uploaded custom templates.
- **Deterministic + Gemini AI ATS Score Checker**: Transparent keyword coverage formula (`matched unique keywords / total unique keywords * 100`), case-insensitive matching, duplicate protection, section/formatting checks, action verb suggestions, **plus optional Gemini AI deep review** (readiness score, strengths, critical gaps, section feedback, bullet rewrite tips, and ATS checklist).
- **Job Description Matcher**: Separates **Required** vs **Preferred** skills, extracts experience and education requirements, compares against your resume, and lets you save job comparisons locally.
- **Google Gemini AI Assistant**: Configurable Gemini model (`gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`), masked API key storage, connection health check, timeout handling, strict truthfulness guardrails (never invents experience, metrics, skills, or credentials), and graceful rule-based fallback when no key is configured.
- **Settings & Privacy**: Local SQLite storage stats, JSON backup export, and full local data deletion controls.

---

## Architecture Diagram

```mermaid
flowchart LR
    User["Browser (User)"] --> Frontend["React + TypeScript + Vite (localhost:5173)"]
    Frontend -->|"REST JSON / PDF (Axios)"| Backend["FastAPI Backend (127.0.0.1:8000)"]
    Backend --> Services["Services: CRUD, ATS Engine, Job Matcher, PDF (ReportLab)"]
    Services --> DB[("Local SQLite DB\n(Alembic Migrations)")]
    Backend -->|"Optional HTTPS"| Gemini["Google Gemini API\n(gemini-2.5-flash)"]
```

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, TypeScript, Vite 6, Tailwind CSS 3, shadcn/ui (Radix UI), React Router 6, Axios, React Hook Form, Zod, Lucide Icons |
| **Backend** | Python 3.13 (3.11+ compatible), FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, SQLite, Uvicorn, HTTPX |
| **PDF Generation** | ReportLab, pypdf (text extraction verification) |
| **AI (Optional)** | Google Gemini REST API (`GEMINI_API_KEY`) + rule-based fallback |
| **Testing** | Pytest, pytest-asyncio, Vitest, React Testing Library |

---

## Installation Instructions

### Prerequisites
- **Python 3.11+** (tested with Python 3.13)
- **Node.js 20+** and npm
- **Git**
- *(Optional)* **Ollama** for local AI writing assistance

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/resumeforge-ai.git
cd resumeforge-ai
```

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
```

### 3. Frontend Setup
```powershell
cd ..\frontend
npm install
# Note: On Windows PowerShell if script execution is restricted, use: npm.cmd install
```

### 4. Environment Configuration (Optional)
Copy `.env.example` to `.env` if you want to customize defaults:
```powershell
copy .env.example .env
```

---

## Running the Application

### Start Backend (Terminal 1)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Docs (Swagger UI): http://127.0.0.1:8000/docs
- Health Check: http://127.0.0.1:8000/api/health

### Start Frontend (Terminal 2)
```powershell
cd frontend
npm run dev
# Or on Windows PowerShell with restricted script execution: npm.cmd run dev
```
- App URL: http://127.0.0.1:5173 (or http://localhost:5173)

---

## Optional Google Gemini API Setup

Core features (resume builder, uploaded templates, PDF export, deterministic ATS analyzer, job matcher) work **100% without an API key**.

To enable Gemini AI writing suggestions, AI ATS review, and one-click ATS optimization:
1. Create a Gemini API key at https://aistudio.google.com/apikey
2. Either paste it in **Settings → Google Gemini API Configuration** and click **Save & Verify**, **or** add it to `.env`:
   ```env
   GEMINI_API_KEY=your_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
3. Your API key is never returned in plain text to the browser or written to logs.

---

## API Endpoints Overview

See [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) for full request/response schemas.

- `GET /api/health` — Backend health check
- `GET /api/dashboard` — KPIs, recent resumes, activity feed, AI availability
- `GET /api/resumes` — List all resumes
- `POST /api/resumes` — Create a resume
- `GET /api/resumes/{id}` — Retrieve full resume with nested sections
- `PUT /api/resumes/{id}` — Update resume
- `DELETE /api/resumes/{id}` — Delete resume (cascades child records)
- `POST /api/resumes/{id}/duplicate` — Duplicate a resume
- `GET /api/resumes/{id}/pdf?template=modern|classic|minimal` — Download ATS-readable A4 PDF
- `POST /api/ats/analyze` — Run deterministic ATS analysis
- `GET /api/jobs` — List saved job comparisons
- `POST /api/jobs/match` — Match resume against job description
- `DELETE /api/jobs/{id}` — Delete saved job
- `GET /api/ai/status` — Check local Ollama availability
- `POST /api/ai/improve` — Run AI writing improvement (with fallback)
- `POST /api/ai/action-verbs` — Detect weak phrases and suggest strong verbs
- `GET /api/settings` / `PUT /api/settings` — Read/update local AI settings
- `GET /api/settings/export` — Export all resumes as JSON
- `DELETE /api/settings/data` — Wipe all local user data

---

## Testing

See [TESTING.md](./TESTING.md) for full details.

```powershell
# Backend tests
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend tests
cd frontend
npm.cmd test
npm.cmd run build
```

---

## Screenshots

<p align="center">
  <strong>Dashboard — Local-First Studio</strong><br />
  <img src="docs/screenshots/dashboard.jpg" alt="ResumeForge AI Dashboard" width="90%" />
</p>

<br />

<p align="center">
  <strong>Resume Builder &amp; Live A4 Preview</strong><br />
  <img src="docs/screenshots/builder.png" alt="ResumeForge AI Resume Builder and Live A4 Preview" width="90%" />
</p>

<br />

<p align="center">
  <strong>ATS Score Checker (Gemini AI)</strong><br />
  <img src="docs/screenshots/ats-checker.png" alt="ResumeForge AI ATS Score Checker" width="90%" />
</p>

---

## Privacy & Security

- **Local-only storage**: Resumes, jobs, and preferences live in `backend/data/resumeforge.db`.
- **No cloud telemetry or paid APIs**: Nothing leaves your machine unless you explicitly configure a remote Ollama URL.
- **Safe logging**: Personal resume content is never written to logs.
- **No fabricated authentication claims**: This is a single-user local-first application and does not include multi-user authentication.
- **Full control**: Export all data to JSON or permanently delete everything from **Settings**.

---

## Troubleshooting

| Issue | Solution |
| --- | --- |
| `npm.ps1 cannot be loaded` on Windows PowerShell | Use `npm.cmd` instead of `npm` (e.g., `npm.cmd run dev`, `npm.cmd test`). |
| Frontend cannot reach backend | Ensure FastAPI is running on `http://127.0.0.1:8000` and `CORS_ORIGINS` includes your frontend URL. |
| Ollama shows "Offline Mode Active" | Totally normal if Ollama is not installed. Non-AI features and rule-based writing fallback remain active. |
| Database schema errors | Run `alembic upgrade head` inside `backend/`. |

---

## Future Improvements

- Additional resume templates (Two-Column Sidebar, Academic CV)
- Drag-and-drop section reordering
- Direct `.docx` import to populate resume builder forms
- Optional encrypted local database backups
- Playwright end-to-end browser verification suite

---

## License

Released under the [MIT License](./LICENSE).
