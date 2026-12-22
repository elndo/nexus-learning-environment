import { useState } from 'react';
import { Clock } from 'lucide-react';
import { Badge, Button, Card, CodeBlock, MockDataBanner, SectionHeader } from '../components/ui/Primitives';
import { MOCK_TICKETS } from '../data/mockData';

export function CareerPage() {
  const [selectedId, setSelectedId] = useState(MOCK_TICKETS[0].id);
  const [reportDraft, setReportDraft] = useState('');
  const [savedBanner, setSavedBanner] = useState(false);

  const active = MOCK_TICKETS.find((t) => t.id === selectedId) ?? MOCK_TICKETS[0];

  function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSavedBanner(true);
    window.setTimeout(() => setSavedBanner(false), 2000);
  }

  return (
    <div>
      <SectionHeader
        title="Career Simulation"
        subtitle="Simulasi tiket operasional nyata untuk peran NOC, Network Engineer, IT Infrastructure, dan SOC Analyst."
      />

      <MockDataBanner note="Submit laporan insiden & evaluasi rubric tersimpan ke database mulai Phase 6." />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-3 lg:col-span-1">
          {MOCK_TICKETS.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => {
                setSelectedId(t.id);
                setReportDraft('');
              }}
              className={`w-full rounded-xl border p-4 text-left transition-colors ${
                t.id === selectedId
                  ? 'border-sky-500 bg-sky-500/10'
                  : 'border-nexus-border bg-nexus-panel hover:border-sky-500/50'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-sky-300">{t.code}</span>
                <Badge tone={t.priority.startsWith('P1') ? 'danger' : t.priority.startsWith('P2') ? 'warn' : 'default'}>
                  {t.priority}
                </Badge>
              </div>
              <div className="mt-1.5 text-sm font-semibold text-nexus-text">{t.title}</div>
              <div className="mt-1 flex items-center gap-3 text-xs text-nexus-muted">
                <span>{t.roleTrack}</span>
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" /> SLA {t.slaMinutes}m
                </span>
              </div>
            </button>
          ))}
        </div>

        <Card className="lg:col-span-2">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="font-mono text-xs text-sky-300">{active.code} • {active.roleTrack}</span>
              <h2 className="text-lg font-semibold text-nexus-text">{active.title}</h2>
            </div>
            <Badge tone="warn">SLA {active.slaMinutes} menit</Badge>
          </div>
          <p className="text-sm text-nexus-muted">{active.summary}</p>
          <p className="mt-2 text-xs text-nexus-muted">{active.context}</p>

          <div className="mt-4">
            <CodeBlock title="Bukti Log Awal" code={active.sampleLog} />
          </div>

          <div className="mt-4">
            <h3 className="text-sm font-semibold">Tugas Investigasi</h3>
            <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm text-nexus-muted">
              {active.tasks.map((task) => <li key={task}>{task}</li>)}
            </ul>
          </div>

          <form onSubmit={handleSave} className="mt-5 space-y-3 border-t border-nexus-border pt-4">
            <label htmlFor="incident-report" className="block text-sm font-semibold">
              Laporan Triage / Resolusi (Preview)
            </label>
            <textarea
              id="incident-report"
              rows={4}
              value={reportDraft}
              onChange={(e) => setReportDraft(e.target.value)}
              placeholder="Ringkasan temuan, root cause, tindakan containment/remediasi, dan pencegahan..."
              className="w-full rounded-lg border border-nexus-border bg-nexus-bg p-3 text-sm text-nexus-text placeholder:text-nexus-muted/60"
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs text-nexus-muted">Rubric: {active.rubric.join(' • ')}</div>
              <Button type="submit" disabled={!reportDraft.trim()}>Simpan Draft (Preview)</Button>
            </div>
            {savedBanner && (
              <p className="text-xs text-emerald-300">Draft divalidasi di UI (belum dipersistenkan ke DB pada Phase 1).</p>
            )}
          </form>
        </Card>
      </div>
    </div>
  );
}
