import { Database, Lock, Smartphone } from 'lucide-react';
import { Badge, Card, MockDataBanner, SectionHeader } from '../components/ui/Primitives';

export function SettingsPage() {
  return (
    <div>
      <SectionHeader
        title="Backup, Restore & Settings"
        subtitle="Pengaturan lokal, status binding jaringan, keamanan PWA mobile LAN, dan kesiapan backup."
      />
      <MockDataBanner note="Fitur ekspor/impor backup SQLite terverifikasi SHA-256 dan pengaturan tersimpan aktif mulai Phase 2 & Phase 7." />

      <div className="grid gap-5 md:grid-cols-3">
        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Lock className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">Network Binding</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Default bind hanya pada <code className="text-sky-300">127.0.0.1</code> (localhost). Eksposur LAN &amp; internet publik nonaktif secara default.
          </p>
          <div className="mt-3">
            <Badge tone="ok">Localhost Only</Badge>
          </div>
        </Card>

        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Smartphone className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">Mobile LAN &amp; PWA</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Installable PWA melalui IP LAN membutuhkan Local HTTPS (`mkcert` CA lokal). Dijadwalkan opt-in pada Phase 7 dengan persetujuan eksplisit.
          </p>
          <div className="mt-3">
            <Badge tone="warn">Planned — Phase 7</Badge>
          </div>
        </Card>

        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Database className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">Backup &amp; Restore</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Backup lokal akan menyimpan snapshot SQLite, manifest checksum SHA-256, dan aset opsional ke folder <code className="text-sky-300">backups/</code>.
          </p>
          <div className="mt-3">
            <Badge tone="warn">Planned — Phase 7</Badge>
          </div>
        </Card>
      </div>
    </div>
  );
}
