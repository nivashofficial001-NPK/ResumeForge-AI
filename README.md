🚀 ResumeForge AI

Build Smarter. Apply Better. Get Hired.

An AI-Powered Resume Builder & ATS Compatibility Analyzer

<p align="center">"Python" (https://img.shields.io/badge/Python-3.11+-blue)
"React" (https://img.shields.io/badge/React-TypeScript-blue)
"FastAPI" (https://img.shields.io/badge/Backend-FastAPI-green)
"SQLite" (https://img.shields.io/badge/Database-SQLite-lightgrey)
"License" (https://img.shields.io/badge/License-MIT-yellow)

</p>---

📌 Project Overview

ResumeForge AI is a full-stack, AI-powered resume-building platform designed to help students, fresh graduates, and professionals create structured, professional, and ATS-friendly resumes.

The platform combines resume generation, intelligent content suggestions, job description matching, and ATS compatibility analysis into one application.

Users can create resumes, select professional templates, improve their content, analyze job requirements, and export their resumes as PDF documents.

🎯 Problem Statement

Many students and job seekers struggle with:

- Creating professional resumes.
- Understanding ATS resume requirements.
- Identifying relevant job-description keywords.
- Writing effective professional summaries.
- Presenting technical projects and skills.
- Formatting resumes consistently.

Traditional resume creation tools often require manual formatting and provide limited job-specific guidance.

💡 Proposed Solution

ResumeForge AI provides a centralized platform that simplifies the resume creation and improvement process.

The system allows users to enter their information, select professionally designed templates, receive AI-powered writing suggestions, and evaluate keyword compatibility against job descriptions.

✨ Key Features

1. Smart Resume Builder

- Personal information management.
- Education and experience sections.
- Technical skills and projects.
- Certifications and achievements.
- Real-time resume preview.

2. Professional Template Library

- Modern Professional.
- Classic Corporate.
- Minimal Clean.
- Software Developer.
- Academic / Fresher.

3. ATS Compatibility Analyzer

- Keyword coverage analysis.
- Missing keyword detection.
- Resume section validation.
- Formatting checks.
- Improvement recommendations.

4. Job Description Matcher

- Job description analysis.
- Required skills extraction.
- Matched and missing skills.
- Resume-job compatibility insights.

5. AI Resume Assistant

- Professional summary improvement.
- Experience bullet rewriting.
- Action verb suggestions.
- Grammar and clarity improvements.
- Optional local AI using Ollama.

6. PDF Export

- Professional A4 resume generation.
- Multiple page support.
- Consistent formatting.
- Downloadable PDF documents.

🏗️ System Architecture

          USER
           |
           v
    REACT FRONTEND
           |
           v
      FASTAPI API
           |
    +------+------+
    |      |      |
    v      v      v
   ATS    AI    RESUME
 ENGINE ENGINE SERVICE
    |      |      |
    +------+------+
           |
           v
     PDF GENERATOR
           |
           v
      SQLITE DB

🛠️ Technology Stack

Layer| Technology
Frontend| React
Language| TypeScript
Styling| Tailwind CSS
Backend| Python
API| FastAPI
Database| SQLite
ORM| SQLAlchemy
AI| Ollama
PDF| ReportLab
Testing| Pytest, Vitest
Version Control| Git & GitHub

📂 Project Structure

resumeforge-ai/
│
├── frontend/
├── backend/
├── templates/
├── docs/
├── tests/
├── .env.example
├── .gitignore
├── README.md
└── LICENSE

⚙️ Installation

Prerequisites

- Python 3.11+
- Node.js LTS
- npm
- Git

Clone Repository

git clone YOUR_REPOSITORY_URL
cd resumeforge-ai

Backend Setup

cd backend
python -m venv .venv

Windows:

.\.venv\Scripts\Activate.ps1

Install dependencies:

pip install -r requirements.txt

Start backend:

uvicorn app.main:app --reload

Frontend Setup

Open a new terminal:

cd frontend
npm install
npm run dev

Application URLs

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs

🧪 Testing

Backend:

cd backend
pytest -v

Frontend:

cd frontend
npm run test

Production build:

cd frontend
npm run build

🔒 Privacy & Security

- Local-first data storage.
- Input validation.
- Environment-based configuration.
- No hardcoded API credentials.
- Optional AI processing.
- User control over resume information.

🗺️ Future Enhancements

- DOCX Resume Export.
- Resume PDF Parsing.
- Advanced Job Matching.
- Multiple User Authentication.
- Cloud Database Integration.
- Interview Preparation Assistant.
- More Professional Templates.

📸 Screenshots

Add actual application screenshots here after implementation.

Dashboard| Resume Builder
Coming Soon| Coming Soon

ATS Analyzer| Resume Preview
Coming Soon| Coming Soon

🤝 Contributing

Contributions, feature suggestions, and bug reports are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Run the tests.
5. Submit a pull request.

📄 License

This project is licensed under the MIT License.

---

<p align="center">ResumeForge AI

Build Smarter. Apply Better. Get Hired.

</p>
