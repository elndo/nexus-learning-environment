import { useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { Badge, Card, MockDataBanner, ProgressBar, SectionHeader, StatusBadge } from '../components/ui/Primitives';
import { MOCK_COURSES, MOCK_LESSONS } from '../data/mockData';

export function CoursesPage() {
  const { slug } = useParams();
  const [searchParams] = useSearchParams();
  const initialQuery = searchParams.get('q') ?? '';
  const [domainFilter, setDomainFilter] = useState<string>('ALL');
  const [query, setQuery] = useState<string>(initialQuery);

  if (slug) {
    const course = MOCK_COURSES.find((c) => c.slug === slug);
    if (!course) {
      return (
        <Card>
          <p className="text-sm text-nexus-muted">Course tidak ditemukan.</p>
          <Link to="/courses" className="mt-3 inline-flex items-center gap-1 text-sm text-sky-400 hover:underline">
            <ArrowLeft className="h-4 w-4" /> Kembali ke Courses
          </Link>
        </Card>
      );
    }

    const lessons = MOCK_LESSONS.filter((l) => course.lessonSlugs.includes(l.slug));

    return (
      <div>
        <Link to="/courses" className="mb-3 inline-flex items-center gap-1 text-xs text-sky-400 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Semua Courses
        </Link>
        <SectionHeader
          title={course.title}
          subtitle={course.summary}
          action={<StatusBadge status={course.status} />}
        />
        <MockDataBanner />
        <Card>
          <h2 className="mb-3 text-base font-semibold">Lesson dalam Course Ini</h2>
          <div className="space-y-3">
            {lessons.map((lesson) => (
              <Link
                key={lesson.slug}
                to={`/lessons/${lesson.slug}`}
                className="block rounded-lg border border-nexus-border bg-nexus-bg/70 p-4 hover:border-sky-500/60"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-medium text-sky-300">{lesson.title}</div>
                  <Badge>{lesson.estimatedMinutes} menit</Badge>
                </div>
                <p className="mt-1 text-xs text-nexus-muted">{lesson.summary}</p>
              </Link>
            ))}
          </div>
        </Card>
      </div>
    );
  }

  const domains = ['ALL', 'Network Engineering', 'Linux & Infrastructure', 'Cybersecurity'];
  const filtered = MOCK_COURSES.filter((course) => {
    const matchesDomain = domainFilter === 'ALL' || course.domain === domainFilter;
    const q = query.trim().toLowerCase();
    const matchesQuery =
      !q || course.title.toLowerCase().includes(q) || course.summary.toLowerCase().includes(q);
    return matchesDomain && matchesQuery;
  });

  return (
    <div>
      <SectionHeader
        title="Courses & Modules"
        subtitle="Katalog materi terstruktur untuk Network Engineering, Linux & Infrastructure, serta Cybersecurity."
      />
      <MockDataBanner />

      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-2">
          {domains.map((domain) => (
            <button
              key={domain}
              type="button"
              onClick={() => setDomainFilter(domain)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                domainFilter === domain
                  ? 'border-sky-500/60 bg-sky-500/20 text-sky-200'
                  : 'border-nexus-border bg-nexus-surface text-nexus-muted hover:text-nexus-text'
              }`}
            >
              {domain === 'ALL' ? 'Semua Domain' : domain}
            </button>
          ))}
        </div>
        <div className="w-full sm:w-64">
          <label htmlFor="course-filter" className="sr-only">Filter course</label>
          <input
            id="course-filter"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter judul atau topik..."
            className="w-full rounded-lg border border-nexus-border bg-nexus-surface px-3 py-1.5 text-sm text-nexus-text placeholder:text-nexus-muted/70"
          />
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {filtered.map((course) => (
          <Card key={course.slug} className="flex flex-col justify-between">
            <div>
              <div className="mb-2 flex items-center justify-between gap-2">
                <Badge tone="accent">{course.domain}</Badge>
                <StatusBadge status={course.status} />
              </div>
              <h2 className="text-lg font-semibold text-nexus-text">{course.title}</h2>
              <p className="mt-1 text-sm text-nexus-muted">{course.summary}</p>
            </div>
            <div className="mt-4 space-y-3">
              <ProgressBar value={course.progressPercent} label={`${course.moduleCount} modul • ${course.estimatedHours} jam`} />
              <div className="flex items-center justify-between">
                <Link to={`/courses/${course.slug}`} className="text-sm font-medium text-sky-400 hover:underline">
                  Buka course →
                </Link>
                {course.lessonSlugs[0] && (
                  <Link
                    to={`/lessons/${course.lessonSlugs[0]}`}
                    className="text-xs text-nexus-muted hover:text-nexus-text"
                  >
                    Baca lesson
                  </Link>
                )}
              </div>
            </div>
          </Card>
        ))}
        {filtered.length === 0 && (
          <Card className="md:col-span-2">
            <p className="text-sm text-nexus-muted">Tidak ada course yang cocok dengan filter saat ini.</p>
          </Card>
        )}
      </div>
    </div>
  );
}
