import { useCallback, useEffect, useMemo, useState } from 'react';
import { apiDownload, apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { Badge, Button, Card } from '../components/ui/Primitives';

type TriageRow = { id: number; alert_id: string; severity: string; analyst_assessment: string; created_at: string };
type ChecklistItem = { id: number; label: string; required: boolean; is_checked: boolean; analyst_claim: string };
type IncidentStage = { code: string; label: string; goal: string; is_current: boolean; checklist: ChecklistItem[] };
type IncidentRow = { id: number; title: string; severity: string; priority: string; status: string; current_stage: string; source_triage_id: number; source_alert_id: string };
type IncidentDetail = IncidentRow & {
  description: string;
  source_alert: { title?: string; reasoning?: string; alert_id?: string };
  stages: IncidentStage[];
  timeline: Array<{ id: number; stage: string; title: string; event_type: string; description: string; occurred_at: string }>;
  evidence: Array<{ id: number; stage: string; source_type: string; source_reference: string; title: string; evidence: Record<string, unknown> }>;
  notes: Array<{ id: number; stage: string | null; note_kind: string; body: string }>;
  investigation_findings: string;
  assessment: Array<{ criterion_code: string; criterion_label: string; score: number; feedback: string }>;
};

const STAGE_CODES = ['detection', 'triage', 'investigation', 'containment', 'eradication', 'recovery', 'lessons_learned'];
const RUBRIC = [
  ['classification', 'Ketepatan klasifikasi'], ['investigation', 'Kualitas investigasi'],
  ['evidence', 'Kualitas evidence'], ['containment', 'Ketepatan containment'],
  ['recovery', 'Verifikasi recovery'], ['lessons', 'Lessons learned'],
] as const;

export function IncidentResponseWorkspace() {
  const { user, backendOnline } = useAuth();
  const [incidents, setIncidents] = useState<IncidentRow[]>([]);
  const [triages, setTriages] = useState<TriageRow[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<IncidentDetail | null>(null);
  const [claims, setClaims] = useState<Record<number, string>>({});
  const [completion, setCompletion] = useState('');
  const [selectedTarget, setSelectedTarget] = useState('');
  const [executionType, setExecutionType] = useState('simulated');
  const [skipReason, setSkipReason] = useState('');
  const [exceptionReason, setExceptionReason] = useState('');
  const [note, setNote] = useState('');
  const [findings, setFindings] = useState('');
  const [scores, setScores] = useState<Record<string, number>>({});
  const [report, setReport] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const loadAll = useCallback(async () => {
    if (!backendOnline || !user) return;
    const [incidentRows, triageRows] = await Promise.all([
      apiRequest<IncidentRow[]>('/api/incidents'),
      apiRequest<TriageRow[]>('/api/security/triages'),
    ]);
    setIncidents(incidentRows);
    setTriages(triageRows);
  }, [backendOnline, user]);

  const openIncident = useCallback(async (id: number) => {
    setError('');
    const body = await apiRequest<IncidentDetail>(`/api/incidents/${id}`);
    setSelectedId(id);
    setDetail(body);
    setFindings(body.investigation_findings);
    setScores(Object.fromEntries(body.assessment.map((item) => [item.criterion_code, item.score])));
    setSelectedTarget('');
    setReport(null);
  }, []);

  useEffect(() => {
    void loadAll().catch((err: unknown) => setError(err instanceof Error ? err.message : 'Incident gagal dimuat.'));
  }, [loadAll]);

  useEffect(() => {
    if (selectedId !== null) void openIncident(selectedId).catch((err: unknown) => setError(err instanceof Error ? err.message : 'Incident gagal dibuka.'));
  }, [openIncident, selectedId]);

  const runAction = async (action: () => Promise<void>, success: string) => {
    setBusy(true); setError(''); setMessage('');
    try { await action(); setMessage(success); }
    catch (err) { setError(err instanceof Error ? err.message : 'Operasi incident gagal.'); }
    finally { setBusy(false); }
  };

  const refreshSelected = async () => {
    await loadAll();
    if (selectedId !== null) await openIncident(selectedId);
  };

  const createFromTriage = async (triage: TriageRow) => runAction(async () => {
    const created = await apiRequest<IncidentDetail>('/api/incidents/from-triage', { method: 'POST', body: JSON.stringify({ triage_id: triage.id, title: `SOC incident: ${triage.alert_id}`, description: 'Created from a persisted SOC triage. Operational impact remains under investigation.', priority: triage.severity === 'critical' ? 'p1' : triage.severity === 'high' ? 'p2' : 'p3' }) });
    setSelectedId(created.id); setDetail(created); await loadAll();
  }, 'Incident dibuat dari triage dan evidence alert tersalin.');

  const saveChecklist = async (item: ChecklistItem) => runAction(async () => {
    await apiRequest(`/api/incidents/${selectedId}/checklist/${item.id}`, { method: 'PATCH', body: JSON.stringify({ is_checked: !item.is_checked, analyst_claim: claims[item.id] ?? item.analyst_claim }) });
    await refreshSelected();
  }, 'Checklist diperbarui. Catatan ini adalah klaim analis, bukan verifikasi otomatis.');

  const nextStage = detail ? STAGE_CODES[STAGE_CODES.indexOf(detail.current_stage) + 1] : undefined;
  const stageIndex = detail ? STAGE_CODES.indexOf(detail.current_stage) : 0;
  const targetStage = selectedTarget || nextStage;
  const currentStage = detail?.stages.find((stage) => stage.is_current);
  const checkedCount = currentStage?.checklist.filter((item) => item.is_checked).length ?? 0;
  const requiredCount = currentStage?.checklist.filter((item) => item.required).length ?? 0;
  const canClose = detail?.current_stage === 'lessons_learned' && detail.status !== 'closed';
  const alreadyCreated = useMemo(() => new Set(incidents.map((item) => item.source_triage_id)), [incidents]);

  if (!backendOnline) return <Card><h2 className="font-semibold">Incident Response Workflow</h2><p className="mt-2 text-sm text-nexus-muted">Hubungkan backend lokal untuk membuka dan menyimpan incident.</p></Card>;
  if (!user) return <Card><h2 className="font-semibold">Incident Response Workflow</h2><p className="mt-2 text-sm text-nexus-muted">Login diperlukan. Seluruh incident disimpan dan diisolasi per akun.</p></Card>;

  return <section className="mt-6 space-y-4" aria-label="Incident Response Workflow">
    <div><h2 className="text-lg font-semibold">Incident Response Workflow</h2><p className="text-sm text-nexus-muted">Detection sampai Lessons Learned · data dan transisi tersimpan di backend lokal.</p></div>
    {error && <p role="alert" className="rounded border border-rose-500/40 p-3 text-sm text-rose-300">{error}</p>}
    {message && <p role="status" className="rounded border border-emerald-500/40 p-3 text-sm text-emerald-300">{message}</p>}
    <div className="grid gap-4 lg:grid-cols-[minmax(240px,0.8fr)_minmax(0,2fr)]">
      <Card>
        <h3 className="font-semibold">Incident dashboard</h3>
        <div className="mt-3 space-y-2">{incidents.map((incident) => <button key={incident.id} onClick={() => setSelectedId(incident.id)} className={`w-full rounded-lg border p-3 text-left ${selectedId === incident.id ? 'border-sky-400 bg-sky-500/10' : 'border-nexus-border bg-nexus-bg/50'}`}><div className="flex items-center justify-between gap-2"><span className="text-sm font-medium">#{incident.id} {incident.title}</span><Badge tone={incident.severity === 'critical' || incident.severity === 'high' ? 'warn' : 'accent'}>{incident.severity}</Badge></div><div className="mt-1 text-xs text-nexus-muted">{incident.current_stage.replace('_', ' ')} · {incident.priority.toUpperCase()} · {incident.status}</div></button>)}</div>
        <h4 className="mt-5 text-sm font-semibold">Create from saved SOC triage</h4>
        <div className="mt-2 space-y-2">{triages.map((triage) => <div key={triage.id} className="flex items-center justify-between gap-2 rounded border border-nexus-border p-2 text-xs"><span>#{triage.id} {triage.alert_id} · {triage.severity}</span><Button disabled={busy || alreadyCreated.has(triage.id)} onClick={() => void createFromTriage(triage)}>{alreadyCreated.has(triage.id) ? 'Created' : 'Create'}</Button></div>)}{triages.length === 0 && <p className="text-xs text-nexus-muted">Simpan triage SOC terlebih dahulu untuk membuka incident.</p>}</div>
      </Card>

      {!detail ? <Card><p className="text-sm text-nexus-muted">Pilih incident atau buat dari saved triage.</p></Card> : <Card>
        <div className="flex flex-wrap items-start justify-between gap-3"><div><h3 className="text-base font-semibold">#{detail.id} {detail.title}</h3><p className="mt-1 text-xs text-nexus-muted">Source alert {detail.source_alert_id} · triage #{detail.source_triage_id}</p></div><div className="flex gap-2"><label className="text-xs">Severity<select aria-label="Incident severity" value={detail.severity} disabled={detail.status === 'closed'} onChange={(event) => void runAction(async () => { await apiRequest(`/api/incidents/${detail.id}`, { method: 'PATCH', body: JSON.stringify({ severity: event.target.value }) }); await refreshSelected(); }, 'Severity diperbarui.')} className="ml-1 rounded border border-nexus-border bg-nexus-bg p-1 text-nexus-text">{['low', 'medium', 'high', 'critical'].map((value) => <option key={value}>{value}</option>)}</select></label><label className="text-xs">Priority<select aria-label="Incident priority" value={detail.priority} disabled={detail.status === 'closed'} onChange={(event) => void runAction(async () => { await apiRequest(`/api/incidents/${detail.id}`, { method: 'PATCH', body: JSON.stringify({ priority: event.target.value }) }); await refreshSelected(); }, 'Priority diperbarui.')} className="ml-1 rounded border border-nexus-border bg-nexus-bg p-1 text-nexus-text">{['p1', 'p2', 'p3', 'p4'].map((value) => <option key={value}>{value}</option>)}</select></label></div></div>
        <div className="mt-4 grid gap-2 sm:grid-cols-7">{detail.stages.map((stage, index) => <div key={stage.code} className={`rounded border p-2 text-center text-xs ${stage.is_current ? 'border-sky-400 bg-sky-500/10 text-sky-200' : index < stageIndex ? 'border-emerald-500/40 text-emerald-300' : 'border-nexus-border text-nexus-muted'}`}><div>{index + 1}. {stage.label}</div></div>)}</div>
        <div className="mt-4 grid gap-4 xl:grid-cols-2">
          <div className="space-y-4">
            <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">{currentStage?.label}: {currentStage?.goal}</h4><p className="mt-1 text-xs text-nexus-muted">Progress checklist {checkedCount}/{requiredCount}. Completion claim and execution type are recorded separately from the checkboxes.</p><div className="mt-3 space-y-3">{currentStage?.checklist.map((item) => <div key={item.id} className="rounded border border-nexus-border/70 p-2"><label className="flex items-start gap-2 text-sm"><input type="checkbox" checked={item.is_checked} disabled={detail.status === 'closed' || busy} onChange={() => void saveChecklist(item)} /><span>{item.label}{item.required ? ' *' : ''}</span></label><input aria-label={`Analyst claim ${item.label}`} disabled={detail.status === 'closed'} value={claims[item.id] ?? item.analyst_claim} onChange={(event) => setClaims({ ...claims, [item.id]: event.target.value })} placeholder="Catat observasi/hasil yang mendasari checklist" className="mt-2 w-full rounded border border-nexus-border bg-nexus-bg px-2 py-1.5 text-xs text-nexus-text" /></div>)}</div></section>
            <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Analyst notes & findings</h4><textarea aria-label="Investigation findings" value={findings} onChange={(event) => setFindings(event.target.value)} rows={3} placeholder="Findings, confidence, assumptions, gaps..." className="mt-2 w-full rounded border border-nexus-border bg-nexus-bg p-2 text-sm text-nexus-text" /><Button disabled={busy || detail.status === 'closed'} onClick={() => void runAction(async () => { await apiRequest(`/api/incidents/${detail.id}`, { method: 'PATCH', body: JSON.stringify({ investigation_findings: findings }) }); if (note.trim()) { await apiRequest(`/api/incidents/${detail.id}/notes`, { method: 'POST', body: JSON.stringify({ stage: detail.current_stage, note_kind: 'finding', body: note }) }); setNote(''); } await refreshSelected(); }, 'Findings dan catatan tersimpan.')}>Save findings</Button><textarea aria-label="New analyst note" value={note} onChange={(event) => setNote(event.target.value)} rows={2} placeholder="Add stage note" className="mt-2 w-full rounded border border-nexus-border bg-nexus-bg p-2 text-sm text-nexus-text" /></section>
            <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Stage transition</h4><label className="mt-2 block text-xs">Completion statement<textarea aria-label="Completion statement" value={completion} onChange={(event) => setCompletion(event.target.value)} rows={2} className="mt-1 w-full rounded border border-nexus-border bg-nexus-bg p-2 text-nexus-text" /></label><label className="mt-2 block text-xs">Action claim<select aria-label="Execution type" value={executionType} onChange={(event) => setExecutionType(event.target.value)} className="mt-1 rounded border border-nexus-border bg-nexus-bg p-2 text-nexus-text"><option value="simulated">Simulated</option><option value="performed">Performed (analyst stated)</option><option value="recommended">Recommended only</option><option value="not_applicable">Not applicable</option></select></label>{nextStage && <><label className="mt-2 block text-xs">Target stage<select aria-label="Target stage" value={targetStage} onChange={(event) => setSelectedTarget(event.target.value)} className="mt-1 rounded border border-nexus-border bg-nexus-bg p-2 text-nexus-text">{detail.stages.slice(stageIndex + 1).map((stage) => <option key={stage.code} value={stage.code}>{stage.label}</option>)}</select></label><input aria-label="Skip reason" value={skipReason} onChange={(event) => setSkipReason(event.target.value)} placeholder="Skip reason (required if skipping stages)" className="mt-2 w-full rounded border border-nexus-border bg-nexus-bg p-2 text-xs text-nexus-text" /><input aria-label="Exception reason" value={exceptionReason} onChange={(event) => setExceptionReason(event.target.value)} placeholder="Exception reason if required checklist incomplete" className="mt-2 w-full rounded border border-nexus-border bg-nexus-bg p-2 text-xs text-nexus-text" /><Button disabled={busy || detail.status === 'closed' || !targetStage} onClick={() => void runAction(async () => { await apiRequest(`/api/incidents/${detail.id}/transition`, { method: 'POST', body: JSON.stringify({ target_stage: targetStage, completion_statement: completion, execution_type: executionType, skip_reason: skipReason, exception_reason: exceptionReason }) }); setCompletion(''); setSkipReason(''); setExceptionReason(''); setSelectedTarget(''); await refreshSelected(); }, `Incident moved to ${targetStage}.`)}>Advance to {detail.stages.find((stage) => stage.code === targetStage)?.label}</Button></>}{canClose && <Button disabled={busy || detail.status === 'closed'} variant="secondary" onClick={() => void runAction(async () => { await apiRequest(`/api/incidents/${detail.id}/close`, { method: 'POST', body: JSON.stringify({ completion_statement: completion, execution_type: executionType, exception_reason: exceptionReason }) }); await refreshSelected(); }, 'Incident closed with analyst statement recorded.')}>Close incident</Button>}</section>
          </div>
          <div className="space-y-4">
            <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Source alert</h4><p className="mt-1 text-sm">{detail.source_alert.title}</p><p className="mt-1 text-xs text-nexus-muted">{detail.source_alert.reasoning}</p></section>
            <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Evidence ({detail.evidence.length})</h4><ul className="mt-2 space-y-1 text-xs">{detail.evidence.map((item) => <li key={item.id} className="rounded border border-nexus-border/70 p-2"><strong>{item.title}</strong><span className="ml-2 text-nexus-muted">{item.source_type} · {item.stage}</span><pre className="mt-1 max-h-24 overflow-auto whitespace-pre-wrap text-nexus-muted">{JSON.stringify(item.evidence, null, 2)}</pre></li>)}</ul></section>
            <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Incident timeline</h4><ol className="mt-2 max-h-64 space-y-2 overflow-auto">{detail.timeline.map((item) => <li key={item.id} className="border-l-2 border-sky-500/50 pl-2 text-xs"><time className="text-nexus-muted">{new Date(item.occurred_at).toLocaleString()} · {item.stage}</time><div className="font-medium">{item.title}</div><p className="text-nexus-muted">{item.description}</p></li>)}</ol></section>
            {detail.notes.length > 0 && <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Analyst notes</h4>{detail.notes.map((item) => <p key={item.id} className="mt-2 text-xs"><Badge>{item.stage ?? 'incident'}</Badge> {item.body}</p>)}</section>}
            {(detail.current_stage === 'lessons_learned' || detail.status === 'closed') && <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Assessment rubric (0–4)</h4><div className="mt-2 grid gap-2 sm:grid-cols-2">{RUBRIC.map(([code, label]) => <label key={code} className="text-xs">{label}<select aria-label={label} value={scores[code] ?? 0} onChange={(event) => setScores({ ...scores, [code]: Number(event.target.value) })} className="ml-2 rounded border border-nexus-border bg-nexus-bg p-1 text-nexus-text">{[0, 1, 2, 3, 4].map((value) => <option key={value}>{value}</option>)}</select></label>)}</div><Button className="mt-3" disabled={busy} onClick={() => void runAction(async () => { await apiRequest(`/api/incidents/${detail.id}/assessment`, { method: 'PUT', body: JSON.stringify({ items: RUBRIC.map(([criterion_code]) => ({ criterion_code, score: scores[criterion_code] ?? 0, feedback: '' })) }) }); await refreshSelected(); }, 'Rubric assessment tersimpan.')}>Save assessment</Button></section>}
            <section className="rounded-lg border border-nexus-border p-3"><h4 className="font-semibold">Incident report</h4><div className="mt-2 flex gap-2"><Button disabled={busy} onClick={() => void runAction(async () => { const result = await apiRequest<{ report: Record<string, unknown> }>(`/api/incidents/${detail.id}/report`, { method: 'POST' }); setReport(result.report); }, 'Report snapshot generated and saved.')}>Generate report</Button><Button variant="secondary" onClick={() => void apiDownload(`/api/incidents/${detail.id}/report/export`, `nexus-incident-${detail.id}-report.json`)}>Export JSON</Button></div>{report && <pre aria-label="Report preview" className="mt-3 max-h-64 overflow-auto rounded bg-nexus-bg p-2 text-xs">{JSON.stringify(report, null, 2)}</pre>}</section>
          </div>
        </div>
      </Card>}
    </div>
  </section>;
}
