import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, ShieldCheck } from 'lucide-react';
import { Badge, Button, Card, MockDataBanner, SectionHeader } from '../components/ui/Primitives';
import { parseAuthLog } from '../lib/authLog';

const SAMPLE_AUTH_LOG = [
  '# Synthetic auth.log; RFC 5737 TEST-NET-3 source is documentation-only.',
  'Dec 22 09:11:58 ubuntu-lab sshd[4098]: Invalid user test from 203.0.113.45 port 52408',
  'Dec 22 09:12:01 ubuntu-lab sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 52411 ssh2',
  'Dec 22 09:12:03 ubuntu-lab sshd[4104]: Failed password for root from 203.0.113.45 port 52412 ssh2',
  'Dec 22 09:12:05 ubuntu-lab sshd[4106]: Failed password for root from 203.0.113.45 port 52415 ssh2',
  'Dec 22 09:12:07 ubuntu-lab sshd[4109]: Failed password for invalid user ubuntu from 203.0.113.45 port 52420 ssh2',
  'Dec 22 09:12:09 ubuntu-lab sshd[4111]: Failed password for invalid user pi from 203.0.113.45 port 52424 ssh2',
  'Dec 22 09:13:10 ubuntu-lab sshd[4120]: Accepted publickey for nexus-admin from 10.10.20.100 port 51204 ssh2',
].join('\n');

const MITRE_ITEMS = [
  { id: 'T1110', tactic: 'Credential Access', name: 'Brute Force', coverage: 'SOC-2088 / LAB-SEC-001' },
  { id: 'T1046', tactic: 'Discovery', name: 'Network Service Discovery', coverage: 'Authorized lab subnet only' },
  { id: 'T1190', tactic: 'Initial Access', name: 'Exploit Public-Facing App', coverage: 'OWASP Juice Shop / WebGoat (isolated)' },
  { id: 'T1078', tactic: 'Defense Evasion / Persistence', name: 'Valid Accounts', coverage: 'Auth log triage & least privilege' },
];

