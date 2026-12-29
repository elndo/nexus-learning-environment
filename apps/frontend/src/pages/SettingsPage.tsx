import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Database, Download, HardDrive, Lock, RotateCcw, Smartphone, Trash2 } from 'lucide-react';
import { Badge, Button, Card, Modal, SectionHeader } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { ApiError, apiDownload, apiRequest } from '../lib/api';
import {
  clearAllOfflineCaches,
  downloadOfflinePack,
  listDownloadedPacks,
  removeOfflinePack,
  type OfflinePackBundle,
  type OfflinePackMeta,
} from '../lib/offlinePacks';

interface BackupRow {
  filename: string;
  size_bytes: number;
  sha256_checksum: string;
  includes_assets: boolean;
  verified_at: string | null;
}

interface RestorePreview {
  filename: string;
  integrity_ok: boolean;
  app_version: string;
  created_at: string;
  includes_evidence: boolean;
  file_count: number;
  warning: string;
}

export function SettingsPage() {
  const { user, backendOnline } = useAuth();
  const isAdmin = Boolean(user && user.roles.includes('admin'));

  const [availablePacks, setAvailablePacks] = useState<OfflinePackMeta[]>([]);
  const [downloaded, setDownloaded] = useState<OfflinePackBundle[]>([]);
  const [busyPack, setBusyPack] = useState<string | null>(null);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  // Backup & Restore state (Admin only)
  const [backups, setBackups] = useState<BackupRow[]>([]);
  const [includeEvidence, setIncludeEvidence] = useState(true);
  const [backupBusy, setBackupBusy] = useState(false);
  const [restorePreview, setRestorePreview] = useState<RestorePreview | null>(null);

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

  const refreshBackups = useCallback(async () => {
    if (!backendOnline || !isAdmin) {
      setBackups([]);
      return;
    }
    try {
      const rows = await apiRequest<BackupRow[]>('/api/backups');
      setBackups(rows);
    } catch {
      setBackups([]);
    }
  }, [backendOnline, isAdmin]);

  useEffect(() => {
    void refreshPacks();
  }, [refreshPacks]);

  useEffect(() => {
    void refreshBackups();
  }, [refreshBackups]);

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

  async function handleCreateBackup() {
    setErr('');
    setMsg('');
    setBackupBusy(true);
    try {
      const res = await apiRequest<{ filename: string; file_count: number }>('/api/backups', {
        method: 'POST',
        body: JSON.stringify({ include_evidence: includeEvidence }),
      });
      setMsg(`Backup '${res.filename}' dibuat (${res.file_count} file, terverifikasi SHA-256).`);
      await refreshBackups();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Gagal membuat backup.');
    } finally {
      setBackupBusy(false);
    }
  }

  async function handleVerifyBackup(filename: string) {
    setErr('');
    setMsg('');
    try {
      const res = await apiRequest<{ integrity_ok: boolean; file_count: number }>(
        `/api/backups/${encodeURIComponent(filename)}/verify`,
        { method: 'POST' },
      );
      setMsg(`Verifikasi '${filename}': integrity=${String(res.integrity_ok)} (${res.file_count} file).`);
      await refreshBackups();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Verifikasi backup gagal.');
    }
  }

  async function handlePreviewRestore(filename: string) {
    setErr('');
    setMsg('');
    try {
      const prev = await apiRequest<RestorePreview>('/api/backups/restore/preview', {
        method: 'POST',
        body: JSON.stringify({ filename }),
      });
      setRestorePreview(prev);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Preview restore gagal.');
    }
  }

  async function handleConfirmRestore() {
    if (!restorePreview) return;
    setErr('');
    setMsg('');
    setBackupBusy(true);
    try {
      await apiRequest('/api/backups/restore', {
        method: 'POST',
        body: JSON.stringify({ filename: restorePreview.filename, confirm_overwrite: true }),
      });
      setMsg(`Database berhasil dipulihkan dari '${restorePreview.filename}'.`);
      setRestorePreview(null);
      await refreshBackups();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Restore gagal.');
    } finally {
      setBackupBusy(false);
    }
  }

  const downloadedIds = new Set(downloaded.map((d) => d.pack_id));

  return (
    <div>
      <SectionHeader
        title="Offline Packs, Backup & Settings"
        subtitle="Pengelolaan offline lesson packs (PWA Cache API), backup/restore database terverifikasi, dan panduan LAN opt-in."
      />

      {msg && <p role="status" className="mb-4 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-200">{msg}</p>}
      {err && <p role="alert" className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{err}</p>}

      <div className="mb-6 grid gap-5 md:grid-cols-3">
        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Lock className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">Network Binding</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Default bind hanya pada <code className="text-sky-300">127.0.0.1</code> (localhost). Eksposur LAN bersifat opt-in eksplisit lewat <code className="text-sky-300">scripts/start-lan-optin.ps1</code>.
          </p>
          <div className="mt-3">
            <Badge tone="ok">Localhost Default</Badge>
          </div>
        </Card>

        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Smartphone className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">LAN HTTPS &amp; Firewall</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Akses mobile LAN membutuhkan sertifikat lokal (`mkcert`) dan aturan Windows Firewall profil Private saja. Lihat <code className="text-sky-300">docs/guides/LAN_HTTPS_AND_FIREWALL.md</code>.
          </p>
          <div className="mt-3">
            <Badge tone="accent">Documented Opt-In</Badge>
          </div>
        </Card>

        <Card>
          <div className="mb-2 flex items-center gap-2 text-sky-400">
            <Database className="h-4 w-4" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-nexus-text">Backup &amp; Restore</h2>
          </div>
          <p className="text-xs text-nexus-muted">
            Snapshot SQLite + evidence terverifikasi SHA-256 ke direktori <code className="text-sky-300">backups/</code> dengan preview &amp; konfirmasi restore eksplisit.
          </p>
          <div className="mt-3">
            <Badge tone={isAdmin ? 'ok' : 'default'}>{isAdmin ? 'Admin Ready' : 'Admin Only'}</Badge>
          </div>
        </Card>
      </div>

      {isAdmin && backendOnline && (
        <Card className="mb-6">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Database className="h-4 w-4 text-sky-400" aria-hidden="true" />
              <h2 className="text-base font-semibold">Backup &amp; Restore Database (Administrator)</h2>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <label className="flex cursor-pointer items-center gap-1.5 text-xs text-nexus-muted">
                <input
                  type="checkbox"
                  checked={includeEvidence}
                  onChange={(e) => setIncludeEvidence(e.target.checked)}
                  className="h-4 w-4 rounded border-nexus-border bg-nexus-bg"
                />
                <span>Sertakan file evidence</span>
              </label>
              <Button disabled={backupBusy} onClick={() => void handleCreateBackup()}>
                {backupBusy ? 'Memproses...' : 'Buat Backup Sekarang'}
              </Button>
            </div>
          </div>

          {backups.length === 0 ? (
            <p className="text-xs text-nexus-muted">Belum ada archive backup di folder `backups/`.</p>
          ) : (
            <div className="space-y-2">
              {backups.map((b) => (
                <div
                  key={b.filename}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-nexus-border bg-nexus-bg/70 p-3 text-xs"
                >
                  <div>
                    <div className="font-mono font-medium text-nexus-text">{b.filename}</div>
                    <div className="text-nexus-muted">
                      {Math.max(1, Math.round(b.size_bytes / 1024))} KB • SHA256: {b.sha256_checksum.slice(0, 14)}...
                      {b.verified_at ? ' • Terverifikasi' : ''}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    <Button variant="secondary" onClick={() => void handleVerifyBackup(b.filename)}>
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" /> Verify
                    </Button>
                    <Button variant="secondary" onClick={() => void apiDownload(`/api/backups/${encodeURIComponent(b.filename)}/download`, b.filename)}>
                      <Download className="h-3.5 w-3.5" aria-hidden="true" /> Unduh
                    </Button>
                    <Button variant="danger" onClick={() => void handlePreviewRestore(b.filename)}>
                      <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" /> Restore
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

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
                      <Button disabled={busyPack === p.pack_id} onClick={() => void handleDownload(p.pack_id)}>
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

      <Modal
        open={Boolean(restorePreview)}
        title="Konfirmasi Restore Database"
        onClose={() => setRestorePreview(null)}
      >
        {restorePreview && (
          <div className="space-y-3 text-xs text-nexus-muted">
            <p>{restorePreview.warning}</p>
            <div className="rounded-lg border border-nexus-border bg-nexus-bg p-3 font-mono">
              <div>File: {restorePreview.filename}</div>
              <div>App version: {restorePreview.app_version}</div>
              <div>Files: {restorePreview.file_count} (evidence: {String(restorePreview.includes_evidence)})</div>
              <div>Integrity: {restorePreview.integrity_ok ? 'OK' : 'FAILED'}</div>
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="secondary" onClick={() => setRestorePreview(null)}>Batal</Button>
              <Button variant="danger" disabled={backupBusy} onClick={() => void handleConfirmRestore()}>
                Ya, Timpa &amp; Pulihkan
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
