import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CareerPage } from './CareerPage';

const mockAuth = {
  user: { id: 1, username: 'noc_learner', email: 'no***@nexus.local', display_name: 'NOC Learner', roles: ['learner'], is_active: true },
  loading: false,
  backendOnline: true,
  needsSetup: false,
  refresh: async () => {},
  login: async () => {},
  register: async () => {},
  logout: async () => {},
};

vi.mock('../context/AuthContext', () => ({
  useAuth: () => mockAuth,
}));

describe('CareerPage (Phase 6A)', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('loads tickets, saves draft, submits resolution, and renders heuristic rubric with limitation note', async () => {
    const user = userEvent.setup();
    let currentAttempt: Record<string, unknown> | null = null;

    document.cookie = 'nexus_csrf=test-csrf-token';
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const method = (init?.method ?? 'GET').toUpperCase();

      if (url === '/api/career/tickets') {
        return new Response(
          JSON.stringify([
            {
              ticket_code: 'NOC-1042',
              role_track: 'NOC',
              title: 'Branch VLAN 20 Users Cannot Reach Internal DNS',
              priority: 'P1 Critical',
              sla_minutes: 30,
              summary: 'DNS gagal di VLAN 20.',
              context: 'VLAN 10 normal.',
              attempt_status: currentAttempt ? currentAttempt.status : null,
              attempt_score: currentAttempt ? currentAttempt.total_score : null,
            },
          ]),
          { status: 200 },
        );
      }
      if (url === '/api/career/tickets/NOC-1042' && method === 'GET') {
        return new Response(
          JSON.stringify({
            ticket_code: 'NOC-1042',
            role_track: 'NOC',
            title: 'Branch VLAN 20 Users Cannot Reach Internal DNS',
            priority: 'P1 Critical',
            sla_minutes: 30,
            summary: 'DNS gagal di VLAN 20.',
            context: 'VLAN 10 normal.',
            sample_log: 'SERVFAIL internal.nexus.lab',
            tasks: ['Cek reachability IP ke 10.10.10.53'],
            rubric: ['Identifikasi scope VLAN 20'],
            limitation_note: 'Evaluasi otomatis bersifat formatif dan tidak memverifikasi tindakan nyata.',
            attempt: currentAttempt,
          }),
          { status: 200 },
        );
      }
      if (url === '/api/career/tickets/NOC-1042/submit' && method === 'POST') {
        currentAttempt = {
          id: 10,
          status: 'resolved',
          report_markdown: 'Root cause firewall VLAN 20 memblokir port 53 ke DNS 10.10.10.53.',
          checklist: { 'Cek reachability IP ke 10.10.10.53': true },
          rubric_scores: { 'Identifikasi scope VLAN 20': 90 },
          total_score: 90,
          feedback: 'Skor heuristik: 90/100.',
          started_at: '2026-12-25T11:00:00Z',
          submitted_at: '2026-12-25T11:05:00Z',
        };
        return new Response(JSON.stringify(currentAttempt), { status: 200 });
      }
      if (url === '/api/career/history') {
        return new Response(
          JSON.stringify(
            currentAttempt
              ? [
                  {
                    attempt_id: 10,
                    ticket_code: 'NOC-1042',
                    title: 'Branch VLAN 20 Users Cannot Reach Internal DNS',
                    role_track: 'NOC',
                    priority: 'P1 Critical',
                    status: 'resolved',
                    total_score: 90,
                    submitted_at: '2026-12-25T11:05:00Z',
                  },
                ]
              : [],
          ),
          { status: 200 },
        );
      }
      return new Response('{}', { status: 404 });
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter>
        <CareerPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText(/SERVFAIL internal\.nexus\.lab/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole('checkbox', { name: /Cek reachability IP/i }));
    await user.type(
      screen.getByLabelText(/Laporan Triage \/ Resolusi/i),
      'Root cause firewall VLAN 20 memblokir port 53 ke DNS 10.10.10.53.',
    );
    await user.click(screen.getByRole('button', { name: /Kirim Resolusi/i }));

    await waitFor(() => {
      expect(screen.getByText(/Hasil Evaluasi Heuristik/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Riwayat Simulasi Karier/i)).toBeInTheDocument();
    expect(screen.getByText(/bersifat formatif/i)).toBeInTheDocument();
  });
});
