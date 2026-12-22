import { useEffect, useState } from 'react';
import { AlertCircle, ExternalLink } from 'lucide-react';
import { Badge, Card, MockDataBanner, SectionHeader } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_CERTIFICATIONS } from '../data/mockData';
import { apiRequest } from '../lib/api';

interface ApiCert {
  code: string;
  vendor: string;
  title: string;
  version: string;
  effective_date: string;
  source_url: string;
  verification_status: string;
  note: string;
}

export function CertificationsPage() {
  const { backendOnline } = useAuth();
  const [certs, setCerts] = useState<ApiCert[] | null>(null);

  useEffect(() => {
    if (!backendOnline) return;
    let active = true;
    apiRequest<ApiCert[]>('/api/certifications')
      .then((rows) => {
        if (active) setCerts(rows);
      })
      .catch(() => {
        if (active) setCerts(null);
      });
    return () => {
      active = false;
    };
  }, [backendOnline]);

  const list: ApiCert[] =
    certs ??
    MOCK_CERTIFICATIONS.map((c) => ({
      code: c.code,
      vendor: c.vendor,
      title: c.title,
      version: c.version,
      effective_date: c.effectiveDate,
      source_url: c.sourceUrl,
      verification_status: c.verificationStatus,
      note: c.note,
    }));

  return (
    <div>
      <SectionHeader
        title="Certification Center"
        subtitle="Blueprint sertifikasi berversi dengan tanggal efektif dan status verifikasi resmi vendor."
      />
      {!certs && <MockDataBanner />}

      <div className="mb-5 rounded-xl border border-sky-500/40 bg-sky-500/10 p-4 text-xs text-sky-100">
        <div className="flex items-start gap-2.5">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-sky-300" aria-hidden="true" />
          <p>
            <strong>Transisi Cisco CCNA 200-301 (Terverifikasi 2026-12-22):</strong> Hari terakhir ujian <strong>v1.1</strong> adalah <strong>2 Februari 2027</strong>; hari pertama ujian <strong>v2.0</strong> adalah <strong>3 Februari 2027</strong>. Keduanya disimpan sebagai blueprint terpisah.
          </p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {list.map((cert) => (
          <Card key={cert.code}>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <Badge tone="accent">{cert.vendor}</Badge>
              <Badge tone={cert.verification_status === 'Verified' ? 'ok' : 'warn'}>
                {cert.verification_status}
              </Badge>
            </div>
            <h2 className="text-base font-semibold text-nexus-text">{cert.title}</h2>
            <p className="mt-1 text-xs text-nexus-muted">
              Kode: <span className="font-mono text-nexus-text">{cert.code}</span> • Versi: {cert.version}
            </p>
            <p className="mt-0.5 text-xs text-sky-300">{cert.effective_date}</p>
            <p className="mt-2 text-sm text-nexus-muted">{cert.note}</p>
            <a
              href={cert.source_url}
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
