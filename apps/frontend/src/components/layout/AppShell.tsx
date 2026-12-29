import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Award,
  BarChart3,
  BookOpen,
  Briefcase,
  ClipboardCheck,
  Database,
  FlaskConical,
  LayoutDashboard,
  Library,
  LogIn,
  LogOut,
  Menu,
  Route,
  Search,
  Settings,
  Shield,
  ShieldAlert,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
}

const NAV_GROUPS: { heading: string; items: NavItem[] }[] = [
  {
    heading: 'Core Learning',
    items: [
      { to: '/', label: 'Dashboard', icon: LayoutDashboard },
      { to: '/paths', label: 'Learning Paths', icon: Route },
      { to: '/courses', label: 'Courses & Lessons', icon: BookOpen },
      { to: '/certifications', label: 'Certifications', icon: Award },
    ],
  },
  {
    heading: 'Practice & Labs',
    items: [
      { to: '/exams', label: 'Question Bank & Exam', icon: ClipboardCheck },
      { to: '/labs', label: 'Virtual Lab Center', icon: FlaskConical },
      { to: '/cybersecurity', label: 'Cybersecurity Center', icon: ShieldAlert },
      { to: '/career', label: 'Career Simulation', icon: Briefcase },
    ],
  },
  {
    heading: 'Tracking & Admin',
    items: [
      { to: '/skills', label: 'Skill Matrix', icon: BarChart3 },
      { to: '/resources', label: 'Resource Library', icon: Library },
      { to: '/admin', label: 'Content Admin', icon: Database },
      { to: '/settings', label: 'Backup & Settings', icon: Settings },
    ],
  },
];

function getBreadcrumbLabel(pathname: string): string {
  if (pathname === '/') return 'Dashboard';
  if (pathname.startsWith('/paths')) return 'Learning Paths';
  if (pathname.startsWith('/courses')) return 'Courses';
  if (pathname.startsWith('/lessons')) return 'Lesson Reader';
  if (pathname.startsWith('/labs')) return 'Virtual Lab Center';
  if (pathname.startsWith('/exams')) return 'Exam Engine';
  if (pathname.startsWith('/cybersecurity')) return 'Cybersecurity Center';
  if (pathname.startsWith('/career')) return 'Career Simulation';
  if (pathname.startsWith('/skills')) return 'Skill Matrix';
  if (pathname.startsWith('/certifications')) return 'Certifications';
  if (pathname.startsWith('/resources')) return 'Resource Library';
  if (pathname.startsWith('/admin')) return 'Content Admin';
  if (pathname.startsWith('/settings')) return 'Backup & Settings';
  return 'NEXUS';
}

