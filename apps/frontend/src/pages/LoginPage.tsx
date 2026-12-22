import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Shield } from 'lucide-react';
import { Badge, Button, Card } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { ApiError } from '../lib/api';

export function LoginPage() {
  const { login, register, backendOnline, needsSetup } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<'login' | 'register'>(needsSetup ? 'register' : 'login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(username, password);
      } else {
        await register({
          username,
          email,
          display_name: displayName || username,
          password,
        });
      }
      navigate('/');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Gagal memproses autentikasi.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-md py-6">
      <Card>
        <div className="mb-4 flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-500/20 text-sky-400">
            <Shield className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <h1 className="text-lg font-bold text-nexus-text">
              {mode === 'login' ? 'Masuk ke NEXUS' : needsSetup ? 'Setup Akun Admin Pertama' : 'Daftar Akun Learner'}
            </h1>
            <p className="text-xs text-nexus-muted">Autentikasi lokal berbasis HttpOnly session cookie + CSRF.</p>
          </div>
        </div>

        {!backendOnline && (
          <div className="mb-4 rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
            Backend FastAPI (`127.0.0.1:8000`) belum terhubung. Jalankan <code className="font-mono">scripts\start-dev.ps1</code> untuk mengaktifkan login &amp; persistensi database.
          </div>
        )}

        {needsSetup && (
          <div className="mb-4">
            <Badge tone="accent">First-run setup: akun pertama otomatis menjadi Admin lokal</Badge>
          </div>
        )}

        <div className="mb-4 flex gap-2">
          <Button
            variant={mode === 'login' ? 'primary' : 'secondary'}
            className="flex-1"
            onClick={() => {
              setMode('login');
              setError('');
            }}
          >
            Login
          </Button>
          <Button
            variant={mode === 'register' ? 'primary' : 'secondary'}
            className="flex-1"
            onClick={() => {
              setMode('register');
              setError('');
            }}
          >
            Register
          </Button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label htmlFor="auth-username" className="mb-1 block text-xs font-medium text-nexus-muted">
              Username{mode === 'login' ? ' atau Email' : ''}
            </label>
            <input
              id="auth-username"
              required
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full rounded-lg border border-nexus-border bg-nexus-bg px-3 py-2 text-sm text-nexus-text"
            />
          </div>

          {mode === 'register' && (
            <>
              <div>
                <label htmlFor="auth-email" className="mb-1 block text-xs font-medium text-nexus-muted">
                  Email Lokal
                </label>
                <input
                  id="auth-email"
                  type="email"
                  required
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-nexus-border bg-nexus-bg px-3 py-2 text-sm text-nexus-text"
                />
              </div>
              <div>
                <label htmlFor="auth-display" className="mb-1 block text-xs font-medium text-nexus-muted">
                  Nama Tampilan
                </label>
                <input
                  id="auth-display"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="w-full rounded-lg border border-nexus-border bg-nexus-bg px-3 py-2 text-sm text-nexus-text"
                />
              </div>
            </>
          )}

          <div>
            <label htmlFor="auth-password" className="mb-1 block text-xs font-medium text-nexus-muted">
              Password (minimal 8 karakter, disarankan 12+)
            </label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={mode === 'register' ? 8 : 1}
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-nexus-border bg-nexus-bg px-3 py-2 text-sm text-nexus-text"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-2.5 text-xs text-rose-200">
              {error}
            </p>
          )}

          <Button type="submit" className="w-full" disabled={submitting || !backendOnline}>
            {submitting ? 'Memproses...' : mode === 'login' ? 'Masuk' : 'Buat Akun Lokal'}
          </Button>
        </form>
      </Card>
    </div>
  );
}
