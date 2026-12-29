"""ResumeForge AI FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import ai, ats_checker, health, resumes, settings as settings_routes, templates
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.database import Base, engine
from app.db import models  # noqa: F401

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure tables exist for first-run convenience (Alembic migrations are also provided)
    Base.metadata.create_all(bind=engine)
    logger.info("ResumeForge AI backend started (version %s).", settings.app_version)
    yield
    logger.info("ResumeForge AI backend shutting down.")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Local-first, privacy-focused API for ResumeForge AI: resume builder, "
        "uploaded template parser, ReportLab PDF exporter, and interactive Google Gemini AI chat & generator."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    # Return clean user-readable validation messages without dumping raw request bodies (PII safety)
    messages = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        msg = err.get("msg", "Invalid input.")
        messages.append(f"{loc}: {msg}" if loc else msg)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation failed.", "errors": messages},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred. Please check local backend logs."},
    )


app.include_router(health.router, prefix="/api")
app.include_router(resumes.router, prefix="/api")
app.include_router(templates.router, prefix="/api")
app.include_router(ats_checker.router, prefix="/api")
app.include_router(ai.router, prefix="/api")
app.include_router(settings_routes.router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/health",
    }
