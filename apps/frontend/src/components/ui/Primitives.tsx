import { useEffect, useState, type ReactNode } from 'react';
import { AlertTriangle, Check, Copy, X } from 'lucide-react';
import type { ContentStatus } from '../../types/nexus';

export function Card({
  children,
  className = '',
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`rounded-xl border border-nexus-border bg-nexus-panel/90 p-5 shadow-sm ${className}`}
    >
      {children}
    </div>
  );
}

export function SectionHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-nexus-text">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-nexus-muted">{subtitle}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function Badge({
  children,
  tone = 'default',
}: {
  children: ReactNode;
  tone?: 'default' | 'accent' | 'ok' | 'warn' | 'danger';
}) {
  const styles: Record<string, string> = {
    default: 'border-nexus-border bg-nexus-elevated text-nexus-text',
    accent: 'border-sky-500/40 bg-sky-500/15 text-sky-300',
    ok: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
    warn: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
    danger: 'border-rose-500/40 bg-rose-500/15 text-rose-300',
  };
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${styles[tone]}`}
    >
      {children}
    </span>
  );
}

export function StatusBadge({ status }: { status: ContentStatus }) {
  const map: Record<ContentStatus, { label: string; tone: 'default' | 'accent' | 'ok' | 'warn' | 'danger' }> = {
    draft: { label: 'Draft', tone: 'default' },
    in_review: { label: 'In Review', tone: 'warn' },
    verified: { label: 'Verified', tone: 'accent' },
    published: { label: 'Published', tone: 'ok' },
    deprecated: { label: 'Deprecated', tone: 'danger' },
  };
  const item = map[status];
  return <Badge tone={item.tone}>{item.label}</Badge>;
}

export function Button({
  children,
  onClick,
  type = 'button',
  variant = 'primary',
  className = '',
  disabled = false,
}: {
  children: ReactNode;
  onClick?: () => void;
  type?: 'button' | 'submit' | 'reset';
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  className?: string;
  disabled?: boolean;
}) {
  const variants: Record<string, string> = {
    primary: 'bg-sky-500 text-slate-950 hover:bg-sky-400 disabled:bg-sky-900 disabled:text-slate-400',
    secondary: 'border border-nexus-border bg-nexus-elevated text-nexus-text hover:bg-slate-700',
    ghost: 'text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text',
    danger: 'border border-rose-500/40 bg-rose-500/20 text-rose-200 hover:bg-rose-500/30',
  };
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed ${variants[variant]} ${className}`}
    >
      {children}
    </button>
  );
}

export function ProgressBar({ value, label }: { value: number; label?: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className="w-full">
      {label && (
        <div className="mb-1 flex justify-between text-xs text-nexus-muted">
          <span>{label}</span>
          <span>{clamped}%</span>
        </div>
      )}
      <div
        className="h-2 w-full overflow-hidden rounded-full bg-nexus-elevated"
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label ?? 'Progress'}
      >
        <div
          className="h-full rounded-full bg-sky-400 transition-all"
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}

export function MockDataBanner({ note }: { note?: string }) {
  return (
    <div
      role="status"
      className="mb-5 flex items-start gap-3 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-xs text-amber-200"
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" aria-hidden="true" />
      <p>
        <strong className="font-semibold">Representative Mock Data (Phase 1 Preview):</strong>{' '}
        {note ??
          'Angka progres, riwayat, dan katalog ini adalah data representatif sementara sebelum integrasi backend FastAPI + SQLite pada Phase 2–3.'}
      </p>
    </div>
  );
}

export function CodeBlock({ title, code }: { title?: string; code: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="overflow-hidden rounded-lg border border-nexus-border bg-nexus-bg">
      <div className="flex items-center justify-between border-b border-nexus-border bg-nexus-surface px-3 py-1.5">
        <span className="text-xs font-medium text-nexus-muted">{title ?? 'Command'}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text"
          aria-label="Salin kode"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
          <span>{copied ? 'Disalin' : 'Salin'}</span>
        </button>
      </div>
      <pre className="overflow-x-auto p-3.5 text-xs leading-relaxed text-sky-100">
        <code>{code}</code>
      </pre>
    </div>
  );
}

export function Modal({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-xl border border-nexus-border bg-nexus-surface p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-3 flex items-center justify-between gap-3">
          <h2 className="text-lg font-semibold text-nexus-text">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Tutup dialog"
            className="rounded-md p-1 text-nexus-muted hover:bg-nexus-elevated hover:text-nexus-text"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
