import { useCallback, useEffect, useState } from 'react';
import { Database, Download, HardDrive, Lock, Smartphone, Trash2 } from 'lucide-react';
import { Badge, Button, Card, SectionHeader } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';
import {
  clearAllOfflineCaches,
  downloadOfflinePack,
  listDownloadedPacks,
  removeOfflinePack,
  type OfflinePackBundle,
  type OfflinePackMeta,
} from '../lib/offlinePacks';

export function SettingsPage() {
  const { backendOnline } = useAuth();
  const [availablePacks, setAvailablePacks] = useState<OfflinePackMeta[]>([]);
  const [downloaded, setDownloaded] = useState<OfflinePackBundle[]>([]);
  const [busyPack, setBusyPack] = useState<string | null>(null);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const refreshPacks = useCallback(async () => {
    const local = await listDownloadedPacks();
    setDownloaded(local);
    if (backendOnline) {
      try {
        const remote = await apiRequest<OfflinePackMeta[]>('/api/offline/packs');
        setAvailablePacks(remote);
      } catch {
        setAvailablePacks([]);
      }
    }
  }, [backendOnline]);

  useEffect(() => {
    void refreshPacks();
  }, [refreshPacks]);

  async function handleDownload(packId: string) {
    setBusyPack(packId);
    setErr('');
    setMsg('');
    try {
      const bundle = await downloadOfflinePack(packId);
      setMsg(`Offline pack '${bundle.title}' (${bundle.lessons.length} lesson) tersimpan di Cache API.`);
      await refreshPacks();
    } catch (e) {
      setErr(e instanceof Error ? e.message : 'Gagal mengunduh offline pack.');
    } finally {
      setBusyPack(null);
    }
  }

  async function handleRemove(packId: string) {
    await removeOfflinePack(packId);
    setMsg(`Offline pack '${packId}' dihapus dari cache lokal.`);
    await refreshPacks();
  }

  async function handleClearAll() {
    await clearAllOfflineCaches();
    setMsg('Seluruh cache offline lesson pack dibersihkan.');
    await refreshPacks();
  }

  const downloadedIds = new Set(downloaded.map((d) => d.pack_id));

  return (
    <div>
      <SectionHeader
        title="Offline Packs, Backup & Settings"
        subtitle="Pengelolaan offline lesson packs (PWA Cache API), status binding localhost, dan kesiapan backup."
      />

      <div className="mb-6 grid gap-5 md:grid-cols-3">
        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Lock className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">Network Binding</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Default bind hanya pada <code className="text-sky-300">127.0.0.1</code> (localhost). Eksposur LAN bersifat opt-in eksplisit.
          </p>
          <div className="mt-3">
            <Badge tone="ok">Localhost Default</Badge>
          </div>
        </Card>

        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Smartphone className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">PWA &amp; Service Worker</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Cache shell (`nexus-shell-v1`) dan explicit lesson packs (`nexus-packs-v1`). Endpoint autentikasi &amp; data pribadi tidak pernah di-cache oleh Service Worker.
          </p>
          <div className="mt-3">
            <Badge tone="accent">Versioned Cache</Badge>
          </div>
        </Card>

        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Database className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">Backup &amp; Restore</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Snapshot SQLite + evidence terverifikasi SHA-256 ke direktori <code className="text-sky-300">backups/</code> (Phase 7B).
          </p>
          <div className="mt-3">
            <Badge tone="warn">Phase 7B</Badge>
          </div>
        </Card>
      </div>

      <Card>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <HardDrive className="h-4 w-4 text-sky-400" aria-hidden="true" />
            <h2 className="text-base font-semibold">Explicit Offline Lesson Packs</h2>
          </div>
          {downloaded.length > 0 && (
            <Button variant="danger" onClick={() => void handleClearAll()}>
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" /> Bersihkan Cache Pack ({downloaded.length})
            </Button>
          )}
        </div>
        <p className="mb-4 text-xs text-nexus-muted">
          Pilih course pack untuk dibaca saat offline (hanya materi pelajaran non-PII; progres/ujian/evidence tetap membutuhkan backend lokal).
        </p>

        {msg && <p role="status" className="mb-3 text-xs text-emerald-300">{msg}</p>}
        {err && <p role="alert" className="mb-3 text-xs text-rose-300">{err}</p>}

        {availablePacks.length > 0 ? (
          <div className="space-y-2.5">
            {availablePacks.map((p) => {
              const isSaved = downloadedIds.has(p.pack_id);
              return (
                <div
                  key={p.pack_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-nexus-border bg-nexus-bg/70 p-3"
                >
                  <div>
                    <div className="text-sm font-medium text-nexus-text">{p.title}</div>
                    <div className="text-xs text-nexus-muted">
                      {p.domain} • {p.lesson_count} lesson • v{p.version} • ~{Math.max(1, Math.round(p.approx_bytes / 1024))} KB
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {isSaved ? (
                      <>
                        <Badge tone="ok">Tersimpan Offline</Badge>
                        <Button variant="secondary" onClick={() => void handleRemove(p.pack_id)}>
                          Hapus
                        </Button>
                      </>
                    ) : (
                      <Button
                        disabled={busyPack === p.pack_id}
                        onClick={() => void handleDownload(p.pack_id)}
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden="true" />
                        {busyPack === p.pack_id ? 'Mengunduh...' : 'Unduh Pack'}
                      </Button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-xs text-nexus-muted">
            {downloaded.length > 0
              ? `Tersimpan ${downloaded.length} offline pack di browser. Jalankan backend untuk melihat/memperbarui katalog pack.`
              : 'Jalankan backend lokal untuk mengunduh offline lesson packs.'}
          </p>
        )}
      </Card>
    </div>
  );
}
