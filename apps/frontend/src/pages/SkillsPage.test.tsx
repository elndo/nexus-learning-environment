import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { SkillsPage } from './SkillsPage';

const request = vi.fn();
const { mockUser } = vi.hoisted(() => ({ mockUser: { id: 1, display_name: 'Learner' } }));
vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ user: mockUser, backendOnline: true }) }));
vi.mock('../lib/api', () => ({
  apiRequest: (...args: unknown[]) => request(...args),
  apiDownload: vi.fn(),
}));

describe('SkillsPage', () => {
  beforeEach(() => {
    request.mockReset();
    request.mockResolvedValue([
      {
        skill_slug: 'soc-triage',
        domain: 'Cybersecurity',
        name: 'SOC Alert Triage & IR',
        target_role: 'SOC Analyst',
        level: 'Competent',
        best_score: 82,
        latest_score: 82,
        evidence_count: 1,
        gap_note: 'Continue with assessment.',
        evidence: [
          {
            source_type: 'lab_rubric',
            source_id: 'LAB-NETSEC-004',
            score_percent: 82,
            assessed_at: '2026-12-23T00:00:00Z',
            note: 'Scored rubric',
          },
        ],
        recommendations: {
          lessons: [{ slug: 'soc-alert-triage-ir', title: 'SOC Alert Triage & IR' }],
          labs: [{ slug: 'soc-ssh-bruteforce-triage', lab_code: 'LAB-SEC-001', title: 'Blue Team Triage' }],
          tickets: [{ ticket_code: 'SOC-2110', title: 'After-hours sudo', role_track: 'SOC Analyst' }],
        },
      },
    ]);
  });

  it('renders API-backed scored evidence, recommendations, and portfolio export for authenticated learner', async () => {
    render(
      <MemoryRouter>
        <SkillsPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText('SOC Alert Triage & IR')).toBeInTheDocument();
    expect(screen.getByText(/LAB-NETSEC-004/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Ekspor Portofolio JSON/i })).toBeInTheDocument();
    expect(screen.getByText(/Tiket: SOC-2110/)).toBeInTheDocument();
    expect(request).toHaveBeenCalledWith('/api/learning/skills/matrix');
  });
});
