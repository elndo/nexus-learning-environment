import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { LabsPage } from './LabsPage';

const request = vi.fn();
const { mockUser } = vi.hoisted(() => ({ mockUser: { id: 1 } }));
vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ user: mockUser, backendOnline: true }) }));
vi.mock('../lib/api', () => ({ apiRequest: (...args: unknown[]) => request(...args), apiDownload: vi.fn() }));
vi.mock('../components/diagrams/LabTopology', () => ({ LabTopology: () => <div>Mock topology</div> }));

const lab = {
  lab_code: 'LAB-WEB-001', slug: 'web-authentication-testing', title: 'Authentication Testing', domain: 'Web Application Security', level: 'Intermediate', estimated_minutes: 35, summary: 'Use a safe local fixture.',
  prerequisites: ['HTTP basics'], objectives: ['Evaluate auth states'], software_requirements: ['NEXUS'], starting_configuration: ['Fixture AUTH-01'], trust_boundary: 'Local fixture only', safety_note: 'No real credentials.', ip_table: [],
  steps: [{ title: 'Review', detail: 'Inspect fixture', expected: 'State matrix' }], troubleshooting: ['Check fixture ID'], reset_steps: ['Reset fixture'], checklist: ['Record scope'], evidence_requirements: ['No secrets'], verification: ['State matrix is complete'], rubric: [{ criterion: 'Reasoning', weightPercent: 100, description: 'Explain result' }], references: [{ label: 'OWASP', url: 'https://owasp.org/', verified: '2026-12-23' }], screenshot_status: 'No screenshot', status: 'verified', template_files: ['web-security-case-fixtures.json'],
};

describe('LabsPage', () => {
  beforeEach(() => {
    request.mockReset();
    request.mockImplementation((path: string, options?: { method?: string; body?: string }) => {
      if (path === '/api/labs') return Promise.resolve([lab]);
      if (path.endsWith('/attempt') && options?.method === 'PUT') return Promise.resolve({ status: 'completed', safety_acknowledged: true, checklist_state: {}, rubric_scores: { Reasoning: 90 }, self_notes: '', score_percent: 90, evidence: [] });
      if (path.endsWith('/attempt')) return Promise.resolve({ status: 'in_progress', safety_acknowledged: false, checklist_state: {}, rubric_scores: {}, self_notes: '', score_percent: null, evidence: [] });
      return Promise.resolve({});
    });
  });

  it('shows API-backed safety, assessment and evidence criteria and submits a scored lab', async () => {
    render(<MemoryRouter initialEntries={['/labs/web-authentication-testing']}><Routes><Route path="/labs/:slug" element={<LabsPage />} /></Routes></MemoryRouter>);
    expect(await screen.findByRole('heading', { name: /Authentication Testing/ })).toBeInTheDocument();
    expect(screen.getByText('Evaluate auth states')).toBeInTheDocument();
    expect(screen.getByText('State matrix is complete')).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText(/Saya memahami batasan ruang lingkup/));
    fireEvent.change(screen.getByLabelText(/Skor mandiri/), { target: { value: '90' } });
    fireEvent.click(screen.getByRole('button', { name: 'Selesaikan Lab' }));
    await waitFor(() => expect(request).toHaveBeenCalledWith('/api/labs/web-authentication-testing/attempt', expect.objectContaining({ method: 'PUT', body: expect.stringContaining('"mark_completed":true') })));
  });
});
