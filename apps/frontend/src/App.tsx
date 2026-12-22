import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import { AdminPage } from './pages/AdminPage';
import { CareerPage } from './pages/CareerPage';
import { CertificationsPage } from './pages/CertificationsPage';
import { CoursesPage } from './pages/CoursesPage';
import { CybersecurityPage } from './pages/CybersecurityPage';
import { DashboardPage } from './pages/DashboardPage';
import { ExamsPage } from './pages/ExamsPage';
import { LessonReaderPage } from './pages/LessonReaderPage';
import { PathsPage } from './pages/PathsPage';
import { AuthProvider } from './context/AuthContext';
import { LoginPage } from './pages/LoginPage';
import { ResourcesPage } from './pages/ResourcesPage';
import { SettingsPage } from './pages/SettingsPage';
import { SkillsPage } from './pages/SkillsPage';

const LabsPage = lazy(() => import('./pages/LabsPage').then((module) => ({ default: module.LabsPage })));

export function AppRoutes() {
  return (
    <AppShell>
      <Suspense fallback={<div className="p-6 text-sm text-nexus-muted">Memuat Virtual Lab Center…</div>}>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/paths" element={<PathsPage />} />
        <Route path="/paths/:slug" element={<PathsPage />} />
        <Route path="/courses" element={<CoursesPage />} />
        <Route path="/courses/:slug" element={<CoursesPage />} />
        <Route path="/lessons/:slug" element={<LessonReaderPage />} />
        <Route path="/labs" element={<LabsPage />} />
        <Route path="/labs/:slug" element={<LabsPage />} />
        <Route path="/exams" element={<ExamsPage />} />
        <Route path="/cybersecurity" element={<CybersecurityPage />} />
        <Route path="/career" element={<CareerPage />} />
        <Route path="/skills" element={<SkillsPage />} />
        <Route path="/certifications" element={<CertificationsPage />} />
        <Route path="/resources" element={<ResourcesPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      </Suspense>
    </AppShell>
  );
}

export default function App() {
  return (
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
