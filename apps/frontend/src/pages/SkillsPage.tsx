import { useEffect, useState } from 'react';
import { Badge, Card, MockDataBanner, ProgressBar, SectionHeader } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_SKILLS } from '../data/mockData';
import { apiRequest } from '../lib/api';

interface SkillMatrixRow {
  skill_slug: string;
  domain: string;
  name: string;
  target_role: string;
  level: string;
  best_score: number | null;
  latest_score: number | null;
  evidence_count: number;
  gap_note: string;
  evidence: { source_type: string; source_id: string; score_percent: number; assessed_at: string; note: string }[];
}

export function SkillsPage() {
  const { user, backendOnline } = useAuth();
  const [rows, setRows] = useState<SkillMatrixRow[] | null>(null);
  const [loadError, setLoadError] = useState('');
  useEffect(() => {
    if (!user || !backendOnline) return;
    let active = true;
    apiRequest<SkillMatrixRow[]>('/api/learning/skills/matrix')
      .then((items) => { if (active) setRows(items); })
      .catch(() => { if (active) setLoadError('Skill Matrix tidak dapat dimuat dari backend.'); });
    return () => { active = false; };
  }, [user, backendOnline]);
  const authenticated = Boolean(user && backendOnline);
  const live = authenticated && rows !== null;
  const previewRows = MOCK_SKILLS.map((skill) => ({ skill_slug: skill.id, domain: skill.domain, name: skill.skill, target_role: skill.targetRole, level: 'Preview', best_score: skill.scorePercent, latest_score: skill.scorePercent, evidence_count: skill.evidenceCount, gap_note: skill.gapNote, evidence: [] }));
  const displayRows = authenticated ? rows ?? [] : previewRows;
  return (
    <div>
      <SectionHeader
        title="Skill Matrix & Gap Analysis"
        subtitle="Pemetaan kompetensi dari scored exam objectives dan scored lab rubrics yang tersimpan per pengguna."
      />
      {!authenticated && <MockDataBanner note="Login dan backend lokal diperlukan untuk melihat evidence pribadi. Preview di bawah berlabel data contoh." />}

      {authenticated && rows === null && <div role="status"><Card className="mb-4 text-sm text-nexus-muted">{loadError || 'Memuat hasil assessment tersimpan dari backend lokal…'}</Card></div>}
      <div className="grid gap-4 md:grid-cols-2">
        {displayRows.map((skill) => (
          <Card key={skill.skill_slug}>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <Badge tone="accent">{skill.domain}</Badge>
              <Badge>{skill.evidence_count} scored evidence</Badge>
            </div>
            <h2 className="text-base font-semibold text-nexus-text">{skill.name}</h2>
            <p className="mt-0.5 text-xs text-nexus-muted">Target role: {skill.target_role}</p>
            <div className="mt-3">
              {skill.best_score === null ? <p className="text-xs text-nexus-muted">Belum ada scored assessment.</p> : <ProgressBar value={skill.best_score} label={`${live ? skill.level : 'Preview'} · best scored result`} />}
            </div>
            <p className="mt-2 text-xs text-amber-200/80">Gap analysis: {skill.gap_note}</p>
            {live && skill.evidence.length > 0 && <ul className="mt-3 space-y-1 border-t border-nexus-border pt-2 text-xs text-nexus-muted">{skill.evidence.slice(0, 3).map((item) => <li key={`${item.source_type}:${item.source_id}`}>{item.source_type} · {item.source_id} · {item.score_percent}%</li>)}</ul>}
          </Card>
        ))}
      </div>
    </div>
  );
}
