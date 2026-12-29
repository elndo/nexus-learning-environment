"""Admin-only Backup & Restore endpoints with SQLite online backup, SHA-256 manifest, ZipSlip defense, and restore confirmation."""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import client_ip, log_audit, require_roles, verify_csrf
from app.core.config import Settings, get_settings
from app.core.security import resolve_safe_child_path, sha256_file
from app.db.models import BackupRecord, User
from app.db.session import get_db, get_engine, init_db_runtime

router = APIRouter(prefix="/api/backups", tags=["backups"])


class CreateBackupRequest(BaseModel):
    include_evidence: bool = True


class RestoreBackupRequest(BaseModel):
    filename: str = Field(min_length=5, max_length=200, pattern=r"^[A-Za-z0-9_.-]+\.zip$")
    confirm_overwrite: bool = False


class PreviewRestoreRequest(BaseModel):
    filename: str = Field(min_length=5, max_length=200, pattern=r"^[A-Za-z0-9_.-]+\.zip$")


def _validate_zip_member(name: str) -> None:
    if not name or name.startswith("/") or name.startswith("\\") or ":" in name:
        raise ValueError(f"Path zip tidak aman: {name}")
    parts = Path(name).parts
    if ".." in parts:
        raise ValueError(f"Path traversal terdeteksi pada zip: {name}")


def _verify_backup_archive(zip_path: Path) -> dict:
    if not zip_path.is_file():
        raise ValueError("File backup tidak ditemukan.")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        with zipfile.ZipFile(zip_path, "r") as zf:
            for info in zf.infolist():
                _validate_zip_member(info.filename)
            if "manifest.json" not in zf.namelist() or "nexus.db" not in zf.namelist():
                raise ValueError("Archive backup tidak lengkap (manifest.json atau nexus.db hilang).")
            zf.extractall(tmp_dir)

        manifest = json.loads((tmp_dir / "manifest.json").read_text(encoding="utf-8"))
        files_map: dict = manifest.get("files", {})
        if "nexus.db" not in files_map:
            raise ValueError("Manifest tidak memuat checksum nexus.db.")

        for rel_path, expected_sha in files_map.items():
            _validate_zip_member(rel_path)
            target = (tmp_dir / rel_path).resolve()
            if not str(target).startswith(str(tmp_dir.resolve())):
                raise ValueError("Path manifest keluar dari direktori sementara.")
            if not target.is_file():
                raise ValueError(f"File dalam manifest hilang: {rel_path}")
            actual_sha = sha256_file(target)
            if actual_sha != expected_sha:
                raise ValueError(f"Checksum mismatch untuk {rel_path}.")

        # SQLite integrity_check on extracted DB
        conn = sqlite3.connect(str(tmp_dir / "nexus.db"))
        try:
            res = conn.execute("PRAGMA integrity_check;").fetchone()
            if not res or res[0] != "ok":
                raise ValueError("SQLite PRAGMA integrity_check gagal.")
        finally:
            conn.close()

        return manifest


@router.get("")
def list_backups(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _admin: User = Depends(require_roles("admin")),
) -> list[dict]:
    records = {b.filename: b for b in db.query(BackupRecord).order_by(BackupRecord.id.desc()).all()}
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    out: list[dict] = []
    for p in sorted(settings.backups_dir.glob("*.zip"), key=lambda x: x.stat().st_mtime, reverse=True):
        rec = records.get(p.name)
        out.append(
            {
                "filename": p.name,
                "size_bytes": p.stat().st_size,
                "sha256_checksum": rec.sha256_checksum if rec else sha256_file(p),
                "includes_assets": rec.includes_assets if rec else False,
                "verified_at": rec.verified_at.isoformat() if rec and rec.verified_at else None,
                "created_at": rec.created_at.isoformat() if rec and rec.created_at else None,
            }
        )
    return out


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def create_backup(
    payload: CreateBackupRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    admin: User = Depends(require_roles("admin")),
) -> dict:
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    zip_name = f"nexus-backup-{ts}.zip"
    zip_path = resolve_safe_child_path(settings.backups_dir, zip_name)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        db_snap = tmp_dir / "nexus.db"

        # Consistent online SQLite backup
        src_conn = sqlite3.connect(str(settings.db_path))
        dst_conn = sqlite3.connect(str(db_snap))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()

        files_checksums: dict[str, str] = {"nexus.db": sha256_file(db_snap)}
        evidence_files: list[tuple[Path, str]] = []
        if payload.include_evidence and settings.evidence_dir.is_dir():
            for ev_file in sorted(settings.evidence_dir.iterdir()):
                if ev_file.is_file():
                    rel = f"evidence/{ev_file.name}"
                    files_checksums[rel] = sha256_file(ev_file)
                    evidence_files.append((ev_file, rel))

        manifest = {
            "schema_version": "1.0",
            "app_version": settings.app_version,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "includes_evidence": payload.include_evidence,
            "file_count": len(files_checksums),
            "files": files_checksums,
        }
        manifest_path = tmp_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(db_snap, arcname="nexus.db")
            zf.write(manifest_path, arcname="manifest.json")
            for src_ev, arc in evidence_files:
                zf.write(src_ev, arcname=arc)

    zip_sha = sha256_file(zip_path)
    now = datetime.now(timezone.utc)
    rec = BackupRecord(
        filename=zip_name,
        size_bytes=zip_path.stat().st_size,
        sha256_checksum=zip_sha,
        includes_assets=payload.include_evidence,
        app_version=settings.app_version,
        verified_at=now,
        created_by=admin.id,
    )
    db.add(rec)
    db.commit()
    log_audit(
        db,
        action="backup.created",
        actor_user_id=admin.id,
        resource_type="backup",
        resource_id=zip_name,
        metadata={"size_bytes": rec.size_bytes, "includes_evidence": payload.include_evidence},
        ip_address=client_ip(request),
    )
    return {
        "filename": zip_name,
        "size_bytes": rec.size_bytes,
        "sha256_checksum": zip_sha,
        "includes_assets": payload.include_evidence,
        "file_count": len(files_checksums),
        "verified_at": now.isoformat(),
    }


