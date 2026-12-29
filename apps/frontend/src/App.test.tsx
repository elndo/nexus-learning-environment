import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { AppRoutes } from './App';

function renderAt(path: string) {
  return render(
    <MemoryRouter
      initialEntries={[path]}
    >
      <AppRoutes />
    </MemoryRouter>,
  );
}

describe('NEXUS Phase 1 UI Shell', () => {
  it('renders dashboard with representative mock data label', async () => {
    renderAt('/');
    expect(await screen.findByRole('heading', { name: /Selamat datang di NEXUS/i })).toBeInTheDocument();
    expect(screen.getByText(/Representative Mock Data/i)).toBeInTheDocument();
  });

  it('renders lesson reader with OSI diagram and interactive knowledge check', async () => {
    const user = userEvent.setup();
    renderAt('/lessons/osi-tcpip-encapsulation');
    expect(await screen.findByRole('heading', { name: /Model OSI, TCP\/IP/i })).toBeInTheDocument();
    expect(screen.getByRole('img', { name: /encapsulation/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Packet/i }));
    expect(screen.getByText(/Benar — Internet Layer menambahkan header IP/i)).toBeInTheDocument();
  });

  it('renders exam runner and uses custom confirmation modal instead of native confirm', async () => {
    const user = userEvent.setup();
    renderAt('/exams');
    await user.click(await screen.findByRole('button', { name: /255\.255\.255\.192/i }));
    await user.click(screen.getByRole('button', { name: /Submit Ujian/i }));
    expect(screen.getByRole('dialog', { name: /Konfirmasi Submit Ujian/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Ya, Submit/i }));
    expect(screen.getByText(/Hasil Evaluasi/i)).toBeInTheDocument();
  });

  it('keeps keyboard focus in the mobile navigation and restores it on Escape', async () => {
    const user = userEvent.setup();
    renderAt('/');

    const menuTrigger = screen.getByRole('button', { name: /Buka navigasi/i });
    await user.click(menuTrigger);
    const dialog = screen.getByRole('dialog', { name: /Menu navigasi/i });
    expect(dialog).toBeInTheDocument();
    expect(within(dialog).getByRole('link', { name: /NEXUS NetEng & Cyber Lab/i })).toHaveFocus();

    await user.tab({ shift: true });
    expect(within(dialog).getByRole('link', { name: /Backup & Settings/i })).toHaveFocus();
    await user.tab();
    expect(within(dialog).getByRole('link', { name: /NEXUS NetEng & Cyber Lab/i })).toHaveFocus();

    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog', { name: /Menu navigasi/i })).not.toBeInTheDocument();
    expect(menuTrigger).toHaveFocus();
  });

  it('shows honest screenshot placeholder and safety boundary in lab detail', async () => {
    renderAt('/labs/isolated-chr-ubuntu-baseline');
    expect(await screen.findByText(/Safety & Isolation Boundary/i)).toBeInTheDocument();
    expect(await screen.findByText('Screenshot belum tersedia')).toBeInTheDocument();
  });

  it('filters defensive auth events and disables persistent triage when backend is offline', async () => {
    const user = userEvent.setup();
    renderAt('/cybersecurity');
    expect(await screen.findByRole('heading', { name: /Auth Log Triage Workspace/i })).toBeInTheDocument();
    expect(screen.getByText('203.0.113.45 (6)')).toBeInTheDocument();

    const saveButton = screen.getByRole('button', { name: /Simpan hasil triase/i });
    expect(saveButton).toBeDisabled();
    await user.click(screen.getByRole('checkbox', { name: /dataset sintetis lokal untuk tujuan defensif/i }));
    expect(saveButton).toBeDisabled();
    expect(screen.getByText(/Backend offline: preview tersedia, penyimpanan dinonaktifkan/i)).toBeInTheDocument();

    await user.type(screen.getByRole('textbox', { name: /Search auth log/i }), 'nexus-admin');
    expect(await screen.findByText(/1 dari 7 baris event\./)).toBeInTheDocument();
  });
});
