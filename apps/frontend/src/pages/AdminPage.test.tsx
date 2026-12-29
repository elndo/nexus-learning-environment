import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AdminPage } from './AdminPage';

const mockAdminAuth = {
  user: { id: 1, username: 'admin', email: 'ad***@nexus.local', display_name: 'Admin', roles: ['admin', 'editor'], is_active: true },
  loading: false,
  backendOnline: true,
  needsSetup: false,
  refresh: async () => {},
  login: async () => {},
  register: async () => {},
  logout: async () => {},
};

vi.mock('../context/AuthContext', () => ({
  useAuth: () => mockAdminAuth,
}));

describe('AdminPage (Phase 6D)', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('loads content summary, media, audit logs, and executes lifecycle transition', async () => {
    const user = userEvent.setup();
    let status = 'verified';
    document.cookie = 'nexus_csrf=admin-csrf';

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        const method = (init?.method ?? 'GET').toUpperCase();
        if (url === '/api/admin/content-summary') {
          return new Response(
            JSON.stringify([
              {
                entity_type: 'lesson',
                entity_id: 'osi-tcpip-encapsulation',
                title: 'Model OSI, TCP/IP',
                version: '1.0',
                status,
                updated_at: '2026-12-29T00:00:00Z',
              },
            ]),
            { status: 200 },
          );
        }
        if (url === '/api/admin/media') {
          return new Response(
            JSON.stringify([
              {
                asset_id: 'IMG-DIAG-001',
                title: 'Diagram Encapsulation',
                publisher: 'NEXUS',
                license: 'Original SVG',
                alt_text: 'Diagram',
                verification_status: 'Verified',
              },
            ]),
            { status: 200 },
          );
        }
        if (url === '/api/admin/audit-logs') {
          return new Response(
            JSON.stringify([{ id: 1, actor_user_id: 1, action: 'auth.login_success', resource_type: 'user', resource_id: '1', created_at: '2026-12-29T00:00:00Z' }]),
            { status: 200 },
          );
        }
        if (url.endsWith('/transition') && method === 'POST') {
          status = 'published';
          return new Response(JSON.stringify({ to_status: 'published' }), { status: 200 });
        }
        return new Response('[]', { status: 200 });
      }),
    );

    render(<AdminPage />);
    expect(await screen.findByText('Model OSI, TCP/IP')).toBeInTheDocument();
    expect(screen.getByText('IMG-DIAG-001')).toBeInTheDocument();
    expect(screen.getByText('auth.login_success')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /→ published/i }));
    await waitFor(() => {
      expect(screen.getByText(/dipindahkan ke status 'published'/i)).toBeInTheDocument();
    });
  });
});