@router.post("/{filename}/verify", dependencies=[Depends(verify_csrf)])
def verify_backup(
    filename: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _admin: User = Depends(require_roles("admin")),
) -> dict:
    try:
        zip_path = resolve_safe_child_path(settings.backups_dir, filename)
        manifest = _verify_backup_archive(zip_path)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    rec = db.query(BackupRecord).filter(BackupRecord.filename == filename).first()
    now = datetime.now(timezone.utc)
    if rec:
        rec.verified_at = now
        db.commit()
    return {
        "filename": filename,
        "integrity_ok": True,
        "file_count": manifest.get("file_count", 0),
        "verified_at": now.isoformat(),
    }


@router.get("/{filename}/download")
def download_backup(
    filename: str,
    settings: Settings = Depends(get_settings),
    _admin: User = Depends(require_roles("admin")),
):
    try:
        zip_path = resolve_safe_child_path(settings.backups_dir, filename)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nama file tidak valid.") from exc
    if not zip_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup tidak ditemukan.")
    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=zip_path.name,
        headers={
            "Content-Disposition": f'attachment; filename="{zip_path.name}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/restore/preview", dependencies=[Depends(verify_csrf)])
def preview_restore(
    payload: PreviewRestoreRequest,
    settings: Settings = Depends(get_settings),
    _admin: User = Depends(require_roles("admin")),
) -> dict:
    try:
        zip_path = resolve_safe_child_path(settings.backups_dir, payload.filename)
        manifest = _verify_backup_archive(zip_path)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {
        "filename": payload.filename,
        "integrity_ok": True,
        "app_version": manifest.get("app_version", ""),
        "created_at": manifest.get("created_at", ""),
        "includes_evidence": bool(manifest.get("includes_evidence", False)),
        "file_count": manifest.get("file_count", 0),
        "warning": "Restore akan menimpa database aktif saat ini. Salinan pra-restore akan dibuat otomatis.",
    }


@router.post("/restore", dependencies=[Depends(verify_csrf)])
def restore_backup(
    payload: RestoreBackupRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    admin: User = Depends(require_roles("admin")),
) -> dict:
    if not payload.confirm_overwrite:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Konfirmasi eksplisit (confirm_overwrite=true) wajib diberikan sebelum menimpa database.",
        )
    try:
        zip_path = resolve_safe_child_path(settings.backups_dir, payload.filename)
        manifest = _verify_backup_archive(zip_path)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    actor_id = admin.id
    ip = client_ip(request)
    db.close()
    get_engine().dispose()

    # Preserve pre-restore snapshot of current DB
    if settings.db_path.is_file():
        pre_ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        shutil.copy2(settings.db_path, settings.backups_dir / f"pre-restore-{pre_ts}.db")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(tmp_dir)
        shutil.copy2(tmp_dir / "nexus.db", settings.db_path)

        # Clean SQLite WAL/SHM sidecars if present so restored DB opens cleanly
        for suffix in ("-wal", "-shm"):
            sidecar = Path(str(settings.db_path) + suffix)
            if sidecar.exists():
                sidecar.unlink()

        if manifest.get("includes_evidence") and (tmp_dir / "evidence").is_dir():
            settings.evidence_dir.mkdir(parents=True, exist_ok=True)
            for item in (tmp_dir / "evidence").iterdir():
                if item.is_file():
                    dest = resolve_safe_child_path(settings.evidence_dir, item.name)
                    shutil.copy2(item, dest)

    init_db_runtime(settings.db_path)
    from app.db.session import get_sessionmaker

    with get_sessionmaker()() as fresh_db:
        log_audit(
            fresh_db,
            action="backup.restored",
            actor_user_id=actor_id,
            resource_type="backup",
            resource_id=payload.filename,
            metadata={"file_count": manifest.get("file_count", 0)},
            ip_address=ip,
        )

    return {
        "restored": True,
        "filename": payload.filename,
        "file_count": manifest.get("file_count", 0),
    }
