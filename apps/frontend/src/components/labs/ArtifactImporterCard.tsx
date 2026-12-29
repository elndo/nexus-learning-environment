import { useEffect, useState } from 'react';
import { FileCode2, Upload } from 'lucide-react';
import { Badge, Card } from '../ui/Primitives';
import { useAuth } from '../../context/AuthContext';
import { ApiError, apiRequest } from '../../lib/api';

interface ImportedArtifactRow {
  id: number;
  artifact_type: string;
  original_filename: string;
  sha256_checksum: string;
  summary: Record<string, unknown>;
  created_at: string;
}

export function ArtifactImporterCard() {
  const { user, backendOnline } = useAuth();
  const [items, setItems] = useState<ImportedArtifactRow[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [msg, setMsg] = useState('');

  useEffect(() => {
    if (!user || !backendOnline) {
      setItems([]);
      return;
    }
    apiRequest<ImportedArtifactRow[]>('/api/imports')
      .then(setItems)
      .catch(() => setItems([]));
  }, [user, backendOnline]);

  async function handleImport(kind: 'pcap' | 'nmap-xml', file: File | undefined) {
    if (!file) return;
    setErr('');
    setMsg('');
    if (!user || !backendOnline) {
      setErr('Login dan backend aktif diperlukan untuk mengimpor artefak.');
      return;
    }
    setBusy(true);
    try {
      const form = new FormData();
      form.append('file', file);
      const created = await apiRequest<ImportedArtifactRow>(`/api/imports/${kind}`, {
        method: 'POST',
        body: form,
      });
      setItems((prev) => [created, ...prev]);
      setMsg(`Berhasil mem-parse ${created.original_filename} (${created.artifact_type}).`);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Gagal mem-parse artefak.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="mb-6">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <FileCode2 className="h-4 w-4 text-sky-400" aria-hidden="true" />
          <h2 className="text-base font-semibold">Safe PCAP / PCAPNG &amp; Nmap XML Importer</h2>
        </div>
        <Badge tone="accent">Passive parser only • No scan exec</Badge>
      </div>
      <p className="mb-3 text-xs text-nexus-muted">
        Impor metadata capture Wireshark (`.pcap`/`.pcapng`, maks 5 MB) atau laporan Nmap XML (`.xml`, maks 2 MB via `defusedxml`) dari lab terotorisasi milik Anda.
      </p>

      <div className="flex flex-wrap gap-2">
        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/15 px-3 py-1.5 text-xs font-medium text-sky-200 hover:bg-sky-500/25">
          <Upload className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{busy ? 'Memproses...' : 'Impor PCAP / PCAPNG'}</span>
          <input
            type="file"
            accept=".pcap,.pcapng"
            disabled={busy}
            onChange={(e) => {
              void handleImport('pcap', e.target.files?.[0]);
              e.target.value = '';
            }}
            className="hidden"
          />
        </label>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/25">
          <Upload className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{busy ? 'Memproses...' : 'Impor Nmap XML'}</span>
          <input
            type="file"
            accept=".xml"
            disabled={busy}
            onChange={(e) => {
              void handleImport('nmap-xml', e.target.files?.[0]);
              e.target.value = '';
            }}
            className="hidden"
          />
        </label>
      </div>

      {msg && <p role="status" className="mt-2 text-xs text-emerald-300">{msg}</p>}
      {err && <p role="alert" className="mt-2 text-xs text-rose-300">{err}</p>}

      {items.length > 0 && (
        <ul className="mt-3 space-y-2 border-t border-nexus-border pt-3 text-xs">
          {items.slice(0, 5).map((art) => (
            <li key={art.id} className="rounded-lg border border-nexus-border bg-nexus-bg/60 p-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium text-nexus-text">{art.original_filename}</span>
                <Badge>{art.artifact_type}</Badge>
              </div>
              <div className="mt-1 font-mono text-[11px] text-nexus-muted">
                {art.artifact_type === 'pcap_meta'
                  ? `Format: ${String(art.summary.format ?? '')} • Packets: ${String(art.summary.packet_count ?? 0)}`
                  : `Hosts: ${String(art.summary.host_count ?? 0)} • ${String(art.summary.safety_note ?? '')}`}
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