export function AppShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const mobileDialogRef = useRef<HTMLDivElement>(null);
  const mobileMenuTriggerRef = useRef<HTMLButtonElement>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [isOnline, setIsOnline] = useState(() => (typeof navigator !== 'undefined' ? navigator.onLine : true));
  const [waitingWorker, setWaitingWorker] = useState<ServiceWorker | null>(null);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, backendOnline, logout } = useAuth();

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    const onUpdate = (e: Event) => {
      const custom = e as CustomEvent<ServiceWorker>;
      if (custom.detail) setWaitingWorker(custom.detail);
    };
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    window.addEventListener('nexus-sw-update', onUpdate);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
      window.removeEventListener('nexus-sw-update', onUpdate);
    };
  }, []);

  useEffect(() => {
    if (!mobileOpen) return;

    const dialog = mobileDialogRef.current;
    const trigger = mobileMenuTriggerRef.current;
    const focusable = () =>
      Array.from(
        dialog?.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ) ?? [],
      ).filter((element) => element.getAttribute('aria-hidden') !== 'true');

    focusable()[0]?.focus();

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        event.preventDefault();
        setMobileOpen(false);
        return;
      }
      if (event.key !== 'Tab') return;

      const elements = focusable();
      const first = elements[0];
      const last = elements[elements.length - 1];
      if (!first || !last) {
        event.preventDefault();
      } else if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }

    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      trigger?.focus();
    };
  }, [mobileOpen]);

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = searchQuery.trim();
    if (!q) return;
    navigate(`/courses?q=${encodeURIComponent(q)}`);
    setMobileOpen(false);
  }

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-nexus-border px-4 py-4">
        <Link
          to="/"
          onClick={() => setMobileOpen(false)}
          className="flex items-center gap-2.5 text-nexus-text"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-sky-500/20 text-sky-400 ring-1 ring-sky-500/40">
            <Shield className="h-4 w-4" aria-hidden="true" />
          </span>
          <div>
            <div className="text-sm font-bold tracking-wide">NEXUS</div>
            <div className="text-[11px] text-nexus-muted">NetEng &amp; Cyber Lab</div>
          </div>
        </Link>
        <button
          type="button"
          className="rounded-md p-1 text-nexus-muted hover:bg-nexus-elevated lg:hidden"
          onClick={() => setMobileOpen(false)}
          aria-label="Tutup navigasi"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4" aria-label="Navigasi utama">
        {NAV_GROUPS.map((group) => (
          <div key={group.heading} className="mb-5">
            <div className="mb-1.5 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-nexus-muted/80">
              {group.heading}
            </div>
            <ul className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      end={item.to === '/'}
                      onClick={() => setMobileOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition-colors ${
                          isActive
                            ? 'bg-sky-500/15 font-medium text-sky-300 ring-1 ring-sky-500/30'
                            : 'text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span className="truncate">{item.label}</span>
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-nexus-border p-3 text-[11px] text-nexus-muted">
        <div className="flex items-center justify-between">
          <span>Status</span>
          <span
            className={`rounded px-1.5 py-0.5 ${
              !isOnline
                ? 'bg-rose-500/15 text-rose-300'
                : backendOnline
                  ? 'bg-emerald-500/15 text-emerald-300'
                  : 'bg-amber-500/15 text-amber-300'
            }`}
          >
            {!isOnline ? 'Offline' : backendOnline ? 'API Online' : 'Offline Preview'}
          </span>
        </div>
        <p className="mt-1 text-nexus-muted/80">127.0.0.1 local-first</p>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-nexus-bg text-nexus-text">
      {/* Desktop Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 border-r border-nexus-border bg-nexus-surface lg:block">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div
          ref={mobileDialogRef}
          className="fixed inset-0 z-40 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Menu navigasi"
        >
          <div
            className="fixed inset-0 bg-slate-950/75"
            onClick={() => setMobileOpen(false)}
          />
          <aside
            id="mobile-navigation"
            className="relative z-10 w-64 max-w-[82vw] border-r border-nexus-border bg-nexus-surface"
          >
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b border-nexus-border bg-nexus-surface/95 px-4 backdrop-blur">
          <button
            ref={mobileMenuTriggerRef}
            type="button"
            className="rounded-lg p-1.5 text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text lg:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label="Buka navigasi"
            aria-controls="mobile-navigation"
            aria-expanded={mobileOpen}
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="hidden items-center gap-2 text-xs text-nexus-muted sm:flex">
            <Link to="/" className="hover:text-nexus-text">NEXUS</Link>
            <span>/</span>
            <span className="font-medium text-nexus-text">{getBreadcrumbLabel(location.pathname)}</span>
          </div>

          <form onSubmit={handleSearchSubmit} className="ml-auto flex w-full max-w-xs items-center gap-2">
            <label htmlFor="global-search" className="sr-only">
              Cari course atau materi
            </label>
            <div className="relative w-full">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-nexus-muted" aria-hidden="true" />
              <input
                id="global-search"
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Cari course, topik..."
                className="w-full rounded-lg border border-nexus-border bg-nexus-bg py-1.5 pl-8 pr-3 text-sm text-nexus-text placeholder:text-nexus-muted/70 focus:border-sky-500"
              />
            </div>
          </form>

          {user ? (
            <div className="hidden items-center gap-2 md:flex">
              <span className="rounded-full border border-nexus-border bg-nexus-elevated px-2.5 py-1 text-xs font-medium text-nexus-text">
                {user.display_name} ({user.roles[0] ?? 'learner'})
              </span>
              <button
                type="button"
                onClick={() => void logout()}
                aria-label="Keluar"
                className="inline-flex items-center gap-1 rounded-lg border border-nexus-border px-2 py-1 text-xs text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              className="hidden items-center gap-1.5 rounded-lg border border-nexus-border bg-nexus-elevated px-2.5 py-1 text-xs font-medium text-nexus-text hover:border-sky-500/60 md:inline-flex"
            >
              <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Login</span>
            </Link>
          )}
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-4 sm:p-6">
          {waitingWorker && (
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-sky-500/40 bg-sky-500/15 px-4 py-2.5 text-xs text-sky-100">
              <span>Versi baru aplikasi NEXUS tersedia.</span>
              <button
                type="button"
                onClick={() => {
                  waitingWorker.postMessage({ type: 'SKIP_WAITING' });
                  window.location.reload();
                }}
                className="rounded bg-sky-500 px-2.5 py-1 font-semibold text-slate-950 hover:bg-sky-400"
              >
                Perbarui Sekarang
              </button>
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
