import { NavLink } from "react-router-dom";
import {
  FileCheck2,
  FileText,
  LayoutDashboard,
  MessageSquareText,
  Settings,
  ShieldCheck,
  Wand2,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/generate", label: "AI Generator", icon: Wand2 },
  { to: "/builder", label: "Resume Builder", icon: FileText },
  { to: "/ats-checker", label: "ATS Checker", icon: FileCheck2 },
  { to: "/chat", label: "AI Chat", icon: MessageSquareText },
  { to: "/settings", label: "Settings", icon: Settings },
];

interface SidebarProps {
  open: boolean;
  onClose: () => void;
  aiAvailable: boolean | null;
}

export function Sidebar({ open, onClose, aiAvailable }: SidebarProps) {
  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/50 backdrop-blur-sm lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy-900 text-slate-200 transition-transform duration-200 lg:static lg:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-navy-800 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white shadow-md shadow-blue-600/30">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <span className="block text-sm font-bold tracking-tight text-white">
                ResumeForge AI
              </span>
              <span className="block text-[11px] text-slate-400">Local-First Studio</span>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-slate-400 hover:bg-navy-800 hover:text-white lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={onClose}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-blue-600 text-white shadow-sm shadow-blue-900/40"
                    : "text-slate-300 hover:bg-navy-800 hover:text-white"
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-navy-800 p-4 space-y-3">
          <div className="rounded-lg bg-navy-850 p-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-medium text-slate-200">Gemini AI</span>
              <span
                className={cn(
                  "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold",
                  aiAvailable === true
                    ? "bg-emerald-500/20 text-emerald-300"
                    : aiAvailable === false
                    ? "bg-slate-700 text-slate-300"
                    : "bg-slate-800 text-slate-400"
                )}
              >
                <span
                  className={cn(
                    "h-1.5 w-1.5 rounded-full",
                    aiAvailable === true ? "bg-emerald-400" : "bg-slate-400"
                  )}
                />
                {aiAvailable === true ? "Connected" : aiAvailable === false ? "Key needed" : "Checking"}
              </span>
            </div>
            <p className="mt-1.5 leading-relaxed text-slate-400">
              {aiAvailable
                ? "Google Gemini API ready."
                : "Add your Gemini API key in Settings. Core tools work offline."}
            </p>
          </div>

          <div className="flex items-center gap-2 text-[11px] text-slate-400 px-1">
            <ShieldCheck className="h-4 w-4 text-blue-400 shrink-0" />
            <span>Stored privately on this device</span>
          </div>
        </div>
      </aside>
    </>
  );
}
