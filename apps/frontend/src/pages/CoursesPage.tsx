import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Search } from 'lucide-react';
import { Badge, Card, MockDataBanner, ProgressBar, SectionHeader, StatusBadge } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_COURSES, MOCK_LESSONS } from '../data/mockData';
import { apiRequest } from '../lib/api';
import type { ContentStatus } from '../types/nexus';

interface ApiCourse {
  slug: string;
  title: string;
  domain: string;
  level: string;
  estimated_hours: number;
  summary: string;
  module_count: number;
  lesson_slugs: string[];
  status: ContentStatus;
}

interface SearchHit {
  entity_type: string;
  entity_id: string;
  title: string;
  summary: string;
  tags: string;
}

function linkForHit(hit: SearchHit): string {
  if (hit.entity_type === 'lesson') return `/lessons/${hit.entity_id}`;
  if (hit.entity_type === 'course') return `/courses/${hit.entity_id}`;
  if (hit.entity_type === 'lab') return `/labs/${hit.entity_id}`;
  if (hit.entity_type === 'ticket') return '/career';
  if (hit.entity_type === 'question') return '/exams';
  return '/resources';
}

export function CoursesPage() {
  const { slug } = useParams();
  const [searchParams] = useSearchParams();
  const { backendOnline } = useAuth();
  const initialQuery = searchParams.get('q') ?? '';
  const [domainFilter, setDomainFilter] = useState<string>('ALL');
  const [query, setQuery] = useState<string>(initialQuery);
  const [apiCourses, setApiCourses] = useState<ApiCourse[] | null>(null);
  const [searchHits, setSearchHits] = useState<SearchHit[]>([]);

  useEffect(() => {
    setQuery(searchParams.get('q') ?? '');
  }, [searchParams]);

  useEffect(() => {
    if (!backendOnline) return;
    let active = true;
    apiRequest<ApiCourse[]>('/api/courses')
      .then((data) => {
        if (active) setApiCourses(data);
      })
      .catch(() => {
        if (active) setApiCourses(null);
      });
    return () => {
      active = false;
    };
  }, [backendOnline]);

  useEffect(() => {
    const q = query.trim();
    if (!backendOnline || !q) {
      setSearchHits([]);
      return;
    }
    let active = true;
    apiRequest<{ results: SearchHit[] }>(`/api/search?q=${encodeURIComponent(q)}&limit=12`)
      .then((data) => {
        if (active) setSearchHits(data.results);
      })
      .catch(() => {
        if (active) setSearchHits([]);
      });
    return () => {
      active = false;
    };
  }, [backendOnline, query]);

  const allCourses: ApiCourse[] =
    apiCourses ??
    MOCK_COURSES.map((c) => ({
      slug: c.slug,
      title: c.title,
      domain: c.domain,
      level: c.level,
      estimated_hours: c.estimatedHours,
      summary: c.summary,
      module_count: c.moduleCount,
      lesson_slugs: c.lessonSlugs,
      status: c.status,
    }));

  if (slug) {
    const course = allCourses.find((c) => c.slug === slug);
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
        {!apiCourses && <MockDataBanner />}
        <Card>
          <h2 className="mb-3 text-base font-semibold">Lesson dalam Course Ini</h2>
          <div className="space-y-3">
            {course.lesson_slugs.map((lslug) => {
              const meta = MOCK_LESSONS.find((l) => l.slug === lslug);
              return (
                <Link
                  key={lslug}
                  to={`/lessons/${lslug}`}
                  className="block rounded-lg border border-nexus-border bg-nexus-bg/70 p-4 hover:border-sky-500/60"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-medium text-sky-300">{meta?.title ?? lslug}</div>
                    {meta && <Badge>{meta.estimatedMinutes} menit</Badge>}
                  </div>
                  {meta && <p className="mt-1 text-xs text-nexus-muted">{meta.summary}</p>}
                </Link>
              );
            })}
          </div>
        </Card>
      </div>
    );
  }

  const domains = ['ALL', 'Network Engineering', 'Linux & Infrastructure', 'Cybersecurity'];
  const filtered = allCourses.filter((course) => {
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
        subtitle="Katalog materi terstruktur dan pencarian global SQLite FTS5."
      />
      {!apiCourses && <MockDataBanner />}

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
        <div className="relative w-full sm:w-72">
          <label htmlFor="course-filter" className="sr-only">Filter course atau cari FTS5</label>
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-nexus-muted" aria-hidden="true" />
          <input
            id="course-filter"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Cari lesson, lab, soal (FTS5)..."
            className="w-full rounded-lg border border-nexus-border bg-nexus-surface py-1.5 pl-8 pr-3 text-sm text-nexus-text placeholder:text-nexus-muted/70"
          />
        </div>
      </div>

      {searchHits.length > 0 && (
        <Card className="mb-6">
          <h2 className="mb-3 text-sm font-semibold text-sky-300">
            Hasil Pencarian Global FTS5 ({searchHits.length})
          </h2>
          <div className="grid gap-2.5 md:grid-cols-2">
            {searchHits.map((hit) => (
              <Link
                key={`${hit.entity_type}-${hit.entity_id}`}
                to={linkForHit(hit)}
                className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3 hover:border-sky-500/50"
              >
                <div className="mb-1 flex items-center justify-between gap-2">
                  <Badge tone="accent">{hit.entity_type}</Badge>
                  <span className="text-[11px] text-nexus-muted">{hit.tags}</span>
                </div>
                <div className="text-sm font-medium text-nexus-text">{hit.title}</div>
                <p className="mt-0.5 line-clamp-2 text-xs text-nexus-muted">{hit.summary}</p>
              </Link>
            ))}
          </div>
        </Card>
      )}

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
              <ProgressBar
                value={apiCourses ? 0 : (MOCK_COURSES.find((c) => c.slug === course.slug)?.progressPercent ?? 0)}
                label={`${course.module_count} modul • ${course.estimated_hours} jam`}
              />
              <div className="flex items-center justify-between">
                <Link to={`/courses/${course.slug}`} className="text-sm font-medium text-sky-400 hover:underline">
                  Buka course →
                </Link>
                {course.lesson_slugs[0] && (
                  <Link
                    to={`/lessons/${course.lesson_slugs[0]}`}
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
