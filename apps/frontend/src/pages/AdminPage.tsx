import { useCallback, useEffect, useState } from 'react';
import { Badge, Button, Card, MockDataBanner, SectionHeader, StatusBadge } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_ADMIN_CONTENT } from '../data/mockData';
import { ApiError, apiRequest } from '../lib/api';
import type { ContentStatus } from '../types/nexus';

interface AdminContentRow {
  entity_type: string;
  entity_id: string;
  title: string;
  version: string;
  status: ContentStatus;
  updated_at: string;
}

interface MediaAssetRow {
  asset_id: string;
  title: string;
  publisher: string;
  license: string;
  alt_text: string;
  verification_status: string;
}

interface AuditLogRow {
  id: number;
  actor_user_id: number | null;
  action: string;
  resource_type: string;
  resource_id: string;
  created_at: string;
}

interface VersionRow {
  id: number;
  version: string;
  change_summary: string;
  created_at: string;
}

const WORKFLOW_STAGES: ContentStatus[] = ['draft', 'in_review', 'verified', 'published', 'deprecated'];

const NEXT_STAGE_MAP: Record<ContentStatus, ContentStatus[]> = {
  draft: ['in_review', 'deprecated'],
  in_review: ['verified', 'draft', 'deprecated'],
  verified: ['published', 'in_review', 'deprecated'],
  published: ['deprecated', 'in_review'],
  deprecated: ['draft'],
};

