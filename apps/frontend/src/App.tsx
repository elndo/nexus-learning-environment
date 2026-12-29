import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import { AuthProvider } from './context/AuthContext';

const AdminPage = lazy(() => import('./pages/AdminPage').then((module) => ({ default: module.AdminPage })));
const CareerPage = lazy(() => import('./pages/CareerPage').then((module) => ({ default: module.CareerPage })));
const CertificationsPage = lazy(() => import('./pages/CertificationsPage').then((module) => ({ default: module.CertificationsPage })));
const CoursesPage = lazy(() => import('./pages/CoursesPage').then((module) => ({ default: module.CoursesPage })));
const CybersecurityPage = lazy(() => import('./pages/CybersecurityPage').then((module) => ({ default: module.CybersecurityPage })));
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((module) => ({ default: module.DashboardPage })));
const ExamsPage = lazy(() => import('./pages/ExamsPage').then((module) => ({ default: module.ExamsPage })));
const LabsPage = lazy(() => import('./pages/LabsPage').then((module) => ({ default: module.LabsPage })));
const LessonReaderPage = lazy(() => import('./pages/LessonReaderPage').then((module) => ({ default: module.LessonReaderPage })));
const PathsPage = lazy(() => import('./pages/PathsPage').then((module) => ({ default: module.PathsPage })));
const LoginPage = lazy(() => import('./pages/LoginPage').then((module) => ({ default: module.LoginPage })));
const ResourcesPage = lazy(() => import('./pages/ResourcesPage').then((module) => ({ default: module.ResourcesPage })));
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((module) => ({ default: module.SettingsPage })));
const SkillsPage = lazy(() => import('./pages/SkillsPage').then((module) => ({ default: module.SkillsPage })));


export function AppRoutes() {
  return (
    <AppShell>
      <Suspense fallback={<div className="py-8 text-sm text-nexus-muted" role="status" aria-live="polite">Memuat halaman…</div>}>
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
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
