import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ImageOff, ShieldAlert, Upload } from 'lucide-react';
import { ConceptualDiagram } from '../components/diagrams/TopologySvg';
import {
  Badge,
  Button,
  Card,
  CodeBlock,
  MockDataBanner,
  SectionHeader,
  StatusBadge,
} from '../components/ui/Primitives';
import { MOCK_LABS } from '../data/mockData';

export function LabsPage() {
  const { slug } = useParams();
  const [checked, setChecked] = useState<Record<string, boolean>>({});
  const [safetyAck, setSafetyAck] = useState(false);

  if (slug) {
    const lab = MOCK_LABS.find((l) => l.slug === slug) ?? MOCK_LABS[0];

    return (
      <div>
        <Link to="/labs" className="mb-3 inline-flex items-center gap-1 text-xs text-sky-400 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Semua Labs
        </Link>
        <SectionHeader
          title={`${lab.labCode} — ${lab.title}`}
          subtitle={lab.summary}
          action={<StatusBadge status={lab.status} />}
        />

        <MockDataBanner note="Upload evidence dan penyimpanan checklist/rubric akan dihubungkan ke backend FastAPI aman pada Phase 4." />

        <div className="mb-5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-100">
          <div className="flex items-start gap-2.5">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" aria-hidden="true" />
            <div>
              <div className="font-semibold">Safety &amp; Isolation Boundary</div>
              <p className="mt-1 text-xs text-rose-100/90">{lab.trustBoundary}</p>
              <p className="mt-1 text-xs text-rose-100/90">{lab.safetyNote}</p>
              <label className="mt-3 flex cursor-pointer items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={safetyAck}
                  onChange={(e) => setSafetyAck(e.target.checked)}
                  className="h-4 w-4 rounded border-rose-400 bg-nexus-bg"
                />
                <span>Saya memahami batasan ruang lingkup dan hanya menjalankan lab pada jaringan lokal terisolasi.</span>
              </label>
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <ConceptualDiagram kind="isolated-lab" />

          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <h2 className="mb-2 text-base font-semibold">Prerequisites &amp; Software</h2>
              <ul className="list-disc space-y-1 pl-5 text-sm text-nexus-muted">
                {lab.prerequisites.map((p) => <li key={p}>{p}</li>)}
              </ul>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {lab.softwareRequirements.map((s) => <Badge key={s} tone="accent">{s}</Badge>)}
              </div>
            </Card>

            <Card className="flex flex-col items-center justify-center border-dashed text-center">
              <ImageOff className="h-8 w-8 text-nexus-muted" aria-hidden="true" />
              <div className="mt-2 text-sm font-medium text-nexus-text">Screenshot belum tersedia</div>
              <p className="mt-1 text-xs text-nexus-muted">{lab.screenshotStatus}</p>
            </Card>
          </div>

          <Card>
            <h2 className="mb-3 text-base font-semibold">Tabel IP &amp; Peran Perangkat</h2>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[540px] text-left text-sm">
                <thead className="border-b border-nexus-border text-xs text-nexus-muted">
                  <tr>
                    <th className="py-2 pr-3">Device</th>
                    <th className="py-2 pr-3">Role</th>
                    <th className="py-2 pr-3">Interface</th>
                    <th className="py-2 pr-3">IP Address</th>
                    <th className="py-2">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
                  {lab.ipTable.map((row) => (
                    <tr key={`${row.device}-${row.iface}`}>
                      <td className="py-2 pr-3 font-medium text-nexus-text">{row.device}</td>
                      <td className="py-2 pr-3">{row.role}</td>
                      <td className="py-2 pr-3 font-mono text-xs">{row.iface}</td>
                      <td className="py-2 pr-3 font-mono text-xs text-sky-300">{row.ip}</td>
                      <td className="py-2 text-xs">{row.notes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 text-base font-semibold">Langkah Praktikum</h2>
            <ol className="space-y-4">
              {lab.steps.map((step, i) => (
                <li key={step.title} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-4">
                  <div className="font-medium text-nexus-text">{i + 1}. {step.title}</div>
                  <p className="mt-1 text-sm text-nexus-muted">{step.detail}</p>
                  {step.command && (
                    <div className="mt-2.5">
                      <CodeBlock title="Command" code={step.command} />
                    </div>
                  )}
                  <div className="mt-2 text-xs text-emerald-300">
                    <strong>Expected output:</strong> {step.expected}
                  </div>
                </li>
              ))}
            </ol>
          </Card>

          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <h2 className="mb-3 text-base font-semibold">Evidence Checklist</h2>
              <div className="space-y-2.5">
                {lab.checklist.map((item) => {
                  const key = `${lab.slug}-${item}`;
                  return (
                    <label key={key} className="flex cursor-pointer items-start gap-2.5 text-sm text-nexus-muted">
                      <input
                        type="checkbox"
                        checked={Boolean(checked[key])}
                        onChange={(e) => setChecked((prev) => ({ ...prev, [key]: e.target.checked }))}
                        className="mt-0.5 h-4 w-4 rounded border-nexus-border bg-nexus-bg"
                      />
                      <span>{item}</span>
                    </label>
                  );
                })}
              </div>
              <Button variant="secondary" disabled={!safetyAck} className="mt-4">
                <Upload className="h-4 w-4" aria-hidden="true" />
                Upload Evidence (Aktif di Phase 4)
              </Button>
            </Card>

            <Card>
              <h2 className="mb-3 text-base font-semibold">Assessment Rubric</h2>
              <div className="space-y-2.5">
                {lab.rubric.map((r) => (
                  <div key={r.criterion} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3">
                    <div className="flex items-center justify-between text-sm font-medium text-nexus-text">
                      <span>{r.criterion}</span>
                      <Badge tone="accent">{r.weightPercent}%</Badge>
                    </div>
                    <p className="mt-1 text-xs text-nexus-muted">{r.description}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <SectionHeader
        title="Virtual Lab Center"
        subtitle="Praktikum terpandu untuk VMware, Ubuntu Server, MikroTik CHR, Packet Tracer, Wireshark, dan Nmap pada subnet terisolasi."
      />
      <MockDataBanner />
      <div className="grid gap-5 md:grid-cols-2">
        {MOCK_LABS.map((lab) => (
          <Card key={lab.slug} className="flex flex-col justify-between">
            <div>
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge tone="accent">{lab.labCode}</Badge>
                  <Badge>{lab.level}</Badge>
                </div>
                <StatusBadge status={lab.status} />
              </div>
              <h2 className="text-lg font-semibold text-nexus-text">{lab.title}</h2>
              <p className="mt-1 text-sm text-nexus-muted">{lab.summary}</p>
              <p className="mt-2 text-xs text-amber-200/80">Scope: {lab.trustBoundary}</p>
            </div>
            <div className="mt-4 flex items-center justify-between">
              <span className="text-xs text-nexus-muted">{lab.estimatedMinutes} menit</span>
              <Link to={`/labs/${lab.slug}`} className="text-sm font-medium text-sky-400 hover:underline">
                Buka lab →
              </Link>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
