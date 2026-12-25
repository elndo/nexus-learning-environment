import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Clock, Info, Save, Send } from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  CodeBlock,
  MockDataBanner,
  SectionHeader,
} from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_TICKETS } from '../data/mockData';
import { ApiError, apiRequest } from '../lib/api';

interface ApiTicketSummary {
  ticket_code: string;
  role_track: string;
  title: string;
  priority: string;
  sla_minutes: number;
  summary: string;
  context: string;
  attempt_status?: string | null;
  attempt_score?: number | null;
  submitted_at?: string | null;
}

interface EvidenceLinkItem {
  id: number;
  source_type: string;
  source_id: string;
  label: string;
}

interface EvidenceOptions {
  security_triages: { source_id: string; label: string }[];
  incidents: { source_id: string; label: string }[];
  lab_evidence: { source_id: string; label: string }[];
}

interface ApiAttempt {
  id: number;
  status: string;
  report_markdown: string;
  checklist: Record<string, boolean>;
  rubric_scores: Record<string, number>;
  total_score: number | null;
  feedback: string;
  evidence_links?: EvidenceLinkItem[];
  started_at: string | null;
  submitted_at: string | null;
}

interface ApiTicketDetail extends ApiTicketSummary {
  sample_log: string;
  tasks: string[];
  rubric: string[];
  evaluation_mode?: string;
  limitation_note?: string;
  attempt: ApiAttempt | null;
}

interface CareerHistoryRow {
  attempt_id: number;
  ticket_code: string;
  title: string;
  role_track: string;
  priority: string;
  status: string;
  total_score: number | null;
  submitted_at: string | null;
}

const DEFAULT_LIMITATION =
  'Evaluasi otomatis berbasis kata kunci, checklist, dan panjang laporan bersifat formatif (heuristik) dan tidak memverifikasi tindakan teknis nyata di perangkat.';

