export type AuthEventKind = 'failed' | 'accepted' | 'other' | 'unparsed';

export interface AuthLogEvent {
  id: number;
  timestamp: string;
  host: string;
  pid: string;
  kind: AuthEventKind;
  username: string | null;
  sourceIp: string | null;
  sourcePort: string | null;
  message: string;
  raw: string;
}

const SYSLOG_LINE = /^(?<timestamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+(?<host>\S+)\s+sshd\[(?<pid>\d+)\]:\s+(?<message>.*)$/;

export function parseAuthLog(input: string): AuthLogEvent[] {
  return input.split(/\r?\n/).flatMap((raw, id) => {
    if (!raw.trim() || raw.startsWith('#')) return [];
    const match = SYSLOG_LINE.exec(raw);
    if (!match?.groups) {
      return [{ id, timestamp: '', host: '', pid: '', kind: 'other' as const, username: null, sourceIp: null, sourcePort: null, message: 'Format baris tidak dikenali', raw }];
    }
    const message = match.groups.message;
    const kind: AuthEventKind = message.startsWith('Accepted ') ? 'accepted' : /^(Failed password|Invalid user)/.test(message) ? 'failed' : 'other';
    const userMatch = /(?:for (?:invalid user )?|Invalid user )(\S+)/.exec(message);
    const sourceMatch = /from ([\d.]+) port (\d+)/.exec(message);
    return [{
      id,
      timestamp: match.groups.timestamp,
      host: match.groups.host,
      pid: match.groups.pid,
      kind,
      username: userMatch?.[1] ?? null,
      sourceIp: sourceMatch?.[1] ?? null,
      sourcePort: sourceMatch?.[2] ?? null,
      message,
      raw,
    }];
  });
}
