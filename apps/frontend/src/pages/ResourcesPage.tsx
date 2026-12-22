import { useEffect, useState } from 'react';
import { ExternalLink } from 'lucide-react';
import { Badge, Card, MockDataBanner, SectionHeader } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_SOURCES } from '../data/mockData';
import { apiRequest } from '../lib/api';

interface ApiSource {
  source_id: string;
  category: string;
  publisher: string;
  title: string;
  url: string;
  version: string;
  license: string;
  status: string;
}

export function ResourcesPage() {
  const { backendOnline } = useAuth();
  const [rows, setRows] = useState<ApiSource[] | null>(null);
  const [cat, setCat] = useState('ALL');

  useEffect(() => {
    if (!backendOnline) return;
    let active = true;
    apiRequest<ApiSource[]>('/api/resources')
      .then((data) => {
        if (active) setRows(data);
      })
      .catch(() => {
        if (active) setRows(null);
      });
    return () => {
      active = false;
    };
  }, [backendOnline]);

  const list: ApiSource[] =
    rows ??
    MOCK_SOURCES.map((s) => ({
      source_id: s.sourceId,
      category: s.category,
      publisher: s.publisher,
      title: s.title,
      url: s.url,
      version: s.version,
      license: s.license,
      status: s.status,
    }));

  const categories = ['ALL', ...Array.from(new Set(list.map((r) => r.category)))];
  const filtered = list.filter((r) => cat === 'ALL' || r.category === cat);

  return (
    <div>
      <SectionHeader
        title="Resource Library & Source Registry"
        subtitle="Daftar sumber resmi vendor, standar industri (RFC/NIST/OWASP/MITRE), lisensi, dan status verifikasi."
      />
      {!rows && (
        <MockDataBanner note="Menampilkan subset representatif offline. Registri lengkap tersimpan di references/source-registry.csv dan database." />
      )}

      <div className="mb-4 flex flex-wrap gap-2">
        {categories.map((c) => (
          <button
            key={c}
            type="button"
            onClick={() => setCat(c)}
            className={`rounded-lg border px-2.5 py-1 text-xs font-medium ${
              cat === c
                ? 'border-sky-500/60 bg-sky-500/20 text-sky-200'
                : 'border-nexus-border bg-nexus-surface text-nexus-muted hover:text-nexus-text'
            }`}
          >
            {c === 'ALL' ? `Semua (${list.length})` : c}
          </button>
        ))}
      </div>

      <Card className="overflow-x-auto">
        <table className="w-full min-w-[680px] text-left text-sm">
          <thead className="border-b border-nexus-border text-xs text-nexus-muted">
            <tr>
              <th className="py-2 pr-3">ID</th>
              <th className="py-2 pr-3">Category</th>
              <th className="py-2 pr-3">Title &amp; Publisher</th>
              <th className="py-2 pr-3">Version</th>
              <th className="py-2 pr-3">License</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
            {filtered.map((s) => (
              <tr key={s.source_id}>
                <td className="py-2.5 pr-3 font-mono text-xs text-sky-300">{s.source_id}</td>
                <td className="py-2.5 pr-3"><Badge>{s.category}</Badge></td>
                <td className="py-2.5 pr-3">
                  <a
                    href={s.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-nexus-text hover:text-sky-300"
                  >
                    {s.title} <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </a>
                  <div className="text-xs text-nexus-muted">{s.publisher}</div>
                </td>
                <td className="py-2.5 pr-3 text-xs">{s.version}</td>
                <td className="py-2.5 pr-3 text-xs">{s.license}</td>
                <td className="py-2.5">
                  <Badge tone={s.status === 'Needs Verification' ? 'warn' : 'accent'}>{s.status}</Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
