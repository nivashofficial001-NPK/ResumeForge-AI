import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import { Menu } from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { fetchAIStatus } from "@/lib/api";

export function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [aiAvailable, setAiAvailable] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    fetchAIStatus()
      .then((res) => {
        if (active) setAiAvailable(res.available);
      })
      .catch(() => {
        if (active) setAiAvailable(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} aiAvailable={aiAvailable} />

      <div className="flex flex-1 flex-col min-w-0 overflow-hidden">
        <header className="flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 lg:hidden">
          <button
            type="button"
            onClick={() => setSidebarOpen(true)}
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100"
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="text-sm font-bold text-navy-900">ResumeForge AI</span>
          <div className="w-9" />
        </header>

        <main className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-[1440px] p-4 sm:p-6 lg:p-8">
            <Outlet context={{ aiAvailable, setAiAvailable }} />
          </div>
        </main>
      </div>
    </div>
  );
}
