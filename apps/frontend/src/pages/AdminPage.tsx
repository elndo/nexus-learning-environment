import { useState } from 'react';
import { Badge, Card, MockDataBanner, SectionHeader, StatusBadge } from '../components/ui/Primitives';
import { MOCK_ADMIN_CONTENT } from '../data/mockData';
import type { ContentStatus } from '../types/nexus';

const WORKFLOW_STAGES: ContentStatus[] = ['draft', 'in_review', 'verified', 'published', 'deprecated'];

export function AdminPage() {
  const [filterStatus, setFilterStatus] = useState<'ALL' | ContentStatus>('ALL');
  const filtered = MOCK_ADMIN_CONTENT.filter(
    (item) => filterStatus === 'ALL' || item.status === filterStatus,
  );

  return (
    <div>
      <SectionHeader
        title="Content Administration"
        subtitle="Tata kelola konten: Draft → In Review → Verified → Published → Deprecated, versioning, dan metadata lisensi."
      />
      <MockDataBanner note="Kontrol RBAC backend dan mutasi status/versioning aktif mulai Phase 2 & Phase 6." />

      <div className="mb-5 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setFilterStatus('ALL')}
          className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${
            filterStatus === 'ALL'
              ? 'border-sky-500/60 bg-sky-500/20 text-sky-200'
              : 'border-nexus-border bg-nexus-surface text-nexus-muted'
          }`}
        >
          Semua ({MOCK_ADMIN_CONTENT.length})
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

      <Card className="overflow-x-auto">
        <table className="w-full min-w-[680px] text-left text-sm">
          <thead className="border-b border-nexus-border text-xs text-nexus-muted">
            <tr>
              <th className="py-2 pr-3">ID</th>
              <th className="py-2 pr-3">Title</th>
              <th className="py-2 pr-3">Type</th>
              <th className="py-2 pr-3">Version</th>
              <th className="py-2 pr-3">Owner</th>
              <th className="py-2 pr-3">License</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
            {filtered.map((item) => (
              <tr key={item.id}>
                <td className="py-2.5 pr-3 font-mono text-xs text-sky-300">{item.id}</td>
                <td className="py-2.5 pr-3 font-medium text-nexus-text">{item.title}</td>
                <td className="py-2.5 pr-3"><Badge>{item.type}</Badge></td>
                <td className="py-2.5 pr-3 font-mono text-xs">{item.version}</td>
                <td className="py-2.5 pr-3 text-xs">{item.owner}</td>
                <td className="py-2.5 pr-3 text-xs">{item.license}</td>
                <td className="py-2.5"><StatusBadge status={item.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
