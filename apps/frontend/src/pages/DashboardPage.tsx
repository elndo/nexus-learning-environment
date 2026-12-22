import { Link } from 'react-router-dom';
import { ArrowRight, BookOpen, Briefcase, ClipboardCheck, FlaskConical } from 'lucide-react';
import { Badge, Card, MockDataBanner, ProgressBar, SectionHeader } from '../components/ui/Primitives';
import { MOCK_COURSES, MOCK_LABS, MOCK_PATHS, MOCK_TICKETS } from '../data/mockData';

export function DashboardPage() {
  return (
    <div>
      <SectionHeader
        title="Selamat datang di NEXUS"
        subtitle="Workspace lokal untuk Network Engineering, Linux & IT Infrastructure, serta Cybersecurity."
        action={
          <Link
            to="/lessons/osi-tcpip-encapsulation"
            className="inline-flex items-center gap-2 rounded-lg bg-sky-500 px-3.5 py-2 text-sm font-medium text-slate-950 hover:bg-sky-400"
          >
            Lanjutkan Belajar <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        }
      />

      <MockDataBanner />

      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Course Aktif', value: `${MOCK_COURSES.length}`, sub: 'Data representatif', icon: BookOpen },
          { label: 'Lab Tersedia', value: `${MOCK_LABS.length}`, sub: 'Terisolasi / aman', icon: FlaskConical },
          { label: 'Tiket Simulasi', value: `${MOCK_TICKETS.length}`, sub: 'NOC • SOC • Infra', icon: Briefcase },
          { label: 'Target Mingguan', value: '3 / 5', sub: 'Preview Phase 1', icon: ClipboardCheck },
        ].map((stat) => {
          const Icon = stat.icon;
          return (
            <Card key={stat.label} className="flex items-start justify-between">
              <div>
                <div className="text-xs text-nexus-muted">{stat.label}</div>
                <div className="mt-1 text-2xl font-bold text-nexus-text">{stat.value}</div>
                <div className="mt-1 text-xs text-nexus-muted/80">{stat.sub}</div>
              </div>
              <span className="rounded-lg bg-sky-500/15 p-2 text-sky-400">
                <Icon className="h-4 w-4" aria-hidden="true" />
              </span>
            </Card>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold">Learning Paths</h2>
            <Link to="/paths" className="text-xs font-medium text-sky-400 hover:underline">
              Lihat semua
            </Link>
          </div>
          <div className="space-y-4">
            {MOCK_PATHS.map((path) => (
              <div key={path.slug} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3.5">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <Link to={`/paths/${path.slug}`} className="font-medium text-nexus-text hover:text-sky-300">
                      {path.title}
                    </Link>
                    <p className="text-xs text-nexus-muted">{path.careerTrack}</p>
                  </div>
                  <Badge tone="accent">{path.level}</Badge>
                </div>
                <ProgressBar value={path.progressPercent} label="Progres (mock preview)" />
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <h2 className="mb-3 text-base font-semibold">Recommended Next Step</h2>
          <p className="text-sm text-nexus-muted">
            Mulai dari fondasi encapsulation TCP/IP lalu lanjutkan ke lab isolasi MikroTik CHR + Ubuntu Server.
          </p>
          <div className="mt-4 space-y-2.5">
            <Link
              to="/lessons/osi-tcpip-encapsulation"
              className="block rounded-lg border border-nexus-border bg-nexus-bg/70 p-3 text-sm hover:border-sky-500/60"
            >
              <div className="font-medium text-sky-300">Lesson: OSI, TCP/IP &amp; Encapsulation</div>
              <div className="mt-0.5 text-xs text-nexus-muted">25 menit • Verified preview</div>
            </Link>
            <Link
              to="/labs/isolated-chr-ubuntu-baseline"
              className="block rounded-lg border border-nexus-border bg-nexus-bg/70 p-3 text-sm hover:border-sky-500/60"
            >
              <div className="font-medium text-sky-300">Lab: MikroTik CHR + Ubuntu Baseline</div>
              <div className="mt-0.5 text-xs text-nexus-muted">45 menit • Isolated subnet</div>
            </Link>
            <Link
              to="/exams"
              className="block rounded-lg border border-nexus-border bg-nexus-bg/70 p-3 text-sm hover:border-sky-500/60"
            >
              <div className="font-medium text-sky-300">Preview: Exam Runner</div>
              <div className="mt-0.5 text-xs text-nexus-muted">3 soal contoh original</div>
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
}
