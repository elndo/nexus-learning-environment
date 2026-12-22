import { ExternalLink } from 'lucide-react';
import { Badge, Card, MockDataBanner, SectionHeader } from '../components/ui/Primitives';
import { MOCK_SOURCES } from '../data/mockData';

export function ResourcesPage() {
  return (
    <div>
      <SectionHeader
        title="Resource Library & Source Registry"
        subtitle="Daftar sumber resmi vendor, standar industri (RFC/NIST/OWASP/MITRE), lisensi, dan status verifikasi."
      />
      <MockDataBanner note="Menampilkan subset representatif. Registri lengkap tersimpan di references/source-registry.csv dan akan disinkronkan ke DB pada Phase 2–3." />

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
            {MOCK_SOURCES.map((s) => (
              <tr key={s.sourceId}>
                <td className="py-2.5 pr-3 font-mono text-xs text-sky-300">{s.sourceId}</td>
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
