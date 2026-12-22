"""FastAPI dependencies for authentication, CSRF verification, RBAC, and audit logging."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import constant_time_equals, hash_token, rate_limiter
from app.db.models import AuditLog, User, UserSession
from app.db.session import get_db


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def log_audit(
    db: Session,
    action: str,
    actor_user_id: int | None = None,
    resource_type: str = "",
    resource_id: str = "",
    metadata: dict | None = None,
    ip_address: str = "",
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
            ip_address=ip_address,
        )
    )
    db.commit()


def enforce_rate_limit(request: Request, bucket: str, limit: int) -> None:
    key = f"{bucket}:{client_ip(request)}"
    if not rate_limiter.allow(key, limit=limit, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Terlalu banyak permintaan. Coba beberapa saat lagi.",
        )


def verify_csrf(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """Double-submit CSRF check required for all state-changing endpoints."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    cookie_token = request.cookies.get(settings.csrf_cookie_name, "")
    header_token = request.headers.get("X-CSRF-Token", "")
    if not cookie_token or not header_token or not constant_time_equals(cookie_token, header_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token tidak valid atau tidak tersedia.",
        )


def get_current_session_and_user(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> tuple[UserSession, User]:
    raw_token = request.cookies.get(settings.session_cookie_name, "")
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Silakan masuk terlebih dahulu.",
        )
    token_hash = hash_token(raw_token)
    now = datetime.now(timezone.utc)
    sess = (
        db.query(UserSession)
        .filter(UserSession.token_hash == token_hash, UserSession.revoked_at.is_(None))
        .first()
    )
    if sess is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesi tidak valid.")
    expires_at = sess.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        sess.revoked_at = now
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesi telah kedaluwarsa.")

    user = db.query(User).filter(User.id == sess.user_id, User.is_active.is_(True)).first()
    if user is None:
        sess.revoked_at = now
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Akun tidak aktif.")

    sess.last_seen_at = now
    db.commit()
    return sess, user


def get_current_user(
    pair: tuple[UserSession, User] = Depends(get_current_session_and_user),
) -> User:
    return pair[1]


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User | None:
    try:
        _, user = get_current_session_and_user(request, db, settings)
        return user
    except HTTPException:
        return None


def get_user_role_names(user: User) -> set[str]:
    return {r.name for r in user.roles}


def require_roles(*allowed_roles: str):
    def _checker(user: User = Depends(get_current_user)) -> User:
        roles = get_user_role_names(user)
        if not roles.intersection(allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Anda tidak memiliki izin untuk tindakan ini.",
            )
        return user

    return _checker
