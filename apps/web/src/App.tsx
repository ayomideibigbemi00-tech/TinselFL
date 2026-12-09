import { BrowserRouter, Navigate, Route, Routes } from "react-router";

import { Header } from "./components/Header";
import { ClassesPage } from "./pages/ClassesPage";
import { ConceptPage } from "./pages/ConceptPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LearnPage } from "./pages/LearnPage";
import { PrivacyPage } from "./pages/PrivacyPage";
import { SchoolPage } from "./pages/SchoolPage";
import { SignInPage } from "./pages/SignInPage";
import { LearnerProvider } from "./session/learner";
import { useSession } from "./session/session";

export function AppRoutes() {
  return (
    <>
      <Header />
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/learn" element={<LearnPage />} />
        <Route path="/concepts/:conceptId" element={<ConceptPage />} />
        <Route path="/school" element={<SchoolPage />} />
        <Route path="/classes" element={<ClassesPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}

export function App() {
  const session = useSession();

  // Readable whether or not the visitor is signed in.
  if (window.location.pathname === "/privacy") {
    return <PrivacyPage />;
  }

  if (session.status === "loading") {
    return <div className="page-message">Loading…</div>;
  }

  if (session.status === "signed-out") {
    return <SignInPage />;
  }

  return (
    <BrowserRouter>
      <LearnerProvider>
        <AppRoutes />
      </LearnerProvider>
    </BrowserRouter>
  );
}
