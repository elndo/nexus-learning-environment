import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, ShieldCheck } from 'lucide-react';
import { Badge, Button, Card, MockDataBanner, SectionHeader } from '../components/ui/Primitives';
import { parseAuthLog, type AuthLogEvent } from '../lib/authLog';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';
import { IncidentResponseWorkspace } from './IncidentResponseWorkspace';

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
  const { user, backendOnline } = useAuth();
  const [query, setQuery] = useState('');
  const [kindFilter, setKindFilter] = useState('all');
  const [scopeAcknowledged, setScopeAcknowledged] = useState(false);
  const [events, setEvents] = useState<AuthLogEvent[]>(() => parseAuthLog(SAMPLE_AUTH_LOG));
  const [alerts, setAlerts] = useState<Array<{ alert_id: string; title: string; severity: string; reasoning: string; mitre_candidates: Array<{ technique_id: string; name: string; confidence: string; reference_url: string; source_version: string; source_last_modified: string }> }>>([]);
  const [history, setHistory] = useState<Array<{ id: number; alert_id: string; severity: string; analyst_assessment: string; mitre_assessment: string; created_at: string }>>([]);
  const [notes, setNotes] = useState('');
  const [assessment, setAssessment] = useState('potential');
  const [mitreAssessment, setMitreAssessment] = useState('possible');
  const [selectedAlert, setSelectedAlert] = useState('');
  const [selectedTriage, setSelectedTriage] = useState<{ id: number; analyst_notes: string; evidence_events: Array<{ timestamp: string; username: string | null; source_ip: string | null; message: string }> } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    if (!backendOnline) return;
    let active = true;
    void apiRequest<{ events: Array<{ event_id: string; timestamp: string | null; host: string | null; pid: string | null; kind: string; username: string | null; source_ip: string | null; source_port: string | null; message: string; raw: string }>; alerts: typeof alerts }>('/api/security/datasets/auth-ssh-bruteforce-v1')
      .then((data) => {
        if (!active) return;
        setEvents(data.events.map((event, index) => ({ id: index, timestamp: event.timestamp ?? '', host: event.host ?? '', pid: event.pid ?? '', kind: event.kind === 'auth_failure' ? 'failed' : event.kind === 'accepted_login' ? 'accepted' : 'other', username: event.username, sourceIp: event.source_ip, sourcePort: event.source_port, message: event.message, raw: event.raw })));
        setAlerts(data.alerts);
        setSelectedAlert(data.alerts[0]?.alert_id ?? '');
      })
      .catch(() => { if (active) setError('Dataset backend tidak dapat dimuat; menampilkan preview lokal.'); });
    return () => { active = false; };
  }, [backendOnline]);

  useEffect(() => {
    if (!backendOnline || !user) return;
    void apiRequest<typeof history>('/api/security/triages').then(setHistory).catch(() => setError('Riwayat triase gagal dimuat.'));
  }, [backendOnline, user]);

  const saveTriage = async () => {
    if (!user || !backendOnline || !scopeAcknowledged || !selectedAlert) return;
    setBusy(true); setError(''); setSuccess('');
    try {
      await apiRequest('/api/security/triages', { method: 'POST', body: JSON.stringify({ dataset_code: 'auth-ssh-bruteforce-v1', alert_id: selectedAlert, scope_acknowledged: true, analyst_assessment: assessment, mitre_assessment: mitreAssessment, analyst_notes: notes }) });
      setHistory(await apiRequest<typeof history>('/api/security/triages'));
      setSuccess('Hasil triase tersimpan dan dapat dibuka kembali dari riwayat akun ini.');
    } catch (err) { setError(err instanceof Error ? err.message : 'Triase gagal disimpan.'); }
    finally { setBusy(false); }
  };

  const openTriage = async (id: number) => {
    setError('');
    try { setSelectedTriage(await apiRequest<typeof selectedTriage>(`/api/security/triages/${id}`)); }
    catch (err) { setError(err instanceof Error ? err.message : 'Triase gagal dibuka.'); }
  };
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
          <label className="mt-3 flex items-start gap-2 text-xs text-nexus-muted"><input type="checkbox" checked={scopeAcknowledged} onChange={(event) => setScopeAcknowledged(event.target.checked)} className="mt-0.5 h-4 w-4" /><span>Saya mengonfirmasi analisis ini memakai dataset sintetis lokal untuk tujuan defensif; tidak ada autentikasi atau pemindaian aktif.</span></label>
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            <label className="text-xs text-nexus-muted">Alert<select aria-label="Alert" value={selectedAlert} onChange={(event) => setSelectedAlert(event.target.value)} className="mt-1 w-full rounded-lg border border-nexus-border bg-nexus-bg px-2 py-2 text-nexus-text">{alerts.map((alert) => <option key={alert.alert_id} value={alert.alert_id}>{alert.severity.toUpperCase()} — {alert.title}</option>)}</select></label>
            <label className="text-xs text-nexus-muted">Assessment<select aria-label="Assessment" value={assessment} onChange={(event) => setAssessment(event.target.value)} className="mt-1 w-full rounded-lg border border-nexus-border bg-nexus-bg px-2 py-2 text-nexus-text"><option value="potential">Potentially suspicious</option><option value="not_supported">Not supported by evidence</option><option value="inconclusive">Inconclusive</option></select></label>
            <label className="text-xs text-nexus-muted">T1110 mapping<select aria-label="T1110 mapping" value={mitreAssessment} onChange={(event) => setMitreAssessment(event.target.value)} className="mt-1 w-full rounded-lg border border-nexus-border bg-nexus-bg px-2 py-2 text-nexus-text"><option value="possible">Possible</option><option value="not_indicated">Not indicated</option><option value="needs_review">Needs review</option></select></label>
            <label className="text-xs text-nexus-muted">Analyst notes<textarea aria-label="Analyst notes" value={notes} onChange={(event) => setNotes(event.target.value)} maxLength={8000} rows={2} className="mt-1 w-full rounded-lg border border-nexus-border bg-nexus-bg px-2 py-2 text-nexus-text" /></label>
          </div>
          <Button className="mt-3" variant="secondary" disabled={!scopeAcknowledged || !user || !backendOnline || !selectedAlert || busy} onClick={() => void saveTriage()}>{busy ? 'Menyimpan…' : 'Simpan hasil triase'}</Button>
          {!user && <p className="mt-2 text-xs text-nexus-muted">Login diperlukan untuk menyimpan triase. <Link to="/login" className="text-sky-400 hover:underline">Login</Link></p>}
          {!backendOnline && <p className="mt-2 text-xs text-amber-300">Backend offline: preview tersedia, penyimpanan dinonaktifkan.</p>}
          {success && <p role="status" className="mt-2 text-xs text-emerald-300">{success}</p>}
          {error && <p role="alert" className="mt-2 text-xs text-rose-300">{error}</p>}
          {alerts.map((alert) => <div key={alert.alert_id} className="mt-3 rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-xs"><div className="flex items-center gap-2"><Badge tone="warn">{alert.severity}</Badge><strong>{alert.title}</strong></div><p className="mt-2 text-nexus-muted">{alert.reasoning}</p>{alert.mitre_candidates.map((candidate) => <p key={candidate.technique_id} className="mt-1">Possible mapping: <a className="text-sky-400 underline" href={candidate.reference_url} target="_blank" rel="noreferrer">{candidate.technique_id} {candidate.name}</a> (confidence {candidate.confidence}; ATT&amp;CK {candidate.source_version}, verified {candidate.source_last_modified})</p>)}</div>)}
          {user && <div className="mt-4 border-t border-nexus-border pt-3"><h3 className="text-sm font-semibold">Riwayat triase tersimpan</h3>{history.length ? <ul className="mt-2 space-y-1">{history.map((item) => <li key={item.id}><button className="text-left text-xs text-sky-300 hover:underline" onClick={() => void openTriage(item.id)}>#{item.id} · {item.severity} · {item.analyst_assessment} · {new Date(item.created_at).toLocaleString()}</button></li>)}</ul> : <p className="mt-1 text-xs text-nexus-muted">Belum ada triase tersimpan.</p>}{selectedTriage && <div className="mt-3 rounded-lg border border-nexus-border p-3 text-xs"><strong>Triase #{selectedTriage.id}</strong><p className="mt-1">{selectedTriage.analyst_notes || 'Tidak ada catatan.'}</p><p className="mt-2">Evidence tersimpan: {selectedTriage.evidence_events.length} event</p></div>}</div>}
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
      <IncidentResponseWorkspace />
    </div>
  );
}