export function CareerPage() {
  const { user, backendOnline } = useAuth();
  const [roleFilter, setRoleFilter] = useState<string>('ALL');
  const [tickets, setTickets] = useState<ApiTicketSummary[]>([]);
  const [selectedCode, setSelectedCode] = useState<string>(MOCK_TICKETS[0].code);
  const [detail, setDetail] = useState<ApiTicketDetail | null>(null);
  const [history, setHistory] = useState<CareerHistoryRow[]>([]);
  const [reportDraft, setReportDraft] = useState('');
  const [checklist, setChecklist] = useState<Record<string, boolean>>({});
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [busy, setBusy] = useState(false);
  const [evOptions, setEvOptions] = useState<EvidenceOptions | null>(null);
  const [selectedEvRef, setSelectedEvRef] = useState('');

  const loadTickets = useCallback(async () => {
    if (!backendOnline) {
      setTickets(
        MOCK_TICKETS.map((t) => ({
          ticket_code: t.code,
          role_track: t.roleTrack,
          title: t.title,
          priority: t.priority,
          sla_minutes: t.slaMinutes,
          summary: t.summary,
          context: t.context,
        })),
      );
      return;
    }
    const rows = await apiRequest<ApiTicketSummary[]>('/api/career/tickets');
    setTickets(rows);
    if (rows.length > 0 && !rows.some((r) => r.ticket_code === selectedCode)) {
      setSelectedCode(rows[0].ticket_code);
    }
  }, [backendOnline, selectedCode]);

  const loadDetail = useCallback(
    async (code: string) => {
      setStatusMsg('');
      setErrorMsg('');
      if (!backendOnline) {
        const mock = MOCK_TICKETS.find((t) => t.code === code) ?? MOCK_TICKETS[0];
        setDetail({
          ticket_code: mock.code,
          role_track: mock.roleTrack,
          title: mock.title,
          priority: mock.priority,
          sla_minutes: mock.slaMinutes,
          summary: mock.summary,
          context: mock.context,
          sample_log: mock.sampleLog,
          tasks: mock.tasks,
          rubric: mock.rubric,
          limitation_note: DEFAULT_LIMITATION,
          attempt: null,
        });
        setReportDraft('');
        setChecklist({});
        return;
      }
      const d = await apiRequest<ApiTicketDetail>(`/api/career/tickets/${encodeURIComponent(code)}`);
      setDetail(d);
      setReportDraft(d.attempt?.report_markdown ?? '');
      setChecklist(d.attempt?.checklist ?? {});
    },
    [backendOnline],
  );

  const userId = user?.id ?? null;
  const loadHistory = useCallback(async () => {
    if (!backendOnline || !userId) {
      setHistory([]);
      return;
    }
    try {
      const rows = await apiRequest<CareerHistoryRow[]>('/api/career/history');
      setHistory(rows);
    } catch {
      setHistory([]);
    }
  }, [backendOnline, userId]);

  useEffect(() => {
    void loadTickets();
  }, [loadTickets]);

  useEffect(() => {
    if (selectedCode) {
      void loadDetail(selectedCode);
    }
  }, [selectedCode, loadDetail]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    if (!backendOnline || !userId) {
      setEvOptions(null);
      return;
    }
    apiRequest<EvidenceOptions>('/api/career/evidence-options')
      .then(setEvOptions)
      .catch(() => setEvOptions(null));
  }, [backendOnline, userId]);

  async function handleLinkEvidence() {
    if (!detail || !selectedEvRef) return;
    const [source_type, source_id] = selectedEvRef.split(':');
    if (!source_type || !source_id) return;
    setErrorMsg('');
    setStatusMsg('');
    setBusy(true);
    try {
      await apiRequest(`/api/career/tickets/${encodeURIComponent(detail.ticket_code)}/evidence-link`, {
        method: 'POST',
        body: JSON.stringify({ source_type, source_id }),
      });
      await loadDetail(detail.ticket_code);
      setSelectedEvRef('');
      setStatusMsg('Evidence berhasil ditautkan ke tiket.');
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Gagal menautkan evidence.');
    } finally {
      setBusy(false);
    }
  }

  const roles = ['ALL', ...Array.from(new Set(tickets.map((t) => t.role_track)))];
  const visibleTickets = tickets.filter((t) => roleFilter === 'ALL' || t.role_track === roleFilter);

  async function handleSaveDraft() {
    if (!detail) return;
    setStatusMsg('');
    setErrorMsg('');
    if (!backendOnline || !user) {
      setErrorMsg('Login dan backend aktif diperlukan untuk menyimpan draft ke database.');
      return;
    }
    setBusy(true);
    try {
      await apiRequest(`/api/career/tickets/${encodeURIComponent(detail.ticket_code)}/attempt`, {
        method: 'POST',
        body: JSON.stringify({
          report_markdown: reportDraft,
          checklist,
        }),
      });
      await Promise.all([loadDetail(detail.ticket_code), loadTickets(), loadHistory()]);
      setStatusMsg('Draft investigasi tersimpan ke database.');
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Gagal menyimpan draft.');
    } finally {
      setBusy(false);
    }
  }

  async function handleSubmitResolution(e: React.FormEvent) {
    e.preventDefault();
    if (!detail) return;
    setStatusMsg('');
    setErrorMsg('');
    if (!backendOnline || !user) {
      setErrorMsg('Login dan backend aktif diperlukan untuk mengirim resolusi tiket.');
      return;
    }
    setBusy(true);
    try {
      await apiRequest(`/api/career/tickets/${encodeURIComponent(detail.ticket_code)}/submit`, {
        method: 'POST',
        body: JSON.stringify({
          report_markdown: reportDraft,
          checklist,
        }),
      });
      await Promise.all([loadDetail(detail.ticket_code), loadTickets(), loadHistory()]);
      setStatusMsg('Resolusi tiket dikirim dan skor heuristik tercatat.');
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : 'Gagal mengirim resolusi tiket.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <SectionHeader
        title="Career Simulation"
        subtitle="Simulasi tiket operasional nyata untuk peran NOC, Network Engineer, IT Infrastructure, dan SOC Analyst."
      />

      {!backendOnline && (
        <MockDataBanner note="Backend offline — menampilkan data preview lokal. Jalankan backend dan login untuk menyimpan draft, mengirim resolusi, dan membuka riwayat." />
      )}

      <div className="mb-4 flex flex-wrap gap-2">
        {roles.map((r) => (
          <button
            key={r}
            type="button"
            onClick={() => setRoleFilter(r)}
            className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
              roleFilter === r
                ? 'border-sky-500/60 bg-sky-500/20 text-sky-200'
                : 'border-nexus-border bg-nexus-surface text-nexus-muted hover:text-nexus-text'
            }`}
          >
            {r === 'ALL' ? `Semua Peran (${tickets.length})` : r}
          </button>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-3 lg:col-span-1">
          {visibleTickets.map((t) => (
            <button
              key={t.ticket_code}
              type="button"
              onClick={() => setSelectedCode(t.ticket_code)}
              className={`w-full rounded-xl border p-4 text-left transition-colors ${
                t.ticket_code === selectedCode
                  ? 'border-sky-500 bg-sky-500/10'
                  : 'border-nexus-border bg-nexus-panel hover:border-sky-500/50'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-sky-300">{t.ticket_code}</span>
                <div className="flex items-center gap-1.5">
                  {t.attempt_status && (
                    <Badge tone={t.attempt_status === 'resolved' ? 'ok' : 'accent'}>
                      {t.attempt_status === 'resolved' && t.attempt_score !== null
                        ? `${t.attempt_score}%`
                        : t.attempt_status}
                    </Badge>
                  )}
                  <Badge
                    tone={
                      t.priority.startsWith('P1')
                        ? 'danger'
                        : t.priority.startsWith('P2')
                          ? 'warn'
                          : 'default'
                    }
                  >
                    {t.priority}
                  </Badge>
                </div>
              </div>
              <div className="mt-1.5 text-sm font-semibold text-nexus-text">{t.title}</div>
              <div className="mt-1 flex items-center gap-3 text-xs text-nexus-muted">
                <span>{t.role_track}</span>
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" /> SLA {t.sla_minutes}m
                </span>
              </div>
            </button>
          ))}
        </div>

        {detail && (
          <Card className="lg:col-span-2">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-mono text-xs text-sky-300">
                  {detail.ticket_code} • {detail.role_track}
                </span>
                <h2 className="text-lg font-semibold text-nexus-text">{detail.title}</h2>
              </div>
              <div className="flex items-center gap-2">
                {detail.attempt?.status && (
                  <Badge tone={detail.attempt.status === 'resolved' ? 'ok' : 'accent'}>
                    {detail.attempt.status}
                  </Badge>
                )}
                <Badge tone="warn">SLA {detail.sla_minutes} menit</Badge>
              </div>
            </div>

            <p className="text-sm text-nexus-muted">{detail.summary}</p>
            <p className="mt-2 text-xs text-nexus-muted">{detail.context}</p>

            <div className="mt-4">
              <CodeBlock title="Bukti Log Awal" code={detail.sample_log} />
            </div>

            <div className="mt-4">
              <h3 className="text-sm font-semibold">Checklist Investigasi</h3>
              <div className="mt-2 space-y-2">
                {detail.tasks.map((task) => (
                  <label key={task} className="flex cursor-pointer items-start gap-2.5 text-sm text-nexus-muted">
                    <input
                      type="checkbox"
                      checked={Boolean(checklist[task])}
                      disabled={detail.attempt?.status === 'resolved'}
                      onChange={(e) =>
                        setChecklist((prev) => ({ ...prev, [task]: e.target.checked }))
                      }
                      className="mt-0.5 h-4 w-4 rounded border-nexus-border bg-nexus-bg"
                    />
                    <span>{task}</span>
                  </label>
                ))}
              </div>
            </div>

            {backendOnline && user && (
              <div className="mt-4 rounded-lg border border-nexus-border bg-nexus-bg/60 p-3">
                <div className="mb-2 text-xs font-semibold text-nexus-muted">
                  Tautkan Evidence / Triage / Incident Milik Anda
                </div>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <select
                    aria-label="Pilih evidence milik Anda"
                    value={selectedEvRef}
                    onChange={(e) => setSelectedEvRef(e.target.value)}
                    className="flex-1 rounded-lg border border-nexus-border bg-nexus-surface px-2.5 py-1.5 text-xs text-nexus-text"
                  >
                    <option value="">-- Pilih Triage, Incident, atau Lab Evidence --</option>
                    {evOptions?.security_triages.map((o) => (
                      <option key={`st-${o.source_id}`} value={`security_triage:${o.source_id}`}>
                        {o.label}
                      </option>
                    ))}
                    {evOptions?.incidents.map((o) => (
                      <option key={`inc-${o.source_id}`} value={`incident:${o.source_id}`}>
                        {o.label}
                      </option>
                    ))}
                    {evOptions?.lab_evidence.map((o) => (
                      <option key={`le-${o.source_id}`} value={`lab_evidence:${o.source_id}`}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                  <Button
                    type="button"
                    variant="secondary"
                    disabled={busy || !selectedEvRef}
                    onClick={() => void handleLinkEvidence()}
                  >
                    Tautkan
                  </Button>
                </div>
                {(detail.attempt?.evidence_links?.length ?? 0) > 0 && (
                  <ul className="mt-2 space-y-1 text-xs text-sky-200">
                    {detail.attempt?.evidence_links?.map((lnk) => (
                      <li key={lnk.id} className="font-mono">
                        • [{lnk.source_type}] {lnk.label}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}

            <form onSubmit={(e) => void handleSubmitResolution(e)} className="mt-5 space-y-3 border-t border-nexus-border pt-4">
              <label htmlFor="incident-report" className="block text-sm font-semibold">
                Laporan Triage / Resolusi (minimal 20 karakter untuk submit)
              </label>
              <textarea
                id="incident-report"
                rows={5}
                value={reportDraft}
                onChange={(e) => setReportDraft(e.target.value)}
                placeholder="Ringkasan temuan, root cause, langkah verifikasi/remediasi, rollback plan, dan pencegahan..."
                className="w-full rounded-lg border border-nexus-border bg-nexus-bg p-3 text-sm text-nexus-text placeholder:text-nexus-muted/60"
              />

              <div className="rounded-lg border border-sky-500/30 bg-sky-500/10 p-3 text-xs text-sky-100">
                <div className="flex items-start gap-2">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-300" aria-hidden="true" />
                  <p>{detail.limitation_note ?? DEFAULT_LIMITATION}</p>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-xs text-nexus-muted">Rubric: {detail.rubric.join(' • ')}</div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant="secondary"
                    disabled={busy || detail.attempt?.status === 'resolved'}
                    onClick={() => void handleSaveDraft()}
                  >
                    <Save className="h-4 w-4" aria-hidden="true" /> Simpan Draft
                  </Button>
                  <Button type="submit" disabled={busy || reportDraft.trim().length < 20}>
                    <Send className="h-4 w-4" aria-hidden="true" /> Kirim Resolusi
                  </Button>
                </div>
              </div>

              {statusMsg && (
                <p role="status" className="text-xs text-emerald-300">
                  {statusMsg}
                </p>
              )}
              {errorMsg && (
                <p role="alert" className="text-xs text-rose-300">
                  {errorMsg}
                </p>
              )}
            </form>

            {detail.attempt?.status === 'resolved' && (
              <div className="mt-5 rounded-xl border border-emerald-500/35 bg-emerald-500/10 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-sm font-semibold text-emerald-200">
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    Hasil Evaluasi Heuristik
                  </div>
                  <Badge tone="ok">{detail.attempt.total_score ?? 0}/100</Badge>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-emerald-100/90">
                  {detail.attempt.feedback}
                </p>
                {Object.keys(detail.attempt.rubric_scores).length > 0 && (
                  <div className="mt-3 grid gap-2 sm:grid-cols-3">
                    {Object.entries(detail.attempt.rubric_scores).map(([crit, score]) => (
                      <div key={crit} className="rounded-lg border border-emerald-500/30 bg-nexus-bg/70 p-2.5 text-xs">
                        <div className="text-nexus-muted">{crit}</div>
                        <div className="mt-0.5 font-mono font-semibold text-emerald-300">{score}%</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </Card>
        )}
      </div>

      {history.length > 0 && (
        <Card className="mt-6 overflow-x-auto">
          <h2 className="mb-3 text-base font-semibold">Riwayat Simulasi Karier (Database)</h2>
          <table className="w-full min-w-[560px] text-left text-sm">
            <thead className="border-b border-nexus-border text-xs text-nexus-muted">
              <tr>
                <th className="py-2 pr-3">Tiket</th>
                <th className="py-2 pr-3">Peran</th>
                <th className="py-2 pr-3">Judul</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Skor Heuristik</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
              {history.map((h) => (
                <tr key={h.attempt_id}>
                  <td className="py-2 pr-3 font-mono text-xs text-sky-300">
                    <button
                      type="button"
                      onClick={() => setSelectedCode(h.ticket_code)}
                      className="hover:underline"
                    >
                      {h.ticket_code}
                    </button>
                  </td>
                  <td className="py-2 pr-3 text-xs">{h.role_track}</td>
                  <td className="py-2 pr-3 text-nexus-text">{h.title}</td>
                  <td className="py-2 pr-3">
                    <Badge tone={h.status === 'resolved' ? 'ok' : 'accent'}>{h.status}</Badge>
                  </td>
                  <td className="py-2 font-mono text-xs">{h.total_score ?? '-'}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
