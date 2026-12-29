import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  Eye,
  FileCheck2,
  FileText,
  Info,
  ListChecks,
  Loader2,
  Pencil,
  RefreshCw,
  Sparkles,
  Upload,
  Wand2,
  XCircle,
} from "lucide-react";
import {
  checkSavedResumeATS,
  checkUploadedResumeATS,
  downloadResumePdf,
  extractErrorMessage,
  fetchResumes,
  fixResumeIssuesWithAI,
} from "@/lib/api";
import type { ATSFileCheckResponse, ATSFixResponse, ResumeSummary } from "@/types";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { ResumePreview } from "@/components/resume/ResumePreview";
import { BeforeAfterDiffView } from "@/components/ui/BeforeAfterDiffView";

function scoreColor(score: number) {
  if (score >= 80) return { text: "text-emerald-600", bar: "bg-emerald-600", badge: "success" as const };
  if (score >= 60) return { text: "text-blue-700", bar: "bg-blue-600", badge: "default" as const };
  return { text: "text-amber-600", bar: "bg-amber-500", badge: "warning" as const };
}

export function AtsScoreCheckerPage() {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [fixing, setFixing] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [activeTab, setActiveTab] = useState<"report" | "preview">("report");
  const [previewTemplate, setPreviewTemplate] = useState<"modern" | "classic" | "minimal">("modern");
  const [previewScale, setPreviewScale] = useState(0.76);
  const [result, setResult] = useState<ATSFileCheckResponse | null>(null);
  const [fixedResult, setFixedResult] = useState<ATSFixResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const resultsTopRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    fetchResumes()
      .then(setResumes)
      .catch(() => {
        // File upload works independently
      });
  }, []);

  const handleFileSelect = (file: File) => {
    setSelectedFile(file);
    setSelectedResumeId("");
    setFixedResult(null);
    setError(null);
  };

  const handleAnalyze = async () => {
    if (!selectedFile && !selectedResumeId) {
      setError("Upload a resume file (.pdf, .docx, .txt, .md) or choose one of your saved resumes.");
      return;
    }

    setAnalyzing(true);
    setError(null);
    setFixedResult(null);
    try {
      const data = selectedFile
        ? await checkUploadedResumeATS(selectedFile, jobDescription)
        : await checkSavedResumeATS({
            resume_id: selectedResumeId,
            job_description: jobDescription,
          });
      setResult(data);
      setActiveTab("report");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setAnalyzing(false);
    }
  };

  const handleFixIssues = async () => {
    if (!result?.resume_text?.trim()) {
      setError("No extracted resume text available to fix. Re-upload and analyze your resume first.");
      return;
    }

    setFixing(true);
    setError(null);
    try {
      const fixed = await fixResumeIssuesWithAI({
        filename: result.filename,
        resume_text: result.resume_text,
        issues: result.issues,
        action_plan: result.action_plan,
        job_description: jobDescription,
        template: previewTemplate,
      });
      setFixedResult(fixed);
      setActiveTab("preview");
      setTimeout(() => {
        if (typeof resultsTopRef.current?.scrollIntoView === "function") {
          resultsTopRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      }, 100);
      // Refresh saved resumes list
      fetchResumes().then(setResumes).catch(() => {});
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setFixing(false);
    }
  };

  const handleReCheckFixed = async () => {
    if (!fixedResult?.resume.id) return;
    setAnalyzing(true);
    setError(null);
    try {
      const updated = await checkSavedResumeATS({
        resume_id: fixedResult.resume.id,
        job_description: jobDescription,
      });
      setResult(updated);
      setActiveTab("report");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDownloadFixedPdf = async () => {
    if (!fixedResult?.resume.id) return;
    setExporting(true);
    setError(null);
    try {
      const { blob, filename } = await downloadResumePdf(fixedResult.resume.id, previewTemplate);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setExporting(false);
    }
  };

  const tone = result ? scoreColor(result.overall_score) : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-navy-900 flex items-center gap-2">
          <FileCheck2 className="h-6 w-6 text-blue-600" />
          ATS Score Checker
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Upload your resume file, preview it, check your real-world ATS readiness score, and let
          Gemini AI fix the issues in one click.
        </p>
      </div>

      {/* Upload + Options */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle>Upload Resume File</CardTitle>
            <CardDescription>
              Supports .pdf, .docx, .txt, and .md files (max 5 MB) — or select a saved resume.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                const f = e.dataTransfer.files?.[0];
                if (f) handleFileSelect(f);
              }}
              onClick={() => fileInputRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click();
              }}
              className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition cursor-pointer ${
                dragActive
                  ? "border-blue-600 bg-blue-50"
                  : selectedFile
                  ? "border-emerald-400 bg-emerald-50/40"
                  : "border-slate-300 bg-slate-50/70 hover:border-blue-400 hover:bg-blue-50/30"
              }`}
            >
              {selectedFile ? (
                <>
                  <FileText className="h-8 w-8 text-emerald-600 mb-2" />
                  <p className="text-sm font-semibold text-navy-900">{selectedFile.name}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {(selectedFile.size / 1024).toFixed(1)} KB · Click to replace file
                  </p>
                </>
              ) : (
                <>
                  <Upload className="h-8 w-8 text-blue-600 mb-2" />
                  <p className="text-sm font-semibold text-navy-900">
                    Click to upload or drag &amp; drop your resume
                  </p>
                  <p className="mt-1 text-xs text-slate-500">PDF, DOCX, TXT, or Markdown (max 5 MB)</p>
                </>
              )}
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt,.md"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleFileSelect(f);
                }}
                className="hidden"
                data-testid="ats-file-input"
              />
            </div>

            {resumes.length > 0 && (
              <div>
                <Label htmlFor="ats-saved-select">Or check a saved resume</Label>
                <select
                  id="ats-saved-select"
                  value={selectedResumeId}
                  onChange={(e) => {
                    setSelectedResumeId(e.target.value);
                    if (e.target.value) setSelectedFile(null);
                  }}
                  className="mt-1.5 flex h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900"
                >
                  <option value="">Use uploaded file above</option>
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title} {r.full_name ? `(${r.full_name})` : ""}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardTitle>Target Job Description (Optional)</CardTitle>
            <CardDescription>
              Paste a job posting to score role alignment &amp; missing keywords, or leave blank for
              a general real-world ATS review.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Textarea
              rows={7}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste target job description here (optional)..."
              aria-label="Job description"
            />
            <Button onClick={handleAnalyze} disabled={analyzing} size="lg" className="w-full">
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Analyzing Resume with Gemini AI...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Analyze ATS Score with Gemini AI
                </>
              )}
            </Button>
          </CardContent>
        </Card>
      </div>

      {error && <Alert variant="destructive">{error}</Alert>}

      {/* Results Area with ATS Report | Resume Preview Tabs */}
      {result && tone && (
        <div ref={resultsTopRef} className="space-y-5" data-testid="ats-checker-results">
          {/* Overall Score Hero Card */}
          <Card className="border-slate-200 shadow-sm">
            <CardContent className="p-6">
              <div className="flex flex-col gap-6 md:flex-row md:items-center">
                <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 px-8 py-5 shrink-0">
                  <span className={`text-5xl font-extrabold tracking-tight ${tone.text}`}>
                    {result.overall_score}
                  </span>
                  <span className="text-xs font-medium text-slate-400">out of 100</span>
                  <Badge variant={tone.badge} className="mt-2">
                    {result.grade}
                  </Badge>
                </div>

                <div className="flex-1 space-y-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-bold text-navy-900">{result.filename}</h2>
                    <Badge variant="secondary">{result.word_count} words</Badge>
                    <Badge variant={result.used_fallback ? "warning" : "success"}>
                      {result.used_fallback ? "Rule-based estimate" : `Gemini · ${result.model}`}
                    </Badge>
                  </div>
                  <p className="text-sm text-slate-700 leading-relaxed">{result.summary}</p>
                  <div className="grid grid-cols-2 gap-3 pt-1 sm:grid-cols-4">
                    {[
                      { label: "Formatting", value: result.sub_scores.formatting },
                      { label: "Keywords", value: result.sub_scores.keywords },
                      { label: "Clarity", value: result.sub_scores.clarity },
                      { label: "Completeness", value: result.sub_scores.completeness },
                    ].map((metric) => {
                      const mt = scoreColor(metric.value);
                      return (
                        <div key={metric.label} className="space-y-1">
                          <div className="flex items-center justify-between text-xs">
                            <span className="text-slate-500">{metric.label}</span>
                            <span className={`font-semibold ${mt.text}`}>{metric.value}%</span>
                          </div>
                          <Progress value={metric.value} indicatorClassName={mt.bar} className="h-1.5" />
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Tabs: ATS Report | Resume Preview */}
          <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as "report" | "preview")}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <TabsList>
                <TabsTrigger value="report" className="gap-1.5">
                  <FileCheck2 className="h-3.5 w-3.5" /> ATS Report
                </TabsTrigger>
                <TabsTrigger value="preview" className="gap-1.5">
                  <Eye className="h-3.5 w-3.5" /> Resume Preview
                  {fixedResult && (
                    <Badge variant="success" className="ml-1 text-[10px]">
                      Fixed
                    </Badge>
                  )}
                </TabsTrigger>
              </TabsList>

              <Button onClick={handleFixIssues} disabled={fixing} size="sm">
                {fixing ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Fixing Issues with Gemini AI...
                  </>
                ) : (
                  <>
                    <Wand2 className="h-3.5 w-3.5" />
                    Fix Issues with Gemini AI
                  </>
                )}
              </Button>
            </div>

            {/* TAB 1: ATS REPORT */}
            <TabsContent value="report" className="space-y-6 mt-4">
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-2 text-emerald-700">
                      <CheckCircle2 className="h-4 w-4" /> Strengths
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-700">
                      {result.strengths.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-2 text-amber-700">
                      <AlertTriangle className="h-4 w-4" /> Issues to Fix
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-700">
                      {result.issues.map((issue, i) => (
                        <li key={i}>{issue}</li>
                      ))}
                    </ul>
                    <Button onClick={handleFixIssues} disabled={fixing} className="w-full">
                      {fixing ? (
                        <>
                          <Loader2 className="h-4 w-4 animate-spin" />
                          Fixing Issues with Gemini AI...
                        </>
                      ) : (
                        <>
                          <Wand2 className="h-4 w-4" />
                          Fix These Issues with Gemini AI
                        </>
                      )}
                    </Button>
                  </CardContent>
                </Card>
              </div>

              {(result.matched_keywords.length > 0 || result.missing_keywords.length > 0) && (
                <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                  <Card>
                    <CardHeader className="pb-3">
                      <CardTitle className="text-sm text-emerald-700">
                        Detected / Matched Keywords ({result.matched_keywords.length})
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="flex flex-wrap gap-1.5">
                      {result.matched_keywords.length > 0 ? (
                        result.matched_keywords.map((kw) => (
                          <Badge key={kw} variant="success">
                            {kw}
                          </Badge>
                        ))
                      ) : (
                        <span className="text-xs text-slate-400">None detected</span>
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader className="pb-3">
                      <CardTitle className="text-sm text-amber-700">
                        Suggested Missing Keywords ({result.missing_keywords.length})
                      </CardTitle>
                      <CardDescription>Only add terms you genuinely have experience with.</CardDescription>
                    </CardHeader>
                    <CardContent className="flex flex-wrap gap-1.5">
                      {result.missing_keywords.length > 0 ? (
                        result.missing_keywords.map((kw) => (
                          <Badge key={kw} variant="warning">
                            {kw}
                          </Badge>
                        ))
                      ) : (
                        <span className="text-xs text-emerald-700">No major missing keywords flagged!</span>
                      )}
                    </CardContent>
                  </Card>
                </div>
              )}

              {result.section_feedback.length > 0 && (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle>Section-by-Section Review</CardTitle>
                  </CardHeader>
                  <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {result.section_feedback.map((sf, i) => (
                      <div
                        key={`${sf.section}-${i}`}
                        className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-xs"
                      >
                        {sf.status === "good" ? (
                          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                        ) : sf.status === "missing" ? (
                          <XCircle className="h-4 w-4 text-red-500 shrink-0 mt-0.5" />
                        ) : (
                          <AlertTriangle className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
                        )}
                        <div>
                          <p className="font-semibold text-navy-900">{sf.section}</p>
                          <p className="text-slate-600 mt-0.5 leading-relaxed">{sf.feedback}</p>
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}

              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="flex items-center gap-2">
                    <ListChecks className="h-4 w-4 text-blue-600" />
                    Action Plan to Boost Your Score
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <ol className="list-decimal pl-5 space-y-1.5 text-sm text-slate-700">
                    {result.action_plan.map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ol>
                  <Alert variant="neutral">
                    <Info className="h-4 w-4 shrink-0 mt-0.5 text-blue-600" />
                    <p className="text-xs leading-relaxed">{result.disclaimer}</p>
                  </Alert>
                </CardContent>
              </Card>
            </TabsContent>

            {/* TAB 2: RESUME PREVIEW + BELOW FIX ISSUES BUTTON */}
            <TabsContent value="preview" className="space-y-5 mt-4" data-testid="ats-resume-preview-tab">
              {fixedResult ? (
                <>
                  {/* What Gemini Fixed Summary Card */}
                  <Card className="border-emerald-200 bg-emerald-50/50">
                    <CardHeader className="pb-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <CardTitle className="text-base text-emerald-900 flex items-center gap-2">
                          <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                          Resume Fixed by Gemini AI
                        </CardTitle>
                        <Badge variant={fixedResult.used_fallback ? "warning" : "success"}>
                          {fixedResult.used_fallback ? "Rule-based cleanup" : `Gemini · ${fixedResult.model}`}
                        </Badge>
                      </div>
                      <CardDescription className="text-emerald-800/80">{fixedResult.notice}</CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <ul className="list-disc pl-5 space-y-1 text-xs text-emerald-950">
                        {fixedResult.changes_made.map((c, i) => (
                          <li key={i}>{c}</li>
                        ))}
                      </ul>

                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        {fixedResult.resume.id && (
                          <Button asChild size="sm">
                            <Link to={`/builder/${fixedResult.resume.id}`}>
                              <Pencil className="h-3.5 w-3.5" /> Edit in Builder
                            </Link>
                          </Button>
                        )}
                        <Button size="sm" variant="outline" onClick={handleDownloadFixedPdf} disabled={exporting}>
                          <Download className="h-3.5 w-3.5" />
                          {exporting ? "Exporting..." : "Download Fixed PDF"}
                        </Button>
                        <Button size="sm" variant="outline" onClick={handleReCheckFixed} disabled={analyzing}>
                          <RefreshCw className={`h-3.5 w-3.5 ${analyzing ? "animate-spin" : ""}`} />
                          Re-Check ATS Score
                        </Button>
                      </div>
                    </CardContent>
                  </Card>

                  {/* Highlighted Before / After Changes */}
                  {fixedResult.diffs && fixedResult.diffs.length > 0 && (
                    <BeforeAfterDiffView diffs={fixedResult.diffs} />
                  )}

                  {/* Template Format & Zoom Switcher */}
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-sm">
                    <span className="text-xs font-semibold text-navy-900">
                      Fixed A4 Resume Preview
                    </span>
                    <div className="flex flex-wrap items-center gap-2">
                      <div className="flex items-center gap-1">
                        {(["modern", "classic", "minimal"] as const).map((tpl) => (
                          <button
                            key={tpl}
                            type="button"
                            onClick={() => setPreviewTemplate(tpl)}
                            className={`rounded-md px-2.5 py-1 text-xs font-medium capitalize transition ${
                              previewTemplate === tpl
                                ? "bg-blue-600 text-white"
                                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                            }`}
                          >
                            {tpl}
                          </button>
                        ))}
                      </div>
                      <div className="flex items-center gap-1 border-l border-slate-200 pl-2">
                        <button
                          type="button"
                          onClick={() => setPreviewScale((s) => Math.max(0.5, Number((s - 0.1).toFixed(2))))}
                          className="rounded border border-slate-200 px-2 py-0.5 text-xs hover:bg-slate-50"
                          aria-label="Zoom out preview"
                        >
                          −
                        </button>
                        <span className="w-10 text-center text-[11px] font-medium text-slate-600">
                          {Math.round(previewScale * 100)}%
                        </span>
                        <button
                          type="button"
                          onClick={() => setPreviewScale((s) => Math.min(1, Number((s + 0.1).toFixed(2))))}
                          className="rounded border border-slate-200 px-2 py-0.5 text-xs hover:bg-slate-50"
                          aria-label="Zoom in preview"
                        >
                          +
                        </button>
                      </div>
                    </div>
                  </div>

                  <ResumePreview
                    data={{ ...fixedResult.resume, template: previewTemplate }}
                    scale={previewScale}
                  />
                </>
              ) : (
                <Card>
                  <CardHeader className="pb-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <CardTitle className="text-base">Original Resume Preview (ATS Text View)</CardTitle>
                        <CardDescription>
                          This is the exact readable text extracted from <strong>{result.filename}</strong>.
                          Click <strong>Fix Issues with Gemini AI</strong> below to transform it into a formatted A4 resume with Before/After highlights.
                        </CardDescription>
                      </div>
                      <Badge variant="secondary">{result.word_count} words</Badge>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="mx-auto max-w-[794px] rounded-xl border border-slate-200 bg-white p-6 sm:p-10 shadow-sm">
                      <div className="space-y-1.5 font-sans text-sm leading-relaxed text-slate-800">
                        {(result.resume_text || "")
                          .split("\n")
                          .map((rawLine, idx) => {
                            const line = rawLine.trim();
                            if (!line) return <div key={idx} className="h-2" />;
                            const isHeading =
                              line.length <= 42 &&
                              (line === line.toUpperCase() ||
                                /^(summary|professional summary|experience|work experience|education|skills|technical skills|projects|certifications|languages|profile|objective)\b/i.test(
                                  line
                                ));
                            if (idx === 0) {
                              return (
                                <h3 key={idx} className="text-xl font-bold text-navy-900 border-b border-slate-200 pb-2 mb-2">
                                  {line}
                                </h3>
                              );
                            }
                            if (isHeading) {
                              return (
                                <h4
                                  key={idx}
                                  className="mt-4 pt-2 text-xs font-bold uppercase tracking-wider text-blue-700 border-b border-blue-100 pb-0.5"
                                >
                                  {line}
                                </h4>
                              );
                            }
                            return (
                              <p key={idx} className={line.startsWith("-") || line.startsWith("•") ? "pl-3 text-slate-700" : "text-slate-700"}>
                                {line}
                              </p>
                            );
                          })}
                        {!result.resume_text?.trim() && (
                          <p className="text-slate-400">No extracted text preview available.</p>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Prominent Fix Issues Action Bar RIGHT BELOW the Preview */}
              <Card className="border-blue-200 bg-blue-50/50">
                <CardContent className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-navy-900">
                      {fixedResult
                        ? "Want Gemini to refine this resume again?"
                        : `Ready to fix ${result.issues.length} issue(s) found in your resume?`}
                    </h3>
                    <p className="text-xs text-slate-600 mt-0.5">
                      Gemini AI rewrites weak bullets, fixes structure, and saves a polished
                      ATS-friendly version without inventing fake experience.
                    </p>
                  </div>
                  <Button
                    onClick={handleFixIssues}
                    disabled={fixing}
                    size="lg"
                    className="shrink-0"
                    data-testid="fix-issues-button"
                  >
                    {fixing ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Fixing with Gemini AI...
                      </>
                    ) : (
                      <>
                        <Wand2 className="h-4 w-4" />
                        Fix Issues with Gemini AI
                      </>
                    )}
                  </Button>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      )}
    </div>
  );
}
