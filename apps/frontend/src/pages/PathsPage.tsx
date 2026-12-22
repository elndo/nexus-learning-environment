import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Clock } from 'lucide-react';
import { Badge, Card, MockDataBanner, ProgressBar, SectionHeader, StatusBadge } from '../components/ui/Primitives';
import { MOCK_COURSES, MOCK_PATHS } from '../data/mockData';

export function PathsPage() {
  const { slug } = useParams();

  if (slug) {
    const path = MOCK_PATHS.find((p) => p.slug === slug);
    if (!path) {
      return (
        <Card>
          <p className="text-sm text-nexus-muted">Learning path tidak ditemukan.</p>
          <Link to="/paths" className="mt-3 inline-flex items-center gap-1 text-sm text-sky-400 hover:underline">
            <ArrowLeft className="h-4 w-4" /> Kembali ke Learning Paths
          </Link>
        </Card>
      );
    }

    const courses = MOCK_COURSES.filter((c) => path.courseSlugs.includes(c.slug));

    return (
      <div>
        <Link to="/paths" className="mb-3 inline-flex items-center gap-1 text-xs text-sky-400 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Semua Learning Paths
        </Link>
        <SectionHeader title={path.title} subtitle={path.summary} action={<Badge tone="accent">{path.level}</Badge>} />
        <MockDataBanner />
        <div className="grid gap-5 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <h2 className="mb-3 text-base font-semibold">Urutan Course</h2>
            <div className="space-y-3">
              {courses.map((course, idx) => (
                <div key={course.slug} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-medium text-nexus-text">
                      {idx + 1}. {course.title}
                    </div>
                    <StatusBadge status={course.status} />
                  </div>
                  <p className="mt-1 text-xs text-nexus-muted">{course.summary}</p>
                  <div className="mt-3 flex items-center justify-between">
                    <span className="text-xs text-nexus-muted">{course.estimatedHours} jam • {course.moduleCount} modul</span>
                    <Link
                      to={`/courses/${course.slug}`}
                      className="text-xs font-medium text-sky-400 hover:underline"
                    >
                      Buka course →
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="mb-2 text-base font-semibold">Target Kompetensi</h2>
            <p className="text-sm text-nexus-muted">{path.outcome}</p>
            <div className="mt-4">
              <ProgressBar value={path.progressPercent} label="Progres (mock)" />
            </div>
            <div className="mt-4 flex items-center gap-2 text-xs text-nexus-muted">
              <Clock className="h-4 w-4" aria-hidden="true" />
              Estimasi total: {path.estimatedHours} jam
            </div>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <div>
      <SectionHeader
        title="Learning Paths"
        subtitle="Jalur belajar terstruktur berdasarkan target karier dan tingkat kompetensi."
      />
      <MockDataBanner />
      <div className="grid gap-5 md:grid-cols-2">
        {MOCK_PATHS.map((path) => (
          <Card key={path.slug} className="flex flex-col justify-between">
            <div>
              <div className="mb-2 flex items-center justify-between gap-2">
                <Badge tone="accent">{path.level}</Badge>
                <span className="text-xs text-nexus-muted">{path.estimatedHours} jam</span>
              </div>
              <h2 className="text-lg font-semibold text-nexus-text">{path.title}</h2>
              <p className="mt-1 text-sm text-nexus-muted">{path.summary}</p>
              <p className="mt-2 text-xs text-sky-200/80">Output: {path.outcome}</p>
            </div>
            <div className="mt-4 space-y-3">
              <ProgressBar value={path.progressPercent} label="Progres (mock)" />
              <Link
                to={`/paths/${path.slug}`}
                className="inline-flex text-sm font-medium text-sky-400 hover:underline"
              >
                Lihat detail path →
              </Link>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
