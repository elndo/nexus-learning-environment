import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { IncidentResponseWorkspace } from './IncidentResponseWorkspace';
import { apiRequest } from '../lib/api';

const mockUser = vi.hoisted(() => ({ id: 7, username: 'analyst', email: 'analyst@nexus.local', display_name: 'Analyst', roles: ['learner'], is_active: true }));

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, backendOnline: true }),
}));

vi.mock('../lib/api', () => ({ apiRequest: vi.fn(), apiDownload: vi.fn() }));

const triage = { id: 22, alert_id: 'auth-failure-burst-203.0.113.45', severity: 'high', analyst_assessment: 'potential', created_at: '2026-12-23T09:00:00Z' };
const newIncident = {
  id: 31,
  title: 'SOC incident: auth-failure-burst-203.0.113.45',
  description: 'Created from SOC triage.',
  source_triage_id: 22,
  source_alert_id: triage.alert_id,
  severity: 'high',
  priority: 'p2',
  status: 'open',
  current_stage: 'detection',
  source_alert: { title: 'Repeated SSH authentication failures', reasoning: 'Synthetic pattern requiring review.' },
  stages: [{ code: 'detection', label: 'Detection', goal: 'Capture signal.', is_current: true, checklist: [{ id: 1, label: 'Record detection signal and source', required: true, is_checked: false, analyst_claim: '' }] }],
  timeline: [{ id: 1, stage: 'detection', title: 'Incident created from SOC triage', event_type: 'observation', description: 'Source triage #22.', occurred_at: '2026-12-23T09:00:00Z' }],
  evidence: [{ id: 1, stage: 'detection', source_type: 'triage_event', source_reference: 'auth-0002', title: 'SOC event auth-0002', evidence: { event_id: 'auth-0002', kind: 'auth_failure' } }],
  notes: [],
  investigation_findings: '',
  assessment: [],
};

describe('IncidentResponseWorkspace', () => {
  beforeEach(() => {
    vi.mocked(apiRequest).mockReset();
    vi.mocked(apiRequest).mockImplementation(async <T,>(path: string, options: RequestInit = {}) => {
      if (path === '/api/incidents' && (options.method ?? 'GET') === 'GET') return [] as T;
      if (path === '/api/security/triages') return [triage] as T;
      if (path === '/api/incidents/from-triage') return newIncident as T;
      if (path === '/api/incidents/31') return newIncident as T;
      return {} as T;
    });
  });

  it('creates an incident from saved triage and displays API-backed alert and evidence', async () => {
    render(<IncidentResponseWorkspace />);
    expect(await screen.findByText(/auth-failure-burst-203\.0\.113\.45/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Create' }));

    expect(await screen.findByRole('heading', { name: /SOC incident: auth-failure-burst/i })).toBeInTheDocument();
    expect(screen.getByText(/Repeated SSH authentication failures/)).toBeInTheDocument();
    expect(screen.getByText(/SOC event auth-0002/)).toBeInTheDocument();
    await waitFor(() => expect(apiRequest).toHaveBeenCalledWith('/api/incidents/from-triage', expect.objectContaining({ method: 'POST' })));
    expect(screen.getByRole('heading', { name: 'Detection: Capture signal.' })).toBeInTheDocument();
  });
});
