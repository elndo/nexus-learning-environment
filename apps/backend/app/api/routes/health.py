"""Health & environment readiness endpoint."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "sqlite_version": sqlite3.sqlite_version,
        "bind_mode": "localhost_only" if settings.host in {"127.0.0.1", "localhost"} else "custom_lan",
    }
