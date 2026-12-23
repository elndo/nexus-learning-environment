"""Application configuration for NEXUS backend.

Follows local-first defaults (127.0.0.1 binding) and multi-tier secret resolution
with no hardcoded secret literals in source code.
"""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("nexus.config")

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "nexus.db"
DEFAULT_EVIDENCE_DIR = DEFAULT_DATA_DIR / "evidence"
DEFAULT_BACKUPS_DIR = REPO_ROOT / "backups"
DEFAULT_LAB_FILES_DIR = REPO_ROOT / "assets" / "lab-files"
DEFAULT_SECRET_FILE = DEFAULT_DATA_DIR / ".secret"


def _load_or_create_secret(secret_file: Path) -> str:
    env_secret = os.getenv("NEXUS_SECRET_KEY", "").strip()
    if env_secret:
        return env_secret
    try:
        secret_file.parent.mkdir(parents=True, exist_ok=True)
        if secret_file.exists():
            stored = secret_file.read_text(encoding="utf-8").strip()
            if len(stored) >= 32:
                return stored
        generated = secrets.token_hex(32)
        secret_file.write_text(generated, encoding="utf-8")
        return generated
    except OSError:
        logger.warning(
            "Unable to persist secret file; generating ephemeral instance-isolated secret."
        )
        return secrets.token_hex(32)


@dataclass(frozen=True)
class Settings:
    app_name: str = "NEXUS API"
    app_version: str = "0.2.0"
    host: str = os.getenv("NEXUS_HOST", "127.0.0.1")
    port: int = int(os.getenv("NEXUS_PORT", "8000"))
    data_dir: Path = Path(os.getenv("NEXUS_DATA_DIR", str(DEFAULT_DATA_DIR))).resolve()
    db_path: Path = Path(os.getenv("NEXUS_DB_PATH", str(DEFAULT_DB_PATH))).resolve()
    evidence_dir: Path = Path(
        os.getenv("NEXUS_EVIDENCE_DIR", str(DEFAULT_EVIDENCE_DIR))
    ).resolve()
    backups_dir: Path = Path(
        os.getenv("NEXUS_BACKUPS_DIR", str(DEFAULT_BACKUPS_DIR))
    ).resolve()
    lab_files_dir: Path = Path(
        os.getenv("NEXUS_LAB_FILES_DIR", str(DEFAULT_LAB_FILES_DIR))
    ).resolve()
    secret_key: str = _load_or_create_secret(DEFAULT_SECRET_FILE)
    session_ttl_hours: int = int(os.getenv("NEXUS_SESSION_TTL_HOURS", "12"))
    # TODO(security): Set NEXUS_SECURE_COOKIES=true whenever serving over HTTPS (e.g. mobile LAN mkcert in Phase 7).
    # HTTP localhost development cannot send Secure cookies in all clients; keep False only for loopback HTTP.
    secure_cookies: bool = os.getenv("NEXUS_SECURE_COOKIES", "false").lower() == "true"
    allowed_origins: tuple[str, ...] = tuple(
        o.strip()
        for o in os.getenv(
            "NEXUS_ALLOWED_ORIGINS",
            "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173",
        ).split(",")
        if o.strip()
    )
    max_upload_bytes: int = int(os.getenv("NEXUS_MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))
    max_security_log_bytes: int = int(os.getenv("NEXUS_MAX_SECURITY_LOG_BYTES", str(2 * 1024 * 1024)))
    rate_limit_auth_per_min: int = int(os.getenv("NEXUS_RATE_LIMIT_AUTH", "20"))
    rate_limit_api_per_min: int = int(os.getenv("NEXUS_RATE_LIMIT_API", "180"))

    @property
    def session_cookie_name(self) -> str:
        return "__Host-nexus_session" if self.secure_cookies else "nexus_session"

    @property
    def csrf_cookie_name(self) -> str:
        return "__Host-nexus_csrf" if self.secure_cookies else "nexus_csrf"

    @property
    def sqlalchemy_database_uri(self) -> str:
        return f"sqlite:///{self.db_path.as_posix()}"


def get_settings() -> Settings:
    data_dir = Path(os.getenv("NEXUS_DATA_DIR", str(DEFAULT_DATA_DIR))).resolve()
    db_path = Path(os.getenv("NEXUS_DB_PATH", str(DEFAULT_DB_PATH))).resolve()
    evidence_dir = Path(
        os.getenv("NEXUS_EVIDENCE_DIR", str(data_dir / "evidence"))
    ).resolve()
    backups_dir = Path(
        os.getenv("NEXUS_BACKUPS_DIR", str(DEFAULT_BACKUPS_DIR))
    ).resolve()
    lab_files_dir = Path(
        os.getenv("NEXUS_LAB_FILES_DIR", str(DEFAULT_LAB_FILES_DIR))
    ).resolve()
    secret_file = data_dir / ".secret"
    secure_cookies = os.getenv("NEXUS_SECURE_COOKIES", "false").lower() == "true"
    return Settings(
        host=os.getenv("NEXUS_HOST", "127.0.0.1"),
        port=int(os.getenv("NEXUS_PORT", "8000")),
        data_dir=data_dir,
        db_path=db_path,
        evidence_dir=evidence_dir,
        backups_dir=backups_dir,
        lab_files_dir=lab_files_dir,
        secret_key=_load_or_create_secret(secret_file),
        session_ttl_hours=int(os.getenv("NEXUS_SESSION_TTL_HOURS", "12")),
        secure_cookies=secure_cookies,
        allowed_origins=tuple(
            o.strip()
            for o in os.getenv(
                "NEXUS_ALLOWED_ORIGINS",
                "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173",
            ).split(",")
            if o.strip()
        ),
        max_upload_bytes=int(os.getenv("NEXUS_MAX_UPLOAD_BYTES", str(5 * 1024 * 1024))),
        max_security_log_bytes=int(os.getenv("NEXUS_MAX_SECURITY_LOG_BYTES", str(2 * 1024 * 1024))),
        rate_limit_auth_per_min=int(os.getenv("NEXUS_RATE_LIMIT_AUTH", "20")),
        rate_limit_api_per_min=int(os.getenv("NEXUS_RATE_LIMIT_API", "180")),
    )
