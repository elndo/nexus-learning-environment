"""RBAC-protected admin and content governance endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import client_ip, log_audit, require_roles, verify_csrf
from app.api.routes.auth import _mask_email
from app.db.models import (
    AuditLog,
    ContentVersion,
    Lab,
    Lesson,
    MediaAsset,
    Question,
    ReviewRecord,
    User,
    UserSession,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/admin", tags=["admin"])

ALLOWED_STATUS_TRANSITIONS = {
    "draft": {"in_review", "deprecated"},
    "in_review": {"draft", "verified", "deprecated"},
    "verified": {"in_review", "published", "deprecated"},
    "published": {"deprecated", "in_review"},
    "deprecated": {"draft"},
}


class StatusTransitionRequest(BaseModel):
    to_status: str = Field(pattern=r"^(draft|in_review|verified|published|deprecated)$")
    comment: str = Field(default="", max_length=500)


class MediaAssetCreateRequest(BaseModel):
    asset_id: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9_.-]+$")
    title: str = Field(min_length=3, max_length=220)
    description: str = Field(default="", max_length=1000)
    source_url: str = Field(default="", max_length=500)
    publisher: str = Field(default="NEXUS", max_length=160)
    license: str = Field(min_length=2, max_length=120)
    attribution: str = Field(default="", max_length=255)
    date_accessed: str = Field(default="", max_length=32)
    alt_text: str = Field(min_length=3, max_length=300)
    local_path: str = Field(default="", max_length=400)
    related_content_type: str = Field(default="", max_length=64)
    related_content_id: str = Field(default="", max_length=80)
    verification_status: str = Field(default="Needs Review", pattern=r"^(Verified|Needs Review|Rejected)$")


@router.get("/content-summary")
def content_summary(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("admin", "editor")),
) -> list[dict]:
    items: list[dict] = []
    for l in db.query(Lesson).filter(Lesson.archived_at.is_(None)).order_by(Lesson.id).all():
        items.append(
            {
                "entity_type": "lesson",
                "entity_id": l.slug,
                "title": l.title,
                "version": l.version,
                "status": l.status,
                "updated_at": l.updated_at.isoformat() if l.updated_at else "",
            }
        )
    for lab in db.query(Lab).order_by(Lab.id).all():
        items.append(
            {
                "entity_type": "lab",
                "entity_id": lab.slug,
                "title": f"{lab.lab_code} — {lab.title}",
                "version": lab.version,
                "status": lab.status,
                "updated_at": lab.updated_at.isoformat() if lab.updated_at else "",
            }
        )
    for q in db.query(Question).filter(Question.archived_at.is_(None)).order_by(Question.id).all():
        items.append(
            {
                "entity_type": "question",
                "entity_id": q.code,
                "title": q.prompt[:90],
                "version": q.version,
                "status": q.status,
                "updated_at": q.updated_at.isoformat() if q.updated_at else "",
            }
        )
    return items


@router.post("/content/{entity_type}/{entity_id}/transition", dependencies=[Depends(verify_csrf)])
def transition_content_status(
    entity_type: str,
    entity_id: str,
    payload: StatusTransitionRequest,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("admin", "editor")),
) -> dict:
    model_map = {
        "lesson": (Lesson, Lesson.slug),
        "lab": (Lab, Lab.slug),
        "question": (Question, Question.code),
    }
    if entity_type not in model_map:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tipe konten tidak didukung.")
    model, key_col = model_map[entity_type]
    obj = db.query(model).filter(key_col == entity_id).first()
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Konten tidak ditemukan.")

    allowed = ALLOWED_STATUS_TRANSITIONS.get(obj.status, set())
    if payload.to_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Transisi status dari '{obj.status}' ke '{payload.to_status}' tidak diizinkan.",
        )

    # Publishing requires admin role for final gate control.
    actor_roles = {r.name for r in actor.roles}
    if payload.to_status == "published" and "admin" not in actor_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hanya Administrator yang dapat mempublikasikan konten.",
        )

    old_status = obj.status
    obj.status = payload.to_status
    if hasattr(obj, "reviewed_at") and payload.to_status in {"verified", "published"}:
        obj.reviewed_at = datetime.now(timezone.utc)

    db.add(
        ReviewRecord(
            entity_type=entity_type,
            entity_id=entity_id,
            from_status=old_status,
            to_status=payload.to_status,
            reviewer_id=actor.id,
            comment=payload.comment.strip(),
        )
    )
    db.add(
        ContentVersion(
            entity_type=entity_type,
            entity_id=entity_id,
            version=obj.version,
            snapshot_json=f'{{"status":"{payload.to_status}"}}',
            change_summary=payload.comment.strip() or f"Status {old_status} -> {payload.to_status}",
            author_id=actor.id,
        )
    )
    db.commit()
    log_audit(
        db,
        action="content.status_transition",
        actor_user_id=actor.id,
        resource_type=entity_type,
        resource_id=entity_id,
        metadata={"from": old_status, "to": payload.to_status},
        ip_address=client_ip(request),
    )
    return {"entity_type": entity_type, "entity_id": entity_id, "from_status": old_status, "to_status": payload.to_status}


@router.get("/content/{entity_type}/{entity_id}/versions")
def list_content_versions(
    entity_type: str,
    entity_id: str,
    db: Session = Depends(get_db),
    _actor: User = Depends(require_roles("admin", "editor")),
) -> list[dict]:
    recs = (
        db.query(ContentVersion)
        .filter(ContentVersion.entity_type == entity_type, ContentVersion.entity_id == entity_id)
        .order_by(ContentVersion.id.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": v.id,
            "entity_type": v.entity_type,
            "entity_id": v.entity_id,
            "version": v.version,
            "change_summary": v.change_summary,
            "author_id": v.author_id,
            "created_at": v.created_at.isoformat() if v.created_at else "",
        }
        for v in recs
    ]


@router.get("/media")
def list_media_assets(
    db: Session = Depends(get_db),
    _actor: User = Depends(require_roles("admin", "editor")),
) -> list[dict]:
    assets = db.query(MediaAsset).order_by(MediaAsset.id.desc()).all()
    return [
        {
            "asset_id": a.asset_id,
            "title": a.title,
            "description": a.description,
            "source_url": a.source_url,
            "publisher": a.publisher,
            "license": a.license,
            "attribution": a.attribution,
            "date_accessed": a.date_accessed,
            "alt_text": a.alt_text,
            "local_path": a.local_path,
            "sha256_checksum": a.sha256_checksum,
            "verification_status": a.verification_status,
        }
        for a in assets
    ]


@router.post("/media", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def create_media_asset(
    payload: MediaAssetCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("admin", "editor")),
) -> dict:
    exists = db.query(MediaAsset).filter(MediaAsset.asset_id == payload.asset_id).first()
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="asset_id sudah terdaftar.")
    asset = MediaAsset(**payload.model_dump())
    db.add(asset)
    db.commit()
    log_audit(
        db,
        action="media.created",
        actor_user_id=actor.id,
        resource_type="media_asset",
        resource_id=asset.asset_id,
        ip_address=client_ip(request),
    )
    return {"asset_id": asset.asset_id, "verification_status": asset.verification_status}


@router.get("/reviews")
def list_reviews(
    db: Session = Depends(get_db),
    _actor: User = Depends(require_roles("admin", "editor")),
) -> list[dict]:
    recs = db.query(ReviewRecord).order_by(ReviewRecord.id.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "from_status": r.from_status,
            "to_status": r.to_status,
            "reviewer_id": r.reviewer_id,
            "comment": r.comment,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in recs
    ]


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[dict]:
    users = db.query(User).order_by(User.id).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "email": _mask_email(u.email),
            "display_name": u.display_name,
            "roles": sorted(r.name for r in u.roles),
            "is_active": u.is_active,
        }
        for u in users
    ]


@router.post("/users/{user_id}/deactivate", dependencies=[Depends(verify_csrf)])
def deactivate_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> dict:
    if user_id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tidak dapat menonaktifkan akun sendiri.")
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pengguna tidak ditemukan.")
    user.is_active = False
    now = datetime.now(timezone.utc)
    db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).update(
        {"revoked_at": now}
    )
    db.commit()
    log_audit(
        db,
        action="admin.user_deactivated",
        actor_user_id=admin.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=client_ip(request),
    )
    return {"id": user.id, "is_active": False}


@router.get("/audit-logs")
def list_audit_logs(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[dict]:
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(100).all()
    return [
        {
            "id": l.id,
            "actor_user_id": l.actor_user_id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "metadata_json": l.metadata_json,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat() if l.created_at else "",
        }
        for l in logs
    ]
