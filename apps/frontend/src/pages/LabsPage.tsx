import { lazy, Suspense, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Calculator, Download, ImageOff, Save, ShieldAlert, Upload } from 'lucide-react';
import { ConceptualDiagram } from '../components/diagrams/TopologySvg';
import { ArtifactImporterCard } from '../components/labs/ArtifactImporterCard';
import {
  Badge,
  Button,
  Card,
  CodeBlock,
  MockDataBanner,
  SectionHeader,
  StatusBadge,
} from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_LABS } from '../data/mockData';
import { ApiError, apiDownload, apiRequest } from '../lib/api';
import type { ContentStatus, DifficultyLevel } from '../types/nexus';

const LabTopology = lazy(() => import('../components/diagrams/LabTopology').then((module) => ({ default: module.LabTopology })));

interface ApiLab {
  lab_code: string;
  slug: string;
  title: string;
  domain: string;
  level: DifficultyLevel;
  estimated_minutes: number;
  summary: string;
  prerequisites: string[];
  objectives: string[];
  software_requirements: string[];
  starting_configuration: string[];
  trust_boundary: string;
  safety_note: string;
  ip_table: { device: string; role: string; iface: string; ip: string; notes: string }[];
  steps: { title: string; detail: string; command?: string; expected: string }[];
  troubleshooting: string[];
  reset_steps: string[];
  checklist: string[];
  evidence_requirements: string[];
  verification: string[];
  rubric: { criterion: string; weightPercent: number; description: string }[];
  references: { label: string; url: string; verified?: string }[];
  screenshot_status: string;
  status: ContentStatus;
  template_files: string[];
}

interface LabAttemptState {
  status: string;
  safety_acknowledged: boolean;
  checklist_state: Record<string, boolean>;
  rubric_scores: Record<string, number>;
  self_notes: string;
  score_percent: number | null;
  evidence: {
    id: number;
    original_filename: string;
    size_bytes: number;
    sha256_checksum: string;
    caption: string;
  }[];
}

interface SubnetResult {
  network: string;
  prefix_length: number;
  netmask: string;
  wildcard_mask: string;
  broadcast: string;
  first_usable: string;
  last_usable: string;
  total_addresses: number;
  usable_hosts: number;
}

interface VlsmResult {
  parent_network: string;
  allocations: {
    name: string;
    required_hosts: number;
    network: string;
    netmask: string;
    first_usable: string;
    last_usable: string;
    broadcast: string;
    usable_hosts: number;
  }[];
}