export function CybersecurityPage() {
  const [query, setQuery] = useState('');
  const [kindFilter, setKindFilter] = useState('all');
  const [scopeAcknowledged, setScopeAcknowledged] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  const events = useMemo(() => parseAuthLog(SAMPLE_AUTH_LOG), []);
  const filteredEvents = events.filter((event) => {
    const matchesKind = kindFilter === 'all' || event.kind === kindFilter;
    const matchesText = `${event.username ?? ''} ${event.sourceIp ?? ''} ${event.message}`.toLowerCase().includes(query.toLowerCase());
    return matchesKind && matchesText;
  });
  const failedEvents = events.filter((event) => event.kind === 'failed');
  const sourceCounts = new Map<string, number>();
  failedEvents.forEach((event) => {
    if (event.sourceIp) sourceCounts.set(event.sourceIp, (sourceCounts.get(event.sourceIp) ?? 0) + 1);
  });
  const topSource = [...sourceCounts.entries()].sort((a, b) => b[1] - a[1])[0];

  return (
    <div>
      <SectionHeader
        title="Cybersecurity Center"
        subtitle="Fondasi seimbang Blue Team/SOC/IR, Web Security (OWASP), dan latihan Red Team terkendali hanya di lab terisolasi."
      />

      <MockDataBanner note="Dataset auth.log sintetis lokal; tidak ada koneksi atau telemetri eksternal." />

      <div className="mb-5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-100">
        <div className="flex items-start gap-2.5">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" aria-hidden="true" />
          <p className="text-xs leading-relaxed">
            <strong>Aturan Keselamatan Wajib:</strong> Semua materi ofensif, enumerasi, dan pengujian kerentanan hanya boleh dilakukan pada target lokal yang sengaja rentan dan terisolasi (mis. OWASP Juice Shop, WebGoat, DVWA pada VM privat). Dilarang memindai atau menguji sistem pihak ketiga.
          </p>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold">Blue Team: Auth Log Triage Workspace</h2>
            <Badge tone="accent">Dataset lokal sintetis</Badge>
          </div>
          <div className="mb-3 grid gap-2 sm:grid-cols-3">
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3"><div className="text-xs text-nexus-muted">Failed / invalid</div><div className="text-lg font-semibold text-amber-300">{failedEvents.length}</div></div>
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3"><div className="text-xs text-nexus-muted">Accepted login</div><div className="text-lg font-semibold text-emerald-300">{events.filter((event) => event.kind === 'accepted').length}</div></div>
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3"><div className="text-xs text-nexus-muted">Frequent source</div><div className="font-mono text-sm text-sky-300">{topSource ? `${topSource[0]} (${topSource[1]})` : '—'}</div></div>
          </div>
          <div className="mb-3 flex flex-col gap-2 sm:flex-row">
            <label className="sr-only" htmlFor="auth-log-search">Search auth log</label>
            <input id="auth-log-search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter user, source IP, or message" className="min-w-0 flex-1 rounded-lg border border-nexus-border bg-nexus-bg px-3 py-2 text-sm text-nexus-text" />
            <label className="sr-only" htmlFor="auth-log-kind">Filter event type</label>
            <select id="auth-log-kind" value={kindFilter} onChange={(event) => setKindFilter(event.target.value)} className="rounded-lg border border-nexus-border bg-nexus-bg px-3 py-2 text-sm text-nexus-text">
              <option value="all">All events</option><option value="failed">Failed / invalid</option><option value="accepted">Accepted login</option><option value="other">Other / unparsed</option>
            </select>
          </div>
          <div className="overflow-x-auto rounded-lg border border-nexus-border">
            <table className="w-full min-w-[720px] text-left text-xs">
              <thead className="border-b border-nexus-border bg-nexus-bg/80 text-nexus-muted"><tr><th className="px-3 py-2">Timestamp</th><th>Event</th><th>User</th><th>Source</th><th>Message</th></tr></thead>
              <tbody className="divide-y divide-nexus-border/60">{filteredEvents.map((event) => <tr key={event.id}><td className="px-3 py-2 font-mono">{event.timestamp || '—'}</td><td><Badge tone={event.kind === 'failed' ? 'warn' : event.kind === 'accepted' ? 'ok' : 'default'}>{event.kind}</Badge></td><td>{event.username ?? '—'}</td><td className="font-mono">{event.sourceIp ?? '—'}</td><td className="max-w-sm truncate pr-3" title={event.message}>{event.message}</td></tr>)}</tbody>
            </table>
          </div>
          <p className="mt-2 text-xs text-nexus-muted">{filteredEvents.length} dari {events.length} baris event. Source {topSource?.[0] ?? '—'} muncul pada {topSource?.[1] ?? 0} failed/invalid events.</p>
          <label className="mt-3 flex items-start gap-2 text-xs text-nexus-muted"><input type="checkbox" checked={scopeAcknowledged} onChange={(event) => { setScopeAcknowledged(event.target.checked); setReviewed(false); }} className="mt-0.5 h-4 w-4" /><span>Saya mengonfirmasi analisis ini memakai dataset sintetis lokal untuk tujuan defensif; tidak ada autentikasi atau pemindaian aktif.</span></label>
          <Button className="mt-3" variant="secondary" disabled={!scopeAcknowledged} onClick={() => setReviewed(true)}>Tandai triage ditinjau</Button>
          {reviewed && <p role="status" className="mt-2 text-xs text-emerald-300">Triage ditinjau di sesi ini. Belum disimpan sebagai evidence.</p>}
          <p className="mt-3 text-xs text-nexus-muted">IP `203.0.113.45` adalah alamat dokumentasi aman (RFC 5737), bukan IP publik nyata.</p>
          <Link to="/labs/soc-ssh-bruteforce-triage" className="mt-3 inline-flex text-sm font-medium text-sky-400 hover:underline">Buka Lab Triage →</Link>
        </Card>

        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold">MITRE ATT&amp;CK Mapping (Baseline)</h2>
            <ShieldCheck className="h-4 w-4 text-emerald-400" aria-hidden="true" />
          </div>
          <div className="space-y-2.5">
            {MITRE_ITEMS.map((item) => (
              <div key={item.id} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3">
                <div className="flex items-center justify-between gap-2"><span className="font-mono text-xs font-semibold text-sky-300">{item.id}</span><Badge>{item.tactic}</Badge></div>
                <div className="mt-1 text-sm font-medium text-nexus-text">{item.name}</div>
                <div className="text-xs text-nexus-muted">{item.coverage}</div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
