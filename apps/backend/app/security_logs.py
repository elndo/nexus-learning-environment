"""Bounded parsers for explicitly supported local security log formats."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from datetime import datetime, timezone
from pathlib import PurePosixPath

MAX_LOG_LINES = 10_000
MAX_LINE_CHARS = 4_096
PREVIEW_EVENT_LIMIT = 50
SYSLOG_LINE = re.compile(
    r"^(?P<stamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+(?P<program>[A-Za-z0-9_.-]+)(?:\[(?P<pid>\d+)\])?:\s+(?P<message>.*)$"
)
AUTH_FAILURE = re.compile(r"^(?:Invalid user |Failed password )")
USERNAME = re.compile(r"(?:for (?:invalid user )?|Invalid user )([A-Za-z0-9_.@-]+)")
SOURCE = re.compile(r"from ([0-9a-fA-F:.]+) port (\d+)")
JSON_EVENT_TYPES = {"auth_failure", "accepted_login", "other", "network", "security"}


class LogImportError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _normalise_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def _safe_display_filename(filename: str) -> tuple[str, str]:
    leaf = filename.replace("\\", "/").split("/")[-1]
    leaf = "".join(char for char in leaf if char.isprintable() and char not in {"\x00", "\r", "\n"})
    leaf = leaf.strip(" .")[:255] or "uploaded-log"
    return leaf, PurePosixPath(leaf).suffix.lower()


def _parse_jsonl(line: str, line_number: int) -> dict:
    payload = json.loads(line)
    if not isinstance(payload, dict):
        raise ValueError("JSON event must be an object")
    timestamp = payload.get("timestamp")
    event_type = payload.get("event_type")
    message = payload.get("message")
    if not isinstance(timestamp, str) or not isinstance(event_type, str) or not isinstance(message, str):
        raise ValueError("timestamp, event_type, and message string fields are required")
    if event_type not in JSON_EVENT_TYPES or len(message) > MAX_LINE_CHARS:
        raise ValueError("unsupported event_type or message length")
    try:
        parsed_time = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp must be ISO-8601") from exc
    source_ip = payload.get("source_ip")
    if source_ip is not None:
        if not isinstance(source_ip, str):
            raise ValueError("source_ip must be a string")
        try:
            source_ip = str(ipaddress.ip_address(source_ip))
        except ValueError as exc:
            raise ValueError("source_ip is not a valid IP address") from exc
    username = payload.get("username")
    host = payload.get("host", "")
    if username is not None and (not isinstance(username, str) or len(username) > 128):
        raise ValueError("username must be a short string")
    if not isinstance(host, str) or len(host) > 255:
        raise ValueError("host must be a short string")
    return {
        "event_id": f"log-{line_number:06d}",
        "timestamp": _normalise_timestamp(parsed_time),
        "host": host,
        "pid": None,
        "kind": event_type,
        "username": username,
        "source_ip": source_ip,
        "source_port": None,
        "message": message,
        "raw": line,
    }


def _parse_syslog(line: str, line_number: int, year: int) -> dict | None:
    match = SYSLOG_LINE.fullmatch(line)
    if match is None:
        return None
    groups = match.groupdict()
    stamp = datetime.strptime(
        f"{groups['stamp']} {year}", "%b %d %H:%M:%S %Y"
    ).replace(tzinfo=timezone.utc)
    message = groups["message"]
    if groups["program"].lower() == "sshd" and message.startswith("Accepted "):
        kind = "accepted_login"
    elif groups["program"].lower() == "sshd" and AUTH_FAILURE.match(message):
        kind = "auth_failure"
    else:
        kind = "other"
    username_match = USERNAME.search(message)
    source_match = SOURCE.search(message)
    source_ip = source_match.group(1) if source_match else None
    if source_ip:
        try:
            source_ip = str(ipaddress.ip_address(source_ip))
        except ValueError:
            source_ip = None
    return {
        "event_id": f"log-{line_number:06d}",
        "timestamp": _normalise_timestamp(stamp),
        "host": groups["host"],
        "pid": groups["pid"],
        "kind": kind,
        "username": username_match.group(1) if username_match else None,
        "source_ip": source_ip,
        "source_port": source_match.group(2) if source_match else None,
        "message": message,
        "raw": line,
    }


def parse_uploaded_log(content: bytes, filename: str, max_bytes: int) -> dict:
    display_name, extension = _safe_display_filename(filename)
    if extension not in {".log", ".txt", ".jsonl", ".ndjson"}:
        raise LogImportError("unsupported_extension", "Format file tidak didukung. Gunakan .log/.txt (syslog/auth.log) atau .jsonl/.ndjson.")
    if not content:
        raise LogImportError("empty_file", "File log kosong.")
    if len(content) > max_bytes:
        raise LogImportError("file_too_large", f"Ukuran file melewati batas {max_bytes} byte.")
    if b"\x00" in content:
        raise LogImportError("binary_content", "File berisi byte NUL dan tidak diterima sebagai teks.")
    try:
        text = content.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise LogImportError("invalid_encoding", "Encoding harus UTF-8 atau UTF-8 dengan BOM.") from exc
    lines = text.splitlines()
    if len(lines) > MAX_LOG_LINES:
        raise LogImportError("too_many_lines", f"Jumlah baris melewati batas {MAX_LOG_LINES}.")
    if any(len(line) > MAX_LINE_CHARS for line in lines):
        raise LogImportError("line_too_long", f"Panjang setiap baris dibatasi {MAX_LINE_CHARS} karakter.")
    if any(ord(char) < 32 and char not in "\t\r\n" for char in text):
        raise LogImportError("control_character", "File memuat karakter kontrol yang tidak didukung.")

    entries = [(number, line.strip()) for number, line in enumerate(lines, 1) if line.strip() and not line.lstrip().startswith("#")]
    if not entries:
        raise LogImportError("no_events", "File tidak memuat baris event yang dapat diproses.")
    events: list[dict] = []
    unparsed = 0
    source_format = "jsonl" if extension in {".jsonl", ".ndjson"} else "syslog"
    if source_format == "jsonl":
        for line_number, line in entries:
            try:
                events.append(_parse_jsonl(line, line_number))
            except (json.JSONDecodeError, ValueError):
                events.append({"event_id": f"log-{line_number:06d}", "timestamp": None, "host": "", "pid": None, "kind": "unparsed", "username": None, "source_ip": None, "source_port": None, "message": "JSONL record does not match the supported NEXUS event schema", "raw": line})
                unparsed += 1
    else:
        parsed_any = False
        for line_number, line in entries:
            try:
                event = _parse_syslog(line, line_number, datetime.now(timezone.utc).year)
            except ValueError:
                event = None
            if event is None:
                events.append({"event_id": f"log-{line_number:06d}", "timestamp": None, "host": "", "pid": None, "kind": "unparsed", "username": None, "source_ip": None, "source_port": None, "message": "Line does not match the supported RFC3164-style syslog grammar", "raw": line})
                unparsed += 1
            else:
                parsed_any = True
                if event["kind"] in {"auth_failure", "accepted_login"}:
                    source_format = "linux_authlog"
                events.append(event)
        if not parsed_any:
            raise LogImportError("unsupported_format", "Tidak ditemukan baris yang cocok dengan grammar syslog/auth.log RFC3164 yang didukung.")

    if not any(event["kind"] != "unparsed" for event in events):
        raise LogImportError("unsupported_format", "Tidak ditemukan event yang cocok dengan schema JSONL NEXUS yang didukung.")
    events.sort(key=lambda event: (event["timestamp"] is None, event["timestamp"] or "", event["event_id"]))
    counts: dict[str, int] = {}
    for event in events:
        counts[event["kind"]] = counts.get(event["kind"], 0) + 1
    return {
        "original_filename": display_name,
        "source_format": source_format,
        "size_bytes": len(content),
        "sha256_checksum": hashlib.sha256(content).hexdigest(),
        "line_count": len(lines),
        "event_count": len(events),
        "unparsed_count": unparsed,
        "summary": counts,
        "events": events,
        "preview_events": events[:PREVIEW_EVENT_LIMIT],
    }