export function LabsPage() {
  const { slug } = useParams();
  const { user, backendOnline } = useAuth();
  const [labs, setLabs] = useState<ApiLab[] | null>(null);
  const [attempt, setAttempt] = useState<LabAttemptState>({
    status: 'not_started',
    safety_acknowledged: false,
    checklist_state: {},
    rubric_scores: {},
    self_notes: '',
    score_percent: null,
    evidence: [],
  });
  const [statusMsg, setStatusMsg] = useState('');
  const [errMsg, setErrMsg] = useState('');
  const [caption, setCaption] = useState('');
  const [uploading, setUploading] = useState(false);

  // IPv4 Subnet Calculator
  const [cidrInput, setCidrInput] = useState('10.10.20.0/26');
  const [subnetRes, setSubnetRes] = useState<SubnetResult | null>(null);
  const [subnetErr, setSubnetErr] = useState('');
  const [vlsmBase, setVlsmBase] = useState('10.10.20.0/24');
  const [vlsmRows, setVlsmRows] = useState([{ name: 'Users', required_hosts: '50' }, { name: 'Servers', required_hosts: '20' }, { name: 'Transit', required_hosts: '2' }]);
  const [vlsmResult, setVlsmResult] = useState<VlsmResult | null>(null);
  const [vlsmError, setVlsmError] = useState('');

  useEffect(() => {
    if (!backendOnline) return;
    let active = true;
    apiRequest<ApiLab[]>('/api/labs')
      .then((rows) => {
        if (active) setLabs(rows);
      })
      .catch(() => {
        if (active) setLabs(null);
      });
    return () => {
      active = false;
    };
  }, [backendOnline]);

  useEffect(() => {
    if (!slug || !user || !backendOnline) return;
    let active = true;
    apiRequest<LabAttemptState>(`/api/labs/${encodeURIComponent(slug)}/attempt`)
      .then((data) => {
        if (active) setAttempt(data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [slug, user, backendOnline]);

  const list: ApiLab[] =
    labs ??
    MOCK_LABS.map((l) => ({
      lab_code: l.labCode,
      slug: l.slug,
      title: l.title,
      domain: l.domain,
      level: l.level,
      estimated_minutes: l.estimatedMinutes,
      summary: l.summary,
      prerequisites: l.prerequisites,
      objectives: [l.summary],
      software_requirements: l.softwareRequirements,
      starting_configuration: l.softwareRequirements,
      trust_boundary: l.trustBoundary,
      safety_note: l.safetyNote,
      ip_table: l.ipTable,
      steps: l.steps,
      troubleshooting: l.troubleshooting,
      reset_steps: l.resetSteps,
      checklist: l.checklist,
      evidence_requirements: ['Simpan output relevan; hapus rahasia atau PII.'],
      verification: l.steps.map((step) => step.expected),
      rubric: l.rubric,
      references: [],
      screenshot_status: l.screenshotStatus,
      status: l.status,
      template_files: ['mikrotik-chr-lab-baseline.rsc', 'ubuntu-netplan-lab.yaml', 'sample-auth.log', 'switch-vlan-stp-baseline.txt', 'routing-static-ospf-baseline.txt'],
    }));

  async function saveAttempt(markCompleted = false) {
    if (!slug) return;
    setErrMsg('');
    setStatusMsg('');
    if (!user || !backendOnline) {
      setStatusMsg('Mode preview: login + backend aktif diperlukan untuk menyimpan ke DB.');
      return;
    }
    try {
      const updated = await apiRequest<LabAttemptState>(`/api/labs/${encodeURIComponent(slug)}/attempt`, {
        method: 'PUT',
        body: JSON.stringify({
          safety_acknowledged: attempt.safety_acknowledged,
          checklist_state: attempt.checklist_state,
          rubric_scores: attempt.rubric_scores,
          self_notes: attempt.self_notes,
          mark_completed: markCompleted,
        }),
      });
      setAttempt(updated);
      setStatusMsg(markCompleted ? 'Lab selesai dan skor rubric tersimpan.' : 'Progres lab tersimpan.');
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : 'Gagal menyimpan progres lab.');
    }
  }

  async function handleEvidenceUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !slug) return;
    setErrMsg('');
    setStatusMsg('');
    if (!user || !backendOnline) {
      setErrMsg('Login + backend aktif diperlukan untuk mengunggah evidence.');
      return;
    }
    setUploading(true);
    try {
      // Ensure safety acknowledgement is persisted before upload
      await apiRequest(`/api/labs/${encodeURIComponent(slug)}/attempt`, {
        method: 'PUT',
        body: JSON.stringify({
          safety_acknowledged: attempt.safety_acknowledged,
          checklist_state: attempt.checklist_state,
          rubric_scores: attempt.rubric_scores,
          self_notes: attempt.self_notes,
          mark_completed: false,
        }),
      });
      const form = new FormData();
      form.append('file', file);
      form.append('caption', caption);
      await apiRequest(`/api/labs/${encodeURIComponent(slug)}/evidence`, {
        method: 'POST',
        body: form,
      });
      const refreshed = await apiRequest<LabAttemptState>(`/api/labs/${encodeURIComponent(slug)}/attempt`);
      setAttempt(refreshed);
      setCaption('');
      setStatusMsg(`Evidence '${file.name}' berhasil diunggah dan diverifikasi SHA-256.`);
    } catch (err) {
      setErrMsg(err instanceof ApiError ? err.message : 'Upload evidence ditolak.');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  }

  async function handleCalcSubnet(e: React.FormEvent) {
    e.preventDefault();
    setSubnetErr('');
    try {
      const res = await apiRequest<SubnetResult>('/api/subnet/calculate', {
        method: 'POST',
        body: JSON.stringify({ cidr: cidrInput }),
      });
      setSubnetRes(res);
    } catch (err) {
      setSubnetRes(null);
      setSubnetErr(err instanceof ApiError ? err.message : 'Backend diperlukan untuk kalkulator server-side.');
    }
  }

  async function handleCalcVlsm(e: React.FormEvent) {
    e.preventDefault();
    setVlsmError('');
    setVlsmResult(null);
    try {
      const result = await apiRequest<VlsmResult>('/api/subnet/vlsm', {
        method: 'POST',
        body: JSON.stringify({
          network_cidr: vlsmBase,
          subnets: vlsmRows.map((row) => ({ name: row.name, required_hosts: Number(row.required_hosts) })),
        }),
      });
      setVlsmResult(result);
    } catch (err) {
      setVlsmError(err instanceof ApiError ? err.message : 'Kalkulasi VLSM memerlukan backend aktif.');
    }
  }

  if (slug) {
    const lab = list.find((l) => l.slug === slug) ?? list[0];

    return (
      <div>
        <Link to="/labs" className="mb-3 inline-flex items-center gap-1 text-xs text-sky-400 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Semua Labs
        </Link>
        <SectionHeader
          title={`${lab.lab_code} — ${lab.title}`}
          subtitle={lab.summary}
          action={<StatusBadge status={lab.status} />}
        />

        {!labs && <MockDataBanner note="Backend offline — menampilkan data lab lokal sementara." />}

        <div className="mb-5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-100">
          <div className="flex items-start gap-2.5">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" aria-hidden="true" />
            <div>
              <div className="font-semibold">Safety &amp; Isolation Boundary</div>
              <p className="mt-1 text-xs text-rose-100/90">{lab.trust_boundary}</p>
              <p className="mt-1 text-xs text-rose-100/90">{lab.safety_note}</p>
              <label className="mt-3 flex cursor-pointer items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={attempt.safety_acknowledged}
                  onChange={(e) => setAttempt((prev) => ({ ...prev, safety_acknowledged: e.target.checked }))}
                  className="h-4 w-4 rounded border-rose-400 bg-nexus-bg"
                />
                <span>Saya memahami batasan ruang lingkup dan hanya menjalankan lab pada jaringan lokal terisolasi.</span>
              </label>
            </div>
          </div>
        </div>

        <div className="space-y-6">
          {lab.ip_table.length > 0 && (
            <div className="space-y-3">
              <ConceptualDiagram kind="isolated-lab" />
              <div>
                <h2 className="mb-2 text-sm font-semibold">Topologi Interaktif</h2>
                <Suspense fallback={<div className="h-[340px] rounded-xl border border-nexus-border bg-nexus-bg" aria-label="Memuat topologi interaktif" />}>
                  <LabTopology devices={lab.ip_table} />
                </Suspense>
                <p className="mt-1 text-[11px] text-nexus-muted">Diagram konseptual dari tabel IP lab; geser node untuk mengeksplorasi. Hubungan node ditampilkan sebagai keterhubungan ke segmen lab.</p>
              </div>
            </div>
          )}

          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <h2 className="mb-2 text-base font-semibold">Prerequisites &amp; Lab Files</h2>
              <h3 className="mt-3 text-xs font-semibold uppercase text-nexus-muted">Learning objectives</h3>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-nexus-muted">{lab.objectives.map((item) => <li key={item}>{item}</li>)}</ul>
              <ul className="list-disc space-y-1 pl-5 text-sm text-nexus-muted">
                {lab.prerequisites.map((p) => <li key={p}>{p}</li>)}
              </ul>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {lab.software_requirements.map((s) => <Badge key={s} tone="accent">{s}</Badge>)}
              </div>
              <h3 className="mt-4 text-xs font-semibold uppercase text-nexus-muted">Starting configuration / scenario</h3>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-nexus-muted">{lab.starting_configuration.map((item) => <li key={item}>{item}</li>)}</ul>
              <div className="mt-4 space-y-1.5 border-t border-nexus-border pt-3">
                <div className="text-xs font-semibold text-nexus-muted">Download Config / Dataset Templates</div>
                {lab.template_files.map((fname) => (
                  <button
                    key={fname}
                    type="button"
                    onClick={() => void apiDownload(`/api/lab-files/${encodeURIComponent(fname)}`, fname)}
                    className="flex w-full items-center justify-between rounded-lg border border-nexus-border bg-nexus-bg/70 px-3 py-1.5 text-left text-xs text-sky-300 hover:border-sky-500/60"
                  >
                    <span className="font-mono">{fname}</span>
                    <Download className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                ))}
              </div>
            </Card>

            <Card className="flex flex-col items-center justify-center border-dashed text-center">
              <ImageOff className="h-8 w-8 text-nexus-muted" aria-hidden="true" />
              <div className="mt-2 text-sm font-medium text-nexus-text">Screenshot belum tersedia</div>
              <p className="mt-1 text-xs text-nexus-muted">{lab.screenshot_status}</p>
            </Card>
          </div>

          {lab.ip_table.length > 0 && (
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
                    {lab.ip_table.map((row) => (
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
          )}

          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <h2 className="mb-2 text-base font-semibold">Evidence requirements &amp; verification</h2>
              <ul className="list-disc space-y-1 pl-5 text-sm text-nexus-muted">{lab.evidence_requirements.map((item) => <li key={item}>{item}</li>)}</ul>
              <h3 className="mt-4 text-xs font-semibold uppercase text-nexus-muted">Expected verification</h3>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-nexus-muted">{lab.verification.map((item) => <li key={item}>{item}</li>)}</ul>
            </Card>
            <Card>
              <h2 className="mb-2 text-base font-semibold">References</h2>
              {lab.references.length ? <ul className="space-y-2 text-sm">{lab.references.map((ref) => <li key={ref.url}><a href={ref.url} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline">{ref.label}</a>{ref.verified && <span className="ml-2 text-xs text-nexus-muted">Verified {ref.verified}</span>}</li>)}</ul> : <p className="text-sm text-nexus-muted">References are listed in the lab template.</p>}
            </Card>
          </div>

          <Card>
            <h2 className="mb-3 text-base font-semibold">Langkah Praktikum</h2>
            <ol className="space-y-4">
              {lab.steps.map((step, i) => (
                <li key={step.title} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-4">
                  <div className="font-medium text-nexus-text">{i + 1}. {step.title}</div>
                  <p className="mt-1 text-sm text-nexus-muted">{step.detail}</p>
                  {step.command && <div className="mt-2.5"><CodeBlock title="Command" code={step.command} /></div>}
                  <div className="mt-2 text-xs text-emerald-300"><strong>Expected output:</strong> {step.expected}</div>
                </li>
              ))}
            </ol>
          </Card>

          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <h2 className="mb-3 text-base font-semibold">Evidence Checklist &amp; Upload</h2>
              <div className="space-y-2.5">
                {lab.checklist.map((item) => (
                  <label key={item} className="flex cursor-pointer items-start gap-2.5 text-sm text-nexus-muted">
                    <input
                      type="checkbox"
                      checked={Boolean(attempt.checklist_state[item])}
                      onChange={(e) =>
                        setAttempt((prev) => ({
                          ...prev,
                          checklist_state: { ...prev.checklist_state, [item]: e.target.checked },
                        }))
                      }
                      className="mt-0.5 h-4 w-4 rounded border-nexus-border bg-nexus-bg"
                    />
                    <span>{item}</span>
                  </label>
                ))}
              </div>

              <div className="mt-4 space-y-2 border-t border-nexus-border pt-4">
                <label htmlFor="evidence-caption" className="block text-xs text-nexus-muted">
                  Keterangan evidence (maks. 5 MB: png/jpg/webp/pdf/txt/log/rsc/xml/pcap/pcapng)
                </label>
                <input
                  id="evidence-caption"
                  value={caption}
                  onChange={(e) => setCaption(e.target.value)}
                  placeholder="Contoh: Screenshot output ping 10.10.20.1"
                  className="w-full rounded-lg border border-nexus-border bg-nexus-bg px-3 py-1.5 text-xs text-nexus-text"
                />
                <label
                  className={`inline-flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium ${
                    attempt.safety_acknowledged && !uploading
                      ? 'border-sky-500/50 bg-sky-500/15 text-sky-200 hover:bg-sky-500/25'
                      : 'cursor-not-allowed border-nexus-border bg-nexus-elevated text-nexus-muted opacity-60'
                  }`}
                >
                  <Upload className="h-4 w-4" aria-hidden="true" />
                  <span>{uploading ? 'Mengunggah...' : 'Pilih & Upload Evidence'}</span>
                  <input
                    type="file"
                    disabled={!attempt.safety_acknowledged || uploading}
                    onChange={(e) => void handleEvidenceUpload(e)}
                    className="hidden"
                  />
                </label>
              </div>

              {attempt.evidence.length > 0 && (
                <ul className="mt-4 space-y-2">
                  {attempt.evidence.map((ev) => (
                    <li key={ev.id} className="flex items-center justify-between gap-2 rounded-lg border border-nexus-border bg-nexus-bg/60 p-2.5 text-xs">
                      <div className="min-w-0">
                        <div className="truncate font-medium text-nexus-text">{ev.original_filename}</div>
                        <div className="truncate font-mono text-[10px] text-nexus-muted">SHA256: {ev.sha256_checksum.slice(0, 16)}...</div>
                      </div>
                      <Button variant="secondary" onClick={() => void apiDownload(`/api/evidence/${ev.id}/download`, ev.original_filename)}>
                        <Download className="h-3.5 w-3.5" aria-hidden="true" />
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card>
              <h2 className="mb-3 text-base font-semibold">Assessment Rubric</h2>
              <div className="space-y-3">
                {lab.rubric.map((r) => (
                  <div key={r.criterion} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3">
                    <div className="flex items-center justify-between text-sm font-medium text-nexus-text">
                      <span>{r.criterion}</span>
                      <Badge tone="accent">{r.weightPercent}%</Badge>
                    </div>
                    <p className="mt-1 text-xs text-nexus-muted">{r.description}</p>
                    <label className="mt-2 flex items-center gap-2 text-xs text-nexus-muted">
                      <span>Skor mandiri (0–100):</span>
                      <input
                        type="number"
                        min={0}
                        max={100}
                        value={attempt.rubric_scores[r.criterion] ?? 0}
                        onChange={(e) =>
                          setAttempt((prev) => ({
                            ...prev,
                            rubric_scores: { ...prev.rubric_scores, [r.criterion]: Number(e.target.value) },
                          }))
                        }
                        className="w-20 rounded border border-nexus-border bg-nexus-surface px-2 py-1 text-xs text-nexus-text"
                      />
                    </label>
                  </div>
                ))}
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button variant="secondary" onClick={() => void saveAttempt(false)}>
                  <Save className="h-4 w-4" aria-hidden="true" /> Simpan Progres
                </Button>
                <Button disabled={!attempt.safety_acknowledged} onClick={() => void saveAttempt(true)}>
                  Selesaikan Lab
                </Button>
              </div>
              {attempt.score_percent !== null && (
                <p className="mt-2 text-xs text-sky-300">Skor rubric berbobot: {attempt.score_percent}%</p>
              )}
              {statusMsg && <p className="mt-2 text-xs text-emerald-300">{statusMsg}</p>}
              {errMsg && <p className="mt-2 text-xs text-rose-300">{errMsg}</p>}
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
      {!labs && <MockDataBanner />}

      <Card className="mb-6">
        <div className="mb-3 flex items-center gap-2">
          <Calculator className="h-4 w-4 text-sky-400" aria-hidden="true" />
          <h2 className="text-base font-semibold">IPv4 Subnetting / CIDR Calculator</h2>
        </div>
        <form onSubmit={(e) => void handleCalcSubnet(e)} className="flex flex-col gap-2 sm:flex-row">
          <label htmlFor="cidr-input" className="sr-only">Alamat IPv4 CIDR</label>
          <input
            id="cidr-input"
            value={cidrInput}
            onChange={(e) => setCidrInput(e.target.value)}
            placeholder="10.10.20.0/26"
            className="w-full max-w-xs rounded-lg border border-nexus-border bg-nexus-bg px-3 py-1.5 font-mono text-sm text-nexus-text"
          />
          <Button type="submit">Hitung</Button>
        </form>
        {subnetErr && <p className="mt-2 text-xs text-rose-300">{subnetErr}</p>}
        {subnetRes && (
          <div className="mt-3 grid gap-2 text-xs sm:grid-cols-3 lg:grid-cols-5">
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-2.5">
              <div className="text-nexus-muted">Network</div>
              <div className="font-mono text-sky-300">{subnetRes.network}/{subnetRes.prefix_length}</div>
            </div>
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-2.5">
              <div className="text-nexus-muted">Netmask</div>
              <div className="font-mono text-nexus-text">{subnetRes.netmask}</div>
            </div>
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-2.5">
              <div className="text-nexus-muted">Usable Range</div>
              <div className="font-mono text-nexus-text">{subnetRes.first_usable} - {subnetRes.last_usable}</div>
            </div>
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-2.5">
              <div className="text-nexus-muted">Broadcast</div>
              <div className="font-mono text-nexus-text">{subnetRes.broadcast}</div>
            </div>
            <div className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-2.5">
              <div className="text-nexus-muted">Usable Hosts</div>
              <div className="font-mono text-emerald-300">{subnetRes.usable_hosts}</div>
            </div>
          </div>
        )}
      </Card>

      <Card className="mb-6">
        <h2 className="mb-3 text-base font-semibold">Alokasi VLSM</h2>
        <form onSubmit={(e) => void handleCalcVlsm(e)} className="space-y-3">
          <label className="block text-xs text-nexus-muted">
            Network induk CIDR
            <input value={vlsmBase} onChange={(e) => setVlsmBase(e.target.value)} className="mt-1 block w-full max-w-xs rounded-lg border border-nexus-border bg-nexus-bg px-3 py-2 font-mono text-sm text-nexus-text" />
          </label>
          <div className="space-y-2">
            {vlsmRows.map((row, index) => (
              <div key={index} className="flex flex-wrap gap-2">
                <label className="sr-only" htmlFor={`vlsm-name-${index}`}>Nama subnet {index + 1}</label>
                <input id={`vlsm-name-${index}`} value={row.name} onChange={(e) => setVlsmRows((old) => old.map((item, i) => i === index ? { ...item, name: e.target.value } : item))} className="min-w-40 rounded-lg border border-nexus-border bg-nexus-bg px-3 py-1.5 text-sm text-nexus-text" placeholder="Nama subnet" />
                <label className="sr-only" htmlFor={`vlsm-hosts-${index}`}>Jumlah host subnet {index + 1}</label>
                <input id={`vlsm-hosts-${index}`} type="number" min="1" max="65534" value={row.required_hosts} onChange={(e) => setVlsmRows((old) => old.map((item, i) => i === index ? { ...item, required_hosts: e.target.value } : item))} className="w-32 rounded-lg border border-nexus-border bg-nexus-bg px-3 py-1.5 font-mono text-sm text-nexus-text" />
                <Button type="button" variant="secondary" disabled={vlsmRows.length <= 1} onClick={() => setVlsmRows((old) => old.filter((_, i) => i !== index))}>Hapus</Button>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="secondary" disabled={vlsmRows.length >= 32} onClick={() => setVlsmRows((old) => [...old, { name: `Subnet ${old.length + 1}`, required_hosts: '10' }])}>Tambah subnet</Button>
            <Button type="submit">Hitung VLSM</Button>
          </div>
        </form>
        {vlsmError && <p className="mt-3 text-xs text-rose-300">{vlsmError}</p>}
        {vlsmResult && (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[620px] text-left text-xs">
              <thead className="border-b border-nexus-border text-nexus-muted"><tr><th className="py-2">Subnet</th><th>Hosts</th><th>Network</th><th>Usable range</th><th>Broadcast</th></tr></thead>
              <tbody className="divide-y divide-nexus-border/60">{vlsmResult.allocations.map((row) => <tr key={row.name}><td className="py-2 text-nexus-text">{row.name}</td><td>{row.required_hosts} / {row.usable_hosts}</td><td className="font-mono text-sky-300">{row.network}</td><td className="font-mono">{row.first_usable} – {row.last_usable}</td><td className="font-mono">{row.broadcast}</td></tr>)}</tbody>
            </table>
          </div>
        )}
      </Card>

      <ArtifactImporterCard />

      <div className="grid gap-5 md:grid-cols-2">
        {list.map((lab) => (
          <Card key={lab.slug} className="flex flex-col justify-between">
            <div>
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge tone="accent">{lab.lab_code}</Badge>
                  <Badge>{lab.level}</Badge>
                </div>
                <StatusBadge status={lab.status} />
              </div>
              <h2 className="text-lg font-semibold text-nexus-text">{lab.title}</h2>
              <p className="mt-1 text-sm text-nexus-muted">{lab.summary}</p>
              <p className="mt-2 text-xs text-amber-200/80">Scope: {lab.trust_boundary}</p>
            </div>
            <div className="mt-4 flex items-center justify-between">
              <span className="text-xs text-nexus-muted">{lab.estimated_minutes} menit</span>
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
