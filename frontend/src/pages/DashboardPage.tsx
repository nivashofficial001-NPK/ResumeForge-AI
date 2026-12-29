import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Copy,
  Download,
  FileCheck2,
  FileText,
  MessageSquareText,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
  Wand2,
} from "lucide-react";
import {
  createResume,
  deleteResume,
  downloadResumePdf,
  duplicateResume,
  extractErrorMessage,
  fetchDashboard,
} from "@/lib/api";
import { EMPTY_RESUME, SAMPLE_RESUME } from "@/lib/defaults";
import { formatRelativeDate } from "@/lib/utils";
import type { DashboardData } from "@/types";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Progress } from "@/components/ui/progress";

export function DashboardPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{ id: string; title: string } | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchDashboard();
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleCreate = async (sample = false) => {
    setBusyAction(sample ? "sample" : "new");
    setError(null);
    try {
      const payload = sample ? SAMPLE_RESUME : { ...EMPTY_RESUME, title: "Untitled Resume" };
      const created = await createResume(payload);
      navigate(`/builder/${created.id}`);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyAction(null);
    }
  };

  const handleDuplicate = async (id: string) => {
    setBusyAction(`dup-${id}`);
    try {
      await duplicateResume(id);
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyAction(null);
    }
  };

  const handleDownloadPdf = async (id: string) => {
    setBusyAction(`pdf-${id}`);
    try {
      const { blob, filename } = await downloadResumePdf(id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyAction(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setBusyAction(`del-${deleteTarget.id}`);
    try {
      await deleteResume(deleteTarget.id);
      setDeleteTarget(null);
      await loadDashboard();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="rounded-2xl bg-gradient-to-br from-navy-900 via-navy-850 to-blue-950 p-6 text-white shadow-lg sm:p-8">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl space-y-2">
            <Badge className="bg-blue-500/20 text-blue-200 border border-blue-400/30">
              Local-First Storage · Gemini AI Ready
            </Badge>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
              Welcome to ResumeForge AI
            </h1>
            <p className="text-sm text-slate-300 leading-relaxed">
              Create ATS-friendly resumes, switch between three polished templates, run transparent
              keyword checks, and export crisp A4 PDFs—stored privately on your computer.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Button
              asChild
              size="lg"
              className="bg-blue-600 hover:bg-blue-500 text-white"
            >
              <Link to="/generate">
                <Wand2 className="h-4 w-4" />
                AI Build Full Resume
              </Link>
            </Button>
            <Button
              size="lg"
              variant="outline"
              onClick={() => handleCreate(false)}
              disabled={busyAction !== null}
              className="border-white/20 bg-white/10 text-white hover:bg-white/20 hover:text-white"
            >
              <Plus className="h-4 w-4" />
              {busyAction === "new" ? "Creating..." : "Create Blank"}
            </Button>
            <Button
              size="lg"
              variant="outline"
              onClick={() => handleCreate(true)}
              disabled={busyAction !== null}
              className="border-white/20 bg-white/10 text-white hover:bg-white/20 hover:text-white"
            >
              <Sparkles className="h-4 w-4" />
              {busyAction === "sample" ? "Loading..." : "Load Sample"}
            </Button>
          </div>
        </div>
      </div>

      {error && (
        <Alert variant="destructive">
          <div className="flex-1">{error}</div>
          <Button variant="outline" size="sm" onClick={loadDashboard}>
            Retry
          </Button>
        </Alert>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center gap-1.5">
              <FileText className="h-4 w-4 text-blue-600" />
              Total Resumes
            </CardDescription>
            <CardTitle className="text-3xl font-bold text-navy-900">
              {loading ? "—" : data?.total_resumes ?? 0}
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-slate-500">Saved locally in SQLite</CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center gap-1.5">
              <FileCheck2 className="h-4 w-4 text-blue-600" />
              ATS Score Checker
            </CardDescription>
            <CardTitle className="text-base font-semibold text-navy-900">
              Upload &amp; Review With AI
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Button asChild size="sm" variant="outline" className="w-full">
              <Link to="/ats-checker">Check ATS Score</Link>
            </Button>
          </CardContent>
        </Card>

        <Card className="border-blue-100 bg-blue-50/40">
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center gap-1.5 text-blue-700">
              <Wand2 className="h-4 w-4" />
              AI Generator
            </CardDescription>
            <CardTitle className="text-base font-semibold text-navy-900">
              Auto-Build Full Resume
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Button asChild size="sm" variant="default" className="w-full">
              <Link to="/generate">Open AI Generator</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="flex items-center gap-1.5">
              <MessageSquareText className="h-4 w-4 text-blue-600" />
              Interactive AI Chat
            </CardDescription>
            <CardTitle className="text-base font-semibold text-navy-900">
              {loading
                ? "Checking..."
                : data?.ai_available
                ? `Gemini Ready (${data.ai_model})`
                : "Offline Mode Active"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Button asChild size="sm" variant="outline" className="w-full">
              <Link to="/chat">Open AI Chat</Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Recent Resumes (Full Width) */}
      <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
            <div>
              <CardTitle>Recent Resumes</CardTitle>
              <CardDescription>Manage, edit, duplicate, or export your saved resumes.</CardDescription>
            </div>
            <Button size="sm" variant="outline" onClick={() => handleCreate(false)}>
              <Plus className="h-3.5 w-3.5" />
              New
            </Button>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="h-20 animate-pulse rounded-xl bg-slate-100" />
                ))}
              </div>
            ) : !data || data.recent_resumes.length === 0 ? (
              <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-6 py-12 text-center">
                <FileText className="h-10 w-10 text-slate-300" />
                <h3 className="mt-3 text-sm font-semibold text-slate-800">No resumes yet</h3>
                <p className="mt-1 max-w-sm text-xs text-slate-500">
                  Start from a blank resume or load a realistic sample to explore live preview,
                  templates, ATS scoring, and PDF export.
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  <Button size="sm" onClick={() => handleCreate(false)}>
                    <Plus className="h-3.5 w-3.5" /> Create Resume
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => handleCreate(true)}>
                    Load Sample
                  </Button>
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                {data.recent_resumes.map((resume) => (
                  <div
                    key={resume.id}
                    className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 transition hover:border-blue-200 hover:shadow-sm sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="min-w-0 flex-1 space-y-1.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          to={`/builder/${resume.id}`}
                          className="truncate text-sm font-semibold text-navy-900 hover:text-blue-700"
                        >
                          {resume.title}
                        </Link>
                        <Badge variant="secondary" className="capitalize text-[10px]">
                          {resume.template}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-500">
                        {resume.full_name || "Name not added"} · {resume.skills_count} skills ·{" "}
                        {resume.experience_count} roles · Updated {formatRelativeDate(resume.updated_at)}
                      </p>
                      <div className="flex items-center gap-2 max-w-xs">
                        <Progress value={resume.completeness} className="h-1.5" />
                        <span className="text-[11px] font-medium text-slate-500 shrink-0">
                          {resume.completeness}%
                        </span>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                      <Button asChild size="sm" variant="outline">
                        <Link to={`/builder/${resume.id}`}>
                          <Pencil className="h-3.5 w-3.5" /> Edit
                        </Link>
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleDownloadPdf(resume.id)}
                        disabled={busyAction === `pdf-${resume.id}`}
                        title="Download PDF"
                      >
                        <Download className="h-3.5 w-3.5" /> PDF
                      </Button>
                      <Button
                        size="icon"
                        variant="ghost"
                        onClick={() => handleDuplicate(resume.id)}
                        disabled={busyAction === `dup-${resume.id}`}
                        title="Duplicate resume"
                        aria-label={`Duplicate ${resume.title}`}
                      >
                        <Copy className="h-4 w-4" />
                      </Button>
                      <Button
                        size="icon"
                        variant="ghost"
                        className="text-slate-500 hover:bg-red-50 hover:text-red-600"
                        onClick={() => setDeleteTarget({ id: resume.id, title: resume.title })}
                        title="Delete resume"
                        aria-label={`Delete ${resume.title}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

      {/* Delete Confirmation Dialog */}
      <Dialog open={deleteTarget !== null} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete resume?</DialogTitle>
            <DialogDescription>
              This will permanently remove <strong>{deleteTarget?.title}</strong> and its linked
              education, experience, skills, projects, certifications, and saved jobs from your
              local SQLite database.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleConfirmDelete}
              disabled={busyAction !== null}
            >
              {busyAction?.startsWith("del-") ? "Deleting..." : "Delete Resume"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
