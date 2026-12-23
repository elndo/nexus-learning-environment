# NEXUS local security log import

## Supported formats

The importer deliberately supports only these bounded text formats:

1. **Linux `auth.log` and RFC 3164-style syslog** with records matching `Mmm dd HH:MM:SS host program[optional-pid]: message`. For SSH authentication records, the parser classifies `sshd` `Failed password`, `Invalid user`, and `Accepted ...` lines. Other matching syslog programs are retained as `other` events. A file may contain malformed lines; these remain visible as `unparsed` records when at least one line matches the supported grammar.
2. **NEXUS JSON Lines (`.jsonl`, `.ndjson`)**. Each non-comment record must be a JSON object with string fields `timestamp`, `event_type`, and `message`. `timestamp` must be ISO-8601; a missing zone is interpreted as UTC. Optional fields: `host` (string, max 255 characters), `username` (string, max 128), and `source_ip` (valid IPv4 or IPv6). Supported `event_type` values are `auth_failure`, `accepted_login`, `other`, `network`, and `security`.

CSV, JSON arrays, RFC 5424 structured-data syntax, journald exports, Windows Event XML/EVTX, arbitrary JSON schemas, multiline events, and binary captures are not supported. The importer does not guess their meaning.

## Bounds and timestamp behavior

- Extensions: `.log`, `.txt`, `.jsonl`, `.ndjson`.
- Maximum request body: configured `NEXUS_MAX_SECURITY_LOG_BYTES` plus multipart overhead; default file limit 2 MiB. Requests without `Content-Length` are rejected before parsing.
- UTF-8 and UTF-8 with BOM only; NUL and unsupported control characters are rejected.
- Maximum 10,000 lines and 4,096 characters per line.
- Preview returns at most 50 events. Dataset detail may return the complete bounded dataset.
- JSONL times are converted to UTC ISO-8601 with `Z`.
- RFC 3164 omits year and timezone. NEXUS assigns the import machine's current UTC year and interprets the wall-clock time as UTC; preserve the original line as evidence and account for this assumption during analysis.
- Events with invalid syntax in a mixed file are retained as `unparsed`, without inferred timestamp or fields.

## Storage and access

Preview parses the uploaded bytes without writing a file. Confirmed imports are stored under the local evidence directory's `security-logs` child using a UUID-generated `.log` storage name. The submitted filename is reduced to a display-only basename; it is never used as a storage path. Content is treated as data and is never executed.

The database stores owner, display filename, detected format, size, SHA-256, line/event counts, and kind summary. Dataset list/detail/export and SOC triage require an authenticated owner. Dataset reads are size-bounded and verify stored size and checksum. Imported dataset event IDs are stable by source line (`log-000001`, etc.) within that dataset. SOC triage stores alert and evidence snapshots, so later file changes cannot silently rewrite an existing triage.

## Alerting limits

The current educational detector groups SSH authentication failures by valid parsed source IP and looks for a maximum 10-minute window. It emits an alert at three or more events (medium 3–4, high 5–9, critical 10+). This is a training heuristic, not a determination of malicious intent or compromise. JSONL records can participate only when they use the supported `auth_failure` type and a valid `source_ip`.
