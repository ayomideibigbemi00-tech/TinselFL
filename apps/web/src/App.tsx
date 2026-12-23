import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router";

import { AppFooter } from "./components/AppFooter";
import { Header } from "./components/Header";
import { ClassesPage } from "./pages/ClassesPage";
import { ConceptPage } from "./pages/ConceptPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LearnPage } from "./pages/LearnPage";
import { LandingPage } from "./pages/LandingPage";
import { PrivacyPage } from "./pages/PrivacyPage";
import { ProgressPage } from "./pages/ProgressPage";
import { SchoolPage } from "./pages/SchoolPage";
import { SignInPage } from "./pages/SignInPage";
import { ActivityPage } from "./pages/portal/ActivityPage";
import { ClassReportPage } from "./pages/portal/ClassReportPage";
import { LessonNotePage, LessonNotesPage } from "./pages/portal/LessonNotesPage";
import { CurriculumPage, CurriculumUploadPage } from "./pages/portal/CurriculumPage";
import { PlatformPage } from "./pages/portal/PlatformPage";
import { QuestionReportsPage } from "./pages/portal/QuestionReportsPage";
import { SchoolAdminPage } from "./pages/portal/SchoolAdminPage";
import { StudentDetailPage } from "./pages/portal/StudentDetailPage";
import { TeachPage } from "./pages/portal/TeachPage";
import { isSchoolStaff, LearnerProvider, useLearner } from "./session/learner";
import { onNavigate, signedOutView } from "./session/paths";
import { useSession } from "./session/session";

export function AppRoutes() {
  const { role, institutionId } = useLearner();
  // Teachers and school admins start at their classes, not a learner dashboard.
  const staff = isSchoolStaff(role, institutionId);

  return (
    <>
      <Header />
      <Routes>
        <Route
          path="/"
          element={staff ? <Navigate to="/teach" replace /> : <DashboardPage />}
        />
        <Route path="/teach" element={<TeachPage />} />
        <Route path="/teach/reports" element={<QuestionReportsPage scope="school" />} />
        <Route path="/teach/students/:membershipId" element={<StudentDetailPage />} />
        <Route path="/teach/notes" element={<LessonNotesPage />} />
        <Route path="/teach/notes/:noteId" element={<LessonNotePage />} />
        <Route path="/teach/:classLevel" element={<ClassReportPage />} />
        <Route path="/school-admin" element={<SchoolAdminPage />} />
        <Route path="/school-admin/activity" element={<ActivityPage />} />
        <Route path="/school-admin/curriculum" element={<CurriculumPage />} />
        <Route
          path="/school-admin/curriculum/:uploadId"
          element={<CurriculumUploadPage />}
        />
        <Route path="/platform" element={<PlatformPage />} />
        <Route
          path="/platform/reports"
          element={<QuestionReportsPage scope="independent" />}
        />
        <Route path="/learn" element={<LearnPage />} />
        <Route path="/progress" element={<ProgressPage />} />
        <Route path="/concepts/:conceptId" element={<ConceptPage />} />
        <Route path="/school" element={<SchoolPage />} />
        <Route path="/classes" element={<ClassesPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <AppFooter />
    </>
  );
}

export function App() {
  const session = useSession();
  const view = signedOutView(useLocationPath());

  // Readable whether or not the visitor is signed in.
  if (view === "privacy") {
    return <PrivacyPage />;
  }

  // Waits for sign-in to load even at the landing page, so a signed-in
  // learner opening the site never sees the landing page flash first.
  if (session.status === "loading") {
    return <SignInLoading />;
  }

  if (session.status === "signed-out") {
    return view === "landing" ? <LandingPage /> : <SignInPage />;
  }

  return (
    <BrowserRouter>
      <LearnerProvider>
        <AppRoutes />
      </LearnerProvider>
    </BrowserRouter>
  );
}

/**
 * The current path. Read fresh on every render (the router may have moved
 * while someone was signed in); signed-out moves and the back button also
 * trigger a render, since no router runs then.
 */
function useLocationPath(): string {
  const [, setPath] = useState(() => window.location.pathname);

  useEffect(() => onNavigate(() => setPath(window.location.pathname)), []);

  return window.location.pathname;
}

/** Loading sign-in. If Clerk can't be reached, say so instead of spinning forever. */
export function SignInLoading({ slowAfterMs = 10000 }: { slowAfterMs?: number }) {
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => setSlow(true), slowAfterMs);
    return () => window.clearTimeout(timer);
  }, [slowAfterMs]);

  return (
    <div className="page-message" role="status">
      <p>Loading…</p>
      {slow && (
        <p className="muted">
          Sign-in is taking a long time to load. Check your internet connection,
          then reload the page.
        </p>
      )}
    </div>
  );
}
