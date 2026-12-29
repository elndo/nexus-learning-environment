import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download } from 'lucide-react';
import { Badge, Button, Card, MockDataBanner, ProgressBar, SectionHeader } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_SKILLS } from '../data/mockData';
import { apiDownload, apiRequest } from '../lib/api';

interface SkillRecommendation {
  lessons: { slug: string; title: string }[];
  labs: { slug: string; lab_code: string; title: string }[];
  tickets: { ticket_code: string; title: string; role_track: string }[];
}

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
  recommendations?: SkillRecommendation;
}

export function SkillsPage() {
  const { user, backendOnline } = useAuth();
  const [rows, setRows] = useState<SkillMatrixRow[] | null>(null);
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    if (!user || !backendOnline) return;
    let active = true;
    apiRequest<SkillMatrixRow[]>('/api/learning/skills/matrix')
      .then((items) => {
        if (active) setRows(items);
      })
      .catch(() => {
        if (active) setLoadError('Skill Matrix tidak dapat dimuat dari backend.');
      });
    return () => {
      active = false;
    };
  }, [user, backendOnline]);

  const authenticated = Boolean(user && backendOnline);
  const live = authenticated && rows !== null;
  const previewRows: SkillMatrixRow[] = MOCK_SKILLS.map((skill) => ({
    skill_slug: skill.id,
    domain: skill.domain,
    name: skill.skill,
    target_role: skill.targetRole,
    level: 'Preview',
    best_score: skill.scorePercent,
    latest_score: skill.scorePercent,
    evidence_count: skill.evidenceCount,
    gap_note: skill.gapNote,
    evidence: [],
  }));
  const displayRows = authenticated ? rows ?? [] : previewRows;

  return (
    <div>
      <SectionHeader
        title="Skill Matrix & Gap Analysis"
        subtitle="Pemetaan kompetensi dari exam objectives, lab rubrics, dan simulasi karier yang tersimpan per pengguna."
        action={
          live ? (
            <Button
              variant="secondary"
              onClick={() => void apiDownload('/api/learning/skills/portfolio', 'nexus-skill-portfolio.json')}
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Ekspor Portofolio JSON
            </Button>
          ) : undefined
        }
      />

      {!authenticated && (
        <MockDataBanner note="Login dan backend lokal diperlukan untuk melihat evidence pribadi. Preview di bawah berlabel data contoh." />
      )}

      {authenticated && rows === null && (
        <div role="status">
          <Card className="mb-4 text-sm text-nexus-muted">
            {loadError || 'Memuat hasil assessment tersimpan dari backend lokal…'}
          </Card>
        </div>
      )}

      {live && displayRows.length > 0 && (
        <Card className="mb-5">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-nexus-text">Ringkasan Domain &amp; Klasifikasi Bukti</h2>
            <span className="text-xs text-nexus-muted">
              Opening/completing lesson tidak menambah skor kompetensi
            </span>
          </div>
          <div className="grid gap-2 text-xs sm:grid-cols-2 lg:grid-cols-4">
            {Array.from(new Set(displayRows.map((r) => r.domain))).map((dom) => {
              const items = displayRows.filter((r) => r.domain === dom);
              const assessed = items.filter((r) => r.best_score !== null);
              const avg = assessed.length
                ? Math.round(assessed.reduce((acc, cur) => acc + (cur.best_score ?? 0), 0) / assessed.length)
                : null;
              return (
                <div key={dom} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-2.5">
                  <div className="font-medium text-nexus-text">{dom}</div>
                  <div className="mt-0.5 text-nexus-muted">
                    {assessed.length}/{items.length} skill dinilai • Avg: {avg !== null ? `${avg}%` : '-'}
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      )}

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
              {skill.best_score === null ? (
                <p className="text-xs text-nexus-muted">Belum ada scored assessment.</p>
              ) : (
                <ProgressBar
                  value={skill.best_score}
                  label={`${live ? skill.level : 'Preview'} · best ${skill.best_score}%${
                    skill.latest_score !== null ? ` · latest ${skill.latest_score}%` : ''
                  }`}
                />
              )}
            </div>

            <p className="mt-2 text-xs text-amber-200/80">Gap analysis: {skill.gap_note}</p>

            {live && skill.evidence.length > 0 && (
              <div className="mt-3 border-t border-nexus-border pt-2">
                <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-nexus-muted">
                  Histori Skor &amp; Evidence
                </div>
                <ul className="space-y-1 text-xs text-nexus-muted">
                  {skill.evidence.slice(0, 4).map((item, idx) => (
                    <li key={`${item.source_type}:${item.source_id}:${idx}`}>
                      {item.source_type} · <span className="font-mono text-sky-300">{item.source_id}</span> ·{' '}
                      {item.score_percent}%
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {live && skill.recommendations && (
              <div className="mt-3 border-t border-nexus-border pt-2 text-xs">
                <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-nexus-muted">
                  Rekomendasi Penutup Gap
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {skill.recommendations.lessons.map((l) => (
                    <Link
                      key={l.slug}
                      to={`/lessons/${l.slug}`}
                      className="rounded border border-nexus-border bg-nexus-bg px-2 py-0.5 text-sky-300 hover:border-sky-500/60"
                    >
                      Lesson: {l.title}
                    </Link>
                  ))}
                  {skill.recommendations.labs.map((lb) => (
                    <Link
                      key={lb.slug}
                      to={`/labs/${lb.slug}`}
                      className="rounded border border-nexus-border bg-nexus-bg px-2 py-0.5 text-emerald-300 hover:border-emerald-500/60"
                    >
                      Lab: {lb.lab_code}
                    </Link>
                  ))}
                  {skill.recommendations.tickets.map((tk) => (
                    <Link
                      key={tk.ticket_code}
                      to="/career"
                      className="rounded border border-nexus-border bg-nexus-bg px-2 py-0.5 text-amber-200 hover:border-amber-500/60"
                    >
                      Tiket: {tk.ticket_code}
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
