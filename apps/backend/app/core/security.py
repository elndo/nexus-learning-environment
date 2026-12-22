"""Security primitives: Argon2 password hashing, CSPRNG tokens, CSRF verification,
safe path checks, and lightweight sliding-window rate limiting.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError

_ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)

# TODO(security): Implement leaked password checking (k-anonymity offline wordlist) if deployed beyond single-host local use.
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def validate_password_strength(password: str) -> tuple[bool, str]:
    if not isinstance(password, str):
        return False, "Password harus berupa teks."
    if len(password) < MIN_PASSWORD_LENGTH:
        return False, f"Password minimal {MIN_PASSWORD_LENGTH} karakter (disarankan 12+)."
    if len(password) > MAX_PASSWORD_LENGTH:
        return False, f"Password maksimal {MAX_PASSWORD_LENGTH} karakter."
    if password.strip() == "":
        return False, "Password tidak boleh hanya berisi spasi."
    return True, ""


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password_hash: str, candidate: str) -> bool:
    try:
        return _ph.verify(password_hash, candidate)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_equals(left: str, right: str) -> bool:
    if not left or not right:
        return False
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def resolve_safe_child_path(base_dir: Path, relative_name: str) -> Path:
    """Resolve a filename inside base_dir strictly preventing path traversal
    and partial prefix matching bypasses (e.g. /sandbox-evil vs /sandbox).
    """
    base = base_dir.resolve()
    cleaned = Path(relative_name).name
    if not cleaned or cleaned in {".", ".."}:
        raise ValueError("Invalid filename.")
    candidate = (base / cleaned).resolve()
    base_prefix = str(base) + ("\\" if "\\" in str(base) else "/")
    if not str(candidate).startswith(base_prefix):
        raise ValueError("Path escapes allowed directory.")
    return candidate


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


class SlidingWindowRateLimiter:
    """Simple thread-safe in-memory rate limiter suitable for single-host FastAPI."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= limit:
                return False
            dq.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter()