export function AdminPage() {
  const { user, backendOnline } = useAuth();
  const [filterStatus, setFilterStatus] = useState<'ALL' | ContentStatus>('ALL');
  const [contentRows, setContentRows] = useState<AdminContentRow[] | null>(null);
  const [mediaRows, setMediaRows] = useState<MediaAssetRow[]>([]);
  const [auditRows, setAuditRows] = useState<AuditLogRow[]>([]);
  const [selectedVersions, setSelectedVersions] = useState<{ label: string; rows: VersionRow[] } | null>(null);
  const [comment, setComment] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const isPrivileged = Boolean(user && (user.roles.includes('admin') || user.roles.includes('editor')));
  const isAdmin = Boolean(user && user.roles.includes('admin'));

  const loadAdminData = useCallback(async () => {
    if (!backendOnline || !isPrivileged) {
      setContentRows(null);
      return;
    }
    setErr('');
    try {
      const [summary, media] = await Promise.all([
        apiRequest<AdminContentRow[]>('/api/admin/content-summary'),
        apiRequest<MediaAssetRow[]>('/api/admin/media'),
      ]);
      setContentRows(summary);
      setMediaRows(media);
      if (isAdmin) {
        const logs = await apiRequest<AuditLogRow[]>('/api/admin/audit-logs');
        setAuditRows(logs.slice(0, 12));
      }
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Gagal memuat data admin.');
    }
  }, [backendOnline, isPrivileged, isAdmin]);

  useEffect(() => {
    void loadAdminData();
  }, [loadAdminData]);

  async function handleTransition(row: AdminContentRow, toStatus: ContentStatus) {
    setMsg('');
    setErr('');
    try {
      await apiRequest(
        `/api/admin/content/${encodeURIComponent(row.entity_type)}/${encodeURIComponent(row.entity_id)}/transition`,
        {
          method: 'POST',
          body: JSON.stringify({ to_status: toStatus, comment }),
        },
      );
      setComment('');
      setMsg(`${row.entity_id} dipindahkan ke status '${toStatus}'.`);
      await loadAdminData();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Transisi status ditolak.');
    }
  }

  async function handleViewVersions(row: AdminContentRow) {
    try {
      const rows = await apiRequest<VersionRow[]>(
        `/api/admin/content/${encodeURIComponent(row.entity_type)}/${encodeURIComponent(row.entity_id)}/versions`,
      );
      setSelectedVersions({ label: `${row.entity_type}:${row.entity_id}`, rows });
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : 'Gagal memuat riwayat versi.');
    }
  }

  const list: AdminContentRow[] =
    contentRows ??
    MOCK_ADMIN_CONTENT.map((item) => ({
      entity_type: item.type.toLowerCase(),
      entity_id: item.id,
      title: item.title,
      version: item.version,
      status: item.status,
      updated_at: item.reviewDate,
    }));

  const filtered = list.filter((item) => filterStatus === 'ALL' || item.status === filterStatus);

  return (
    <div>
      <SectionHeader
        title="Content Administration"
        subtitle="Tata kelola konten: Draft → In Review → Verified → Published → Deprecated, versioning, metadata lisensi, dan audit log."
      />

      {!backendOnline || !isPrivileged ? (
        <MockDataBanner note="Login sebagai Editor atau Administrator dengan backend aktif untuk mengelola siklus hidup konten, media metadata, dan audit log." />
      ) : null}

      {err && (
        <p role="alert" className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {err}
        </p>
      )}
      {msg && (
        <p role="status" className="mb-4 rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-200">
          {msg}
        </p>
      )}

      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setFilterStatus('ALL')}
            className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${
              filterStatus === 'ALL'
                ? 'border-sky-500/60 bg-sky-500/20 text-sky-200'
                : 'border-nexus-border bg-nexus-surface text-nexus-muted'
            }`}
          >
            Semua ({list.length})
          </button>
          {WORKFLOW_STAGES.map((stage) => (
            <button
              key={stage}
              type="button"
              onClick={() => setFilterStatus(stage)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium uppercase ${
                filterStatus === stage
                  ? 'border-sky-500/60 bg-sky-500/20 text-sky-200'
                  : 'border-nexus-border bg-nexus-surface text-nexus-muted'
              }`}
            >
              {stage.replace('_', ' ')}
            </button>
          ))}
        </div>

        {contentRows && (
          <input
            aria-label="Catatan review konten"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Catatan review / perubahan..."
            className="w-full max-w-xs rounded-lg border border-nexus-border bg-nexus-surface px-3 py-1.5 text-xs text-nexus-text"
          />
        )}
      </div>

      <Card className="mb-6 overflow-x-auto">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead className="border-b border-nexus-border text-xs text-nexus-muted">
            <tr>
              <th className="py-2 pr-3">ID</th>
              <th className="py-2 pr-3">Title</th>
              <th className="py-2 pr-3">Type</th>
              <th className="py-2 pr-3">Version</th>
              <th className="py-2 pr-3">Status</th>
              {contentRows && <th className="py-2">Workflow Actions</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
            {filtered.map((item) => (
              <tr key={`${item.entity_type}-${item.entity_id}`}>
                <td className="py-2.5 pr-3 font-mono text-xs text-sky-300">{item.entity_id}</td>
                <td className="py-2.5 pr-3 font-medium text-nexus-text">{item.title}</td>
                <td className="py-2.5 pr-3"><Badge>{item.entity_type}</Badge></td>
                <td className="py-2.5 pr-3 font-mono text-xs">{item.version}</td>
                <td className="py-2.5 pr-3"><StatusBadge status={item.status} /></td>
                {contentRows && (
                  <td className="py-2.5">
                    <div className="flex flex-wrap gap-1.5">
                      {NEXT_STAGE_MAP[item.status].map((nextStage) => {
                        if (nextStage === 'published' && !isAdmin) return null;
                        return (
                          <Button
                            key={nextStage}
                            variant="secondary"
                            className="px-2 py-1 text-[11px]"
                            onClick={() => void handleTransition(item, nextStage)}
                          >
                            → {nextStage}
                          </Button>
                        );
                      })}
                      <Button
                        variant="ghost"
                        className="px-2 py-1 text-[11px]"
                        onClick={() => void handleViewVersions(item)}
                      >
                        Versions
                      </Button>
                    </div>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      {selectedVersions && (
        <Card className="mb-6">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-semibold">Riwayat Versi: {selectedVersions.label}</h2>
            <Button variant="ghost" onClick={() => setSelectedVersions(null)}>Tutup</Button>
          </div>
          {selectedVersions.rows.length === 0 ? (
            <p className="text-xs text-nexus-muted">Belum ada catatan transisi versi untuk item ini.</p>
          ) : (
            <ul className="space-y-1.5 text-xs text-nexus-muted">
              {selectedVersions.rows.map((v) => (
                <li key={v.id} className="rounded border border-nexus-border bg-nexus-bg/70 p-2">
                  <span className="font-mono text-sky-300">v{v.version}</span> — {v.change_summary}
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}

      {mediaRows.length > 0 && (
        <Card className="mb-6 overflow-x-auto">
          <h2 className="mb-3 text-base font-semibold">Media &amp; License Metadata</h2>
          <table className="w-full min-w-[600px] text-left text-xs">
            <thead className="border-b border-nexus-border text-nexus-muted">
              <tr>
                <th className="py-2 pr-3">Asset ID</th>
                <th className="py-2 pr-3">Title</th>
                <th className="py-2 pr-3">Publisher / License</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
              {mediaRows.map((m) => (
                <tr key={m.asset_id}>
                  <td className="py-2 pr-3 font-mono text-sky-300">{m.asset_id}</td>
                  <td className="py-2 pr-3 text-nexus-text">{m.title}</td>
                  <td className="py-2 pr-3">{m.publisher} • {m.license}</td>
                  <td className="py-2"><Badge tone={m.verification_status === 'Verified' ? 'ok' : 'warn'}>{m.verification_status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {auditRows.length > 0 && (
        <Card className="overflow-x-auto">
          <h2 className="mb-3 text-base font-semibold">Audit Log Terbaru (Administrator)</h2>
          <table className="w-full min-w-[560px] text-left text-xs">
            <thead className="border-b border-nexus-border text-nexus-muted">
              <tr>
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Resource</th>
                <th className="py-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
              {auditRows.map((a) => (
                <tr key={a.id}>
                  <td className="py-2 pr-3 font-mono text-sky-300">{a.action}</td>
                  <td className="py-2 pr-3">{a.resource_type} {a.resource_id}</td>
                  <td className="py-2">{a.created_at.slice(0, 19).replace('T', ' ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
