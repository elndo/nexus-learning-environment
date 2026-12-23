import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { CybersecurityPage } from './CybersecurityPage';
import { apiRequest } from '../lib/api';

const mockUser = vi.hoisted(() => ({ id: 10, username: 'security-learner', email: 'security@nexus.local', display_name: 'Security Learner', roles: ['learner'], is_active: true }));
vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ user: mockUser, backendOnline: true }) }));
vi.mock('../lib/api', () => ({ apiRequest: vi.fn(), apiDownload: vi.fn() }));

const events = [
  { event_id: 'log-000001', timestamp: '2026-12-22T02:11:58Z', host: 'ubuntu-lab', pid: '4098', kind: 'auth_failure', username: 'root', source_ip: '203.0.113.45', source_port: '52408', message: 'Failed password for root', raw: 'original log line' },
  { event_id: 'log-000002', timestamp: '2026-12-22T02:12:01Z', host: 'ubuntu-lab', pid: '4102', kind: 'auth_failure', username: 'admin', source_ip: '203.0.113.45', source_port: '52411', message: 'Failed password for admin', raw: 'original log line' },
  { event_id: 'log-000003', timestamp: '2026-12-22T02:12:03Z', host: 'ubuntu-lab', pid: '4104', kind: 'auth_failure', username: 'root', source_ip: '203.0.113.45', source_port: '52412', message: 'Failed password for root', raw: 'original log line' },
];
const alert = { alert_id: 'auth-failure-burst-203.0.113.45', title: 'Repeated SSH authentication failures', severity: 'medium', reasoning: 'Three auth failures in a short window.', mitre_candidates: [] };
const preview = { source_format: 'linux_authlog', original_filename: 'auth.log', size_bytes: 320, line_count: 3, event_count: 3, unparsed_count: 0, summary: { auth_failure: 3 }, alerts: [alert], events, preview_event_limit: 50, is_truncated: false, supported_formats: ['Linux auth.log / RFC3164-style syslog', 'NEXUS JSONL event schema'] };
let imports: Array<{ id: number; dataset_code: string; original_filename: string; source_format: string; size_bytes: number; line_count: number; event_count: number; unparsed_count: number; created_at: string }> = [];

describe('Security log import workflow', () => {
  beforeEach(() => {
    imports = [];
    vi.mocked(apiRequest).mockReset();
    vi.mocked(apiRequest).mockImplementation(async <T,>(path: string, options: RequestInit = {}) => {
      if (path === '/api/security/imports/preview') return preview as T;
      if (path === '/api/security/imports' && options.method === 'POST') {
        imports = [{ id: 42, dataset_code: 'import-0123456789abcdef0123456789abcdef', original_filename: 'auth.log', source_format: 'linux_authlog', size_bytes: 320, line_count: 3, event_count: 3, unparsed_count: 0, created_at: '2026-12-23T08:00:00Z' }];
        return { ...imports[0], alerts: [alert], preview_events: events } as T;
      }
      if (path === '/api/security/imports') return imports as T;
      if (path === '/api/security/imports/42') return { dataset_code: imports[0]?.dataset_code, version: 'import-1', events, alerts: [alert] } as T;
      if (path.startsWith('/api/security/datasets/')) return { dataset_code: 'auth-ssh-bruteforce-v1', version: '1.0', events: [], alerts: [] } as T;
      if (path === '/api/incidents') return [] as T;
      if (path === '/api/security/triages') return [] as T;
      return {} as T;
    });
  });

  it('previews a local file, confirms import, and opens the saved dataset', async () => {
    const user = userEvent.setup();
    render(<MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><CybersecurityPage /></MemoryRouter>);
    const file = new File([events.map((event) => event.raw).join('\n')], 'auth.log', { type: 'text/plain' });
    fireEvent.change(screen.getByLabelText('Security log file'), { target: { files: [file] } });
    await user.click(screen.getByRole('button', { name: 'Preview parse' }));

    expect(await screen.findByRole('heading', { name: /Preview: auth\.log · linux_authlog/i })).toBeInTheDocument();
    expect(screen.getByText(/3 events · 0 unparsed · 3 lines/)).toBeInTheDocument();
    expect(screen.getAllByText('Failed password for root').length).toBeGreaterThan(0);
    const previewCall = vi.mocked(apiRequest).mock.calls.find(([path]) => path === '/api/security/imports/preview');
    expect(previewCall?.[1]?.body).toBeInstanceOf(FormData);

    await user.click(screen.getByRole('button', { name: 'Import dataset' }));
    expect(await screen.findByText(/Dataset import-0123456789abcdef0123456789abcdef tersimpan/i)).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole('combobox', { name: 'Active security dataset' })).toHaveValue('import-0123456789abcdef0123456789abcdef'));
    expect(await screen.findByText('Repeated SSH authentication failures')).toBeInTheDocument();
    expect(vi.mocked(apiRequest).mock.calls.some(([path]) => path === '/api/security/imports/42')).toBe(true);
  });
});
