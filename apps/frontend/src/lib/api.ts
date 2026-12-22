/**
 * Centralized API client for NEXUS FastAPI backend.
 * Uses HttpOnly session cookies + Double-Submit CSRF header (never localStorage/sessionStorage).
 */

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

function readCookie(name: string): string {
  const cookies = document.cookie ? document.cookie.split(';') : [];
  for (const part of cookies) {
    const idx = part.indexOf('=');
    if (idx === -1) continue;
    const key = part.slice(0, idx).trim();
    if (key === name) {
      return decodeURIComponent(part.slice(idx + 1).trim());
    }
  }
  return '';
}

export function getCsrfCookieValue(): string {
  return readCookie('__Host-nexus_csrf') || readCookie('nexus_csrf');
}

async function ensureCsrfToken(): Promise<string> {
  const existing = getCsrfCookieValue();
  if (existing) return existing;
  const resp = await fetch('/api/auth/csrf', { credentials: 'include' });
  if (!resp.ok) {
    throw new ApiError('Tidak dapat memperoleh CSRF token dari server.', resp.status);
  }
  const data = (await resp.json()) as { csrf_token: string };
  return data.csrf_token;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const method = (options.method ?? 'GET').toUpperCase();
  const headers = new Headers(options.headers);
  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData;

  if (!isFormData && options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && !headers.has('X-CSRF-Token')) {
    const csrf = await ensureCsrfToken();
    headers.set('X-CSRF-Token', csrf);
  }

  const resp = await fetch(path, {
    ...options,
    method,
    headers,
    credentials: 'include',
  });

  if (!resp.ok) {
    let detail = `Permintaan gagal (${resp.status}).`;
    try {
      const errBody = (await resp.json()) as { detail?: string };
      if (typeof errBody.detail === 'string') {
        detail = errBody.detail;
      }
    } catch {
      // Keep generic fallback message
    }
    throw new ApiError(detail, resp.status);
  }

  if (resp.status === 204) {
    return undefined as T;
  }
  return (await resp.json()) as T;
}

export async function apiDownload(path: string, fallbackName: string): Promise<void> {
  const resp = await fetch(path, { credentials: 'include' });
  if (!resp.ok) {
    throw new ApiError(`Gagal mengunduh file (${resp.status}).`, resp.status);
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = fallbackName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
