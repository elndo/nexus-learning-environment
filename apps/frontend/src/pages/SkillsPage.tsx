import { Badge, Card, MockDataBanner, ProgressBar, SectionHeader } from '../components/ui/Primitives';
import { MOCK_SKILLS } from '../data/mockData';

export function SkillsPage() {
  return (
    <div>
      <SectionHeader
        title="Skill Matrix & Gap Analysis"
        subtitle="Pemetaan kompetensi berbasis evidence dari lesson, exam objective, lab rubric, dan simulasi karier."
      />
      <MockDataBanner />

      <div className="grid gap-4 md:grid-cols-2">
        {MOCK_SKILLS.map((skill) => (
          <Card key={skill.id}>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <Badge tone="accent">{skill.domain}</Badge>
              <Badge>{skill.evidenceCount} evidence</Badge>
            </div>
            <h2 className="text-base font-semibold text-nexus-text">{skill.skill}</h2>
            <p className="mt-0.5 text-xs text-nexus-muted">Target role: {skill.targetRole}</p>
            <div className="mt-3">
              <ProgressBar value={skill.scorePercent} label="Skor (mock preview)" />
            </div>
            <p className="mt-2 text-xs text-amber-200/80">Gap analysis: {skill.gapNote}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
