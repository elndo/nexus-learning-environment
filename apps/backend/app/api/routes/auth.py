"""Authentication, first-run bootstrap setup, CSRF cookie issuing, and session management."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import (
    client_ip,
    enforce_rate_limit,
    get_current_session_and_user,
    get_user_role_names,
    log_audit,
    verify_csrf,
)
from app.core.config import Settings, get_settings
from app.core.security import (
    generate_token,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)
from app.db.models import Role, User, UserRole, UserSession
from app.db.session import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str = Field(min_length=5, max_length=255)
    display_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


def _ensure_roles(db: Session) -> dict[str, Role]:
    defaults = {
        "learner": "Belajar, mengerjakan kuis/ujian, lab, dan mengelola progres pribadi.",
        "editor": "Membuat, mereview, dan mengelola versi konten pembelajaran.",
        "admin": "Mengelola pengguna, peran, backup/restore, audit log, dan publikasi.",
    }
    out: dict[str, Role] = {}
    for name, desc in defaults.items():
        role = db.query(Role).filter(Role.name == name).first()
        if role is None:
            role = Role(name=name, description=desc)
            db.add(role)
            db.commit()
            db.refresh(role)
        out[name] = role
    return out


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": _mask_email(user.email),
        "display_name": user.display_name,
        "roles": sorted(get_user_role_names(user)),
        "is_active": user.is_active,
    }


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        return f"***@{domain}"
    return f"{local[:2]}***@{domain}"


def _issue_csrf_cookie(response: Response, settings: Settings) -> str:
    token = generate_token(24)
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        httponly=False,  # Readable by SPA to echo in X-CSRF-Token header (double-submit pattern)
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
        max_age=settings.session_ttl_hours * 3600,
    )
    return token


def _create_session_and_cookies(
    db: Session,
    response: Response,
    request: Request,
    settings: Settings,
    user: User,
) -> dict:
    raw_session = generate_token(32)
    csrf_token = _issue_csrf_cookie(response, settings)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.session_ttl_hours)
    sess = UserSession(
        user_id=user.id,
        token_hash=hash_token(raw_session),
        csrf_token_hash=hash_token(csrf_token),
        expires_at=expires_at,
        user_agent=(request.headers.get("user-agent") or "")[:255],
        ip_address=client_ip(request),
    )
    db.add(sess)
    db.commit()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_session,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
        max_age=settings.session_ttl_hours * 3600,
    )
    return {"user": _serialize_user(user), "csrf_token": csrf_token, "expires_at": expires_at.isoformat()}


@router.get("/csrf")
def get_csrf_token(response: Response, settings: Settings = Depends(get_settings)) -> dict:
    token = _issue_csrf_cookie(response, settings)
    return {"csrf_token": token}


@router.get("/bootstrap-status")
def bootstrap_status(db: Session = Depends(get_db)) -> dict:
    user_count = db.query(User).count()
    return {"needs_setup": user_count == 0}


@router.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    enforce_rate_limit(request, "auth_register", settings.rate_limit_auth_per_min)
    ok, msg = validate_password_strength(payload.password)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
    if "@" not in payload.email or "." not in payload.email.split("@")[-1]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Format email tidak valid.")

    username = payload.username.strip().lower()
    email = payload.email.strip().lower()
    exists = db.query(User).filter((User.username == username) | (User.email == email)).first()
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username atau email sudah terdaftar.")

    roles = _ensure_roles(db)
    is_first_user = db.query(User).count() == 0

    user = User(
        username=username,
        email=email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # First local account bootstraps as admin + editor + learner; subsequent accounts are learner only.
    assigned = ["admin", "editor", "learner"] if is_first_user else ["learner"]
    for role_name in assigned:
        db.add(UserRole(user_id=user.id, role_id=roles[role_name].id))
    db.commit()
    db.refresh(user)

    log_audit(
        db,
        action="auth.register",
        actor_user_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        metadata={"bootstrap_admin": is_first_user},
        ip_address=client_ip(request),
    )
    return _create_session_and_cookies(db, response, request, settings, user)


@router.post("/login", dependencies=[Depends(verify_csrf)])
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    enforce_rate_limit(request, "auth_login", settings.rate_limit_auth_per_min)
    identifier = payload.username.strip().lower()
    user = db.query(User).filter((User.username == identifier) | (User.email == identifier)).first()
    if user is None or not user.is_active or not verify_password(user.password_hash, payload.password):
        log_audit(
            db,
            action="auth.login_failed",
            actor_user_id=None,
            resource_type="user",
            resource_id="unknown",
            metadata={},
            ip_address=client_ip(request),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username atau password tidak sesuai.",
        )

    log_audit(
        db,
        action="auth.login_success",
        actor_user_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        metadata={},
        ip_address=client_ip(request),
    )
    return _create_session_and_cookies(db, response, request, settings, user)


@router.post("/logout", dependencies=[Depends(verify_csrf)])
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    raw_token = request.cookies.get(settings.session_cookie_name, "")
    actor_id: int | None = None
    if raw_token:
        sess = (
            db.query(UserSession)
            .filter(UserSession.token_hash == hash_token(raw_token), UserSession.revoked_at.is_(None))
            .first()
        )
        if sess:
            actor_id = sess.user_id
            # Revoke all active sessions for this user on logout for hygiene.
            now = datetime.now(timezone.utc)
            db.query(UserSession).filter(
                UserSession.user_id == sess.user_id, UserSession.revoked_at.is_(None)
            ).update({"revoked_at": now})
            db.commit()
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    log_audit(db, action="auth.logout", actor_user_id=actor_id, ip_address=client_ip(request))
    return {"ok": True}


@router.get("/me")
def me(
    pair: tuple[UserSession, User] = Depends(get_current_session_and_user),
) -> dict:
    _, user = pair
    return _serialize_user(user)


@router.post("/change-password", dependencies=[Depends(verify_csrf)])
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    pair: tuple[UserSession, User] = Depends(get_current_session_and_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    enforce_rate_limit(request, "auth_pw", settings.rate_limit_auth_per_min)
    _, user = pair
    if not verify_password(user.password_hash, payload.current_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password saat ini salah.")
    ok, msg = validate_password_strength(payload.new_password)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    user.password_hash = hash_password(payload.new_password)
    now = datetime.now(timezone.utc)
    db.query(UserSession).filter(
        UserSession.user_id == user.id, UserSession.revoked_at.is_(None)
    ).update({"revoked_at": now})
    db.commit()
    log_audit(
        db,
        action="auth.password_changed",
        actor_user_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=client_ip(request),
    )
    return _create_session_and_cookies(db, response, request, settings, user)
