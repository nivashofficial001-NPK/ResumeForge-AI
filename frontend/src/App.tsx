import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { DashboardPage } from "@/pages/DashboardPage";
import { AiResumeGeneratorPage } from "@/pages/AiResumeGeneratorPage";
import { ResumeBuilderPage } from "@/pages/ResumeBuilderPage";
import { AtsScoreCheckerPage } from "@/pages/AtsScoreCheckerPage";
import { AiChatPage } from "@/pages/AiChatPage";
import { SettingsPage } from "@/pages/SettingsPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/generate" element={<AiResumeGeneratorPage />} />
          <Route path="/builder" element={<ResumeBuilderPage />} />
          <Route path="/builder/:id" element={<ResumeBuilderPage />} />
          <Route path="/ats-checker" element={<AtsScoreCheckerPage />} />
          <Route path="/chat" element={<AiChatPage />} />
          <Route path="/ai" element={<Navigate to="/chat" replace />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
