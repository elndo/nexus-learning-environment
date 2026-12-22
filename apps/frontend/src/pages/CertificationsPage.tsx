import { AlertCircle, ExternalLink } from 'lucide-react';
import { Badge, Card, MockDataBanner, SectionHeader } from '../components/ui/Primitives';
import { MOCK_CERTIFICATIONS } from '../data/mockData';

export function CertificationsPage() {
  return (
    <div>
      <SectionHeader
        title="Certification Center"
        subtitle="Blueprint sertifikasi berversi dengan tanggal efektif dan status verifikasi resmi vendor."
      />
      <MockDataBanner />

      <div className="mb-5 rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-xs text-amber-100">
        <div className="flex items-start gap-2.5">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" aria-hidden="true" />
          <p>
            <strong>Catatan Akurasi CCNA:</strong> Spesifikasi baseline menyebut transisi Cisco CCNA 200-301 v1.1 ke v2.0 ditargetkan pada Februari 2027. Blueprint aktif belum diterbitkan sebelum pemeriksaan ulang sumber resmi Cisco pada Phase 3.
          </p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {MOCK_CERTIFICATIONS.map((cert) => (
          <Card key={cert.code}>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <Badge tone="accent">{cert.vendor}</Badge>
              <Badge tone={cert.verificationStatus === 'Verified' ? 'ok' : 'warn'}>
                {cert.verificationStatus}
              </Badge>
            </div>
            <h2 className="text-base font-semibold text-nexus-text">{cert.title}</h2>
            <p className="mt-1 text-xs text-nexus-muted">
              Kode: <span className="font-mono text-nexus-text">{cert.code}</span> • Versi: {cert.version}
            </p>
            <p className="mt-2 text-sm text-nexus-muted">{cert.note}</p>
            <a
              href={cert.sourceUrl}
              target="_blank"
              rel="noreferrer"
              className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-sky-400 hover:underline"
            >
              Sumber resmi vendor <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          </Card>
        ))}
      </div>
    </div>
  );
}
