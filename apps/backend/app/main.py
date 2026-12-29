"""FastAPI application entrypoint for NEXUS."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import admin, assessment, auth, backups, career, catalog, health, imports, incidents, labs, learning, offline, security
from app.core.config import get_settings
from app.db.fts import ensure_fts_table
from app.db.session import Base, get_sessionmaker, init_db_runtime

logger = logging.getLogger("nexus.app")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    engine = init_db_runtime(settings.db_path)
    Base.metadata.create_all(bind=engine)
    db = get_sessionmaker()()
    try:
        ensure_fts_table(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/api/docs",
        redoc_url=None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.middleware("http")
    async def evidence_request_size_middleware(request: Request, call_next):
        if request.method == "POST" and request.url.path in {
            "/api/security/imports/preview",
            "/api/security/imports",
        }:
            raw_length = request.headers.get("content-length")
            if not raw_length or not raw_length.isdigit():
                return JSONResponse(
                    status_code=411,
                    content={"detail": "Upload log memerlukan Content-Length agar batas request dapat diterapkan."},
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
                )
            max_request_bytes = settings.max_security_log_bytes + 64 * 1024
            if int(raw_length) > max_request_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": f"Ukuran request log melebihi batas {settings.max_security_log_bytes} byte."},
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
                )
        if request.method == "POST" and request.url.path.startswith("/api/labs/") and request.url.path.endswith("/evidence"):
            raw_length = request.headers.get("content-length")
            if raw_length and raw_length.isdigit():
                # Allow room for multipart boundaries and the short caption field.
                max_request_bytes = settings.max_upload_bytes + 64 * 1024
                if int(raw_length) > max_request_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": f"Ukuran request evidence melebihi batas maksimum {settings.max_upload_bytes // (1024 * 1024)} MB."},
                        headers={
                            "Cache-Control": "no-store",
                            "X-Content-Type-Options": "nosniff",
                            "X-Frame-Options": "DENY",
                            "Referrer-Policy": "strict-origin-when-cross-origin",
                        },
                    )
        return await call_next(request)

    @app.exception_handler(Exception)
    async def generic_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled server error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "Terjadi kesalahan internal pada server."},
        )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(catalog.router)
    app.include_router(learning.router)
    app.include_router(assessment.router)
    app.include_router(labs.router)
    app.include_router(security.router)
    app.include_router(incidents.router)
    app.include_router(career.router)
    app.include_router(imports.router)
    app.include_router(offline.router)
    app.include_router(backups.router)
    app.include_router(admin.router)
    return app


app = create_app()
