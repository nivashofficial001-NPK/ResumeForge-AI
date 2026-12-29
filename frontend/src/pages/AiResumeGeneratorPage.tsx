import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Download,
  Loader2,
  MessageSquareText,
  Pencil,
  ShieldCheck,
  Sparkles,
  Wand2,
} from "lucide-react";
import {
  downloadResumePdf,
  extractErrorMessage,
  fetchCustomTemplates,
  generateFullResumeWithAI,
} from "@/lib/api";
import type { CustomTemplate, FullResumeGenerateRequest, ResumeData } from "@/types";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ResumePreview } from "@/components/resume/ResumePreview";
import { TemplateSelector } from "@/components/resume/TemplateSelector";

const INITIAL_FORM: FullResumeGenerateRequest = {
  full_name: "",
  email: "",
  phone: "",
  location: "",
  linkedin: "",
  github: "",
  target_role: "",
  experience_level: "Fresher / Student",
  skills_input: "",
  education_notes: "",
  experience_notes: "",
  projects_notes: "",
  certifications_notes: "",
  languages_notes: "",
  job_description: "",
  template: "modern",
};

const EXAMPLE_FORM: FullResumeGenerateRequest = {
  full_name: "Arjun Mehta",
  email: "arjun.mehta@example.com",
  phone: "+91 98765 43210",
  location: "Hyderabad, India",
  linkedin: "https://linkedin.com/in/arjunmehta-example",
  github: "https://github.com/arjunmehta-example",
  target_role: "Backend Python Developer",
  experience_level: "Junior (1-2 yrs)",
  skills_input: "Python, FastAPI, SQL, PostgreSQL, SQLite, Docker, Git, pytest, REST APIs, Linux",
  education_notes: "B.Tech in Computer Science, Example Engineering College, 2020 to 2024",
  experience_notes:
    "Software Intern at BrightTech Solutions (Jan 2024 - Jun 2024): built REST API endpoints with FastAPI and SQLAlchemy, wrote pytest unit tests, helped fix database query issues.\n" +
    "Junior Backend Developer at BrightTech Solutions (Jul 2024 - Present): developed authentication and reporting endpoints, containerized services with Docker.",
  projects_notes:
    "Expense Tracker API: FastAPI + PostgreSQL REST API with monthly summaries and CSV export.\n" +
    "ResumeForge AI: Full-stack resume builder using React, FastAPI, SQLite, ReportLab.",
  certifications_notes: "AWS Certified Cloud Practitioner, Amazon Web Services, 2024",
  languages_notes: "English (Fluent), Hindi (Native)",
  job_description:
    "Looking for a Backend Python Developer with FastAPI, SQL, PostgreSQL, REST APIs, Docker, and unit testing using pytest.",
  template: "modern",
};

export function AiResumeGeneratorPage() {
  const [form, setForm] = useState<FullResumeGenerateRequest>(INITIAL_FORM);
  const [customTemplates, setCustomTemplates] = useState<CustomTemplate[]>([]);
  const [generating, setGenerating] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [generated, setGenerated] = useState<{
    resume: ResumeData;
    model: string;
    usedFallback: boolean;
    notice: string;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchCustomTemplates()
      .then(setCustomTemplates)
      .catch(() => {
        // Built-in templates remain available
      });
  }, []);

  const update = <K extends keyof FullResumeGenerateRequest>(key: K, value: string) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.full_name.trim() || !form.target_role.trim()) {
      setError("Please enter at least your Full Name and Target Role.");
      return;
    }

    setGenerating(true);
    setError(null);
    try {
      const res = await generateFullResumeWithAI(form);
      setGenerated({
        resume: res.resume,
        model: res.model,
        usedFallback: res.used_fallback,
        notice: res.notice,
      });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!generated?.resume.id) return;
    setExporting(true);
    setError(null);
    try {
      const { blob, filename } = await downloadResumePdf(
        generated.resume.id,
        generated.resume.template
      );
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

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-navy-900 flex items-center gap-2">
            <Wand2 className="h-6 w-6 text-blue-600" />
            AI Full Resume Generator
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Enter just your key details—Google Gemini automatically builds, structures, polishes,
            and saves a complete ATS-friendly resume.
          </p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => setForm({ ...EXAMPLE_FORM, template: form.template })}
        >
          <Sparkles className="h-3.5 w-3.5 text-blue-600" />
          Load Example Details
        </Button>
      </div>

      <Alert variant="default">
        <ShieldCheck className="h-4 w-4 shrink-0 mt-0.5 text-blue-700" />
        <p className="text-xs leading-relaxed">
          <strong>Truthfulness Guarantee:</strong> Gemini organizes and rewrites only the real
          information you provide—it never invents fake companies, degrees, dates, metrics, or
          skills you did not list.
        </p>
      </Alert>

      {error && <Alert variant="destructive">{error}</Alert>}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12 items-start">
        {/* Left: Quick Details Form */}
        <Card className="xl:col-span-6">
          <CardHeader className="pb-3">
            <CardTitle>Your Important Details</CardTitle>
            <CardDescription>
              Rough notes are totally fine—Gemini will format headings, skill categories, and
              action-verb bullets automatically.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleGenerate} className="space-y-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <Label htmlFor="gen-name">Full Name *</Label>
                  <Input
                    id="gen-name"
                    className="mt-1"
                    placeholder="Arjun Mehta"
                    value={form.full_name}
                    onChange={(e) => update("full_name", e.target.value)}
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="gen-role">Target Role *</Label>
                  <Input
                    id="gen-role"
                    className="mt-1"
                    placeholder="Backend Python Developer"
                    value={form.target_role}
                    onChange={(e) => update("target_role", e.target.value)}
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="gen-level">Experience Level</Label>
                  <select
                    id="gen-level"
                    value={form.experience_level}
                    onChange={(e) => update("experience_level", e.target.value)}
                    className="mt-1 flex h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm"
                  >
                    <option>Fresher / Student</option>
                    <option>Junior (1-2 yrs)</option>
                    <option>Mid-Level (3-5 yrs)</option>
                    <option>Senior (5+ yrs)</option>
                  </select>
                </div>
                <div>
                  <Label htmlFor="gen-email">Email</Label>
                  <Input
                    id="gen-email"
                    type="email"
                    className="mt-1"
                    placeholder="you@example.com"
                    value={form.email}
                    onChange={(e) => update("email", e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="gen-phone">Phone</Label>
                  <Input
                    id="gen-phone"
                    className="mt-1"
                    placeholder="+91 98765 43210"
                    value={form.phone}
                    onChange={(e) => update("phone", e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="gen-location">Location</Label>
                  <Input
                    id="gen-location"
                    className="mt-1"
                    placeholder="City, Country"
                    value={form.location}
                    onChange={(e) => update("location", e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="gen-linkedin">LinkedIn URL</Label>
                  <Input
                    id="gen-linkedin"
                    className="mt-1"
                    placeholder="https://linkedin.com/in/..."
                    value={form.linkedin}
                    onChange={(e) => update("linkedin", e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="gen-github">GitHub URL</Label>
                  <Input
                    id="gen-github"
                    className="mt-1"
                    placeholder="https://github.com/..."
                    value={form.github}
                    onChange={(e) => update("github", e.target.value)}
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="gen-skills">Key Skills (comma-separated)</Label>
                <Input
                  id="gen-skills"
                  className="mt-1"
                  placeholder="Python, FastAPI, SQL, React, Docker, Git"
                  value={form.skills_input}
                  onChange={(e) => update("skills_input", e.target.value)}
                />
              </div>

              <div>
                <Label htmlFor="gen-edu">Education (short notes)</Label>
                <Textarea
                  id="gen-edu"
                  rows={2}
                  className="mt-1"
                  placeholder="e.g., B.Tech in Computer Science, NIT Trichy, 2020-2024"
                  value={form.education_notes}
                  onChange={(e) => update("education_notes", e.target.value)}
                />
              </div>

              <div>
                <Label htmlFor="gen-exp">Work Experience / Internships (short notes)</Label>
                <Textarea
                  id="gen-exp"
                  rows={4}
                  className="mt-1"
                  placeholder="Company, role, dates, and what you did..."
                  value={form.experience_notes}
                  onChange={(e) => update("experience_notes", e.target.value)}
                />
              </div>

              <div>
                <Label htmlFor="gen-projects">Projects (short notes)</Label>
                <Textarea
                  id="gen-projects"
                  rows={3}
                  className="mt-1"
                  placeholder="Project name, tech used, what it does..."
                  value={form.projects_notes}
                  onChange={(e) => update("projects_notes", e.target.value)}
                />
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <Label htmlFor="gen-certs">Certifications (optional)</Label>
                  <Input
                    id="gen-certs"
                    className="mt-1"
                    placeholder="AWS Cloud Practitioner, 2024"
                    value={form.certifications_notes}
                    onChange={(e) => update("certifications_notes", e.target.value)}
                  />
                </div>
                <div>
                  <Label htmlFor="gen-langs">Languages (optional)</Label>
                  <Input
                    id="gen-langs"
                    className="mt-1"
                    placeholder="English (Fluent), Hindi (Native)"
                    value={form.languages_notes}
                    onChange={(e) => update("languages_notes", e.target.value)}
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="gen-jd">Target Job Description (optional — tailors real keywords)</Label>
                <Textarea
                  id="gen-jd"
                  rows={3}
                  className="mt-1"
                  placeholder="Paste the job posting so Gemini highlights matching skills you already possess..."
                  value={form.job_description}
                  onChange={(e) => update("job_description", e.target.value)}
                />
              </div>

              <div className="space-y-2 pt-1">
                <Label>Choose Template Format</Label>
                <TemplateSelector
                  value={form.template}
                  onChange={(tpl) => update("template", tpl)}
                  customTemplates={customTemplates}
                />
              </div>

              <Button type="submit" size="lg" className="w-full" disabled={generating}>
                {generating ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Generating Full Resume with Gemini AI...
                  </>
                ) : (
                  <>
                    <Wand2 className="h-4 w-4" />
                    Generate Full Resume with Gemini AI
                  </>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Right: Generated Live Preview */}
        <div className="xl:col-span-6 space-y-4 sticky top-4">
          {!generated ? (
            <Card>
              <CardContent className="flex min-h-[420px] flex-col items-center justify-center p-8 text-center">
                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 mb-3">
                  <Sparkles className="h-7 w-7" />
                </div>
                <h3 className="text-base font-semibold text-navy-900">
                  Your AI-Generated Resume Will Appear Here
                </h3>
                <p className="mt-1.5 max-w-sm text-xs text-slate-500 leading-relaxed">
                  Fill in your key details on the left (or click <strong>Load Example Details</strong>)
                  and press <strong>Generate Full Resume with Gemini AI</strong> to create a saved,
                  ATS-friendly A4 resume instantly.
                </p>
              </CardContent>
            </Card>
          ) : (
            <>
              <Card className="border-emerald-200 bg-emerald-50/50">
                <CardContent className="p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge variant={generated.usedFallback ? "warning" : "success"}>
                        {generated.usedFallback ? "Rule-based fallback" : `Gemini · ${generated.model}`}
                      </Badge>
                      <span className="text-xs font-semibold text-navy-900 truncate">
                        {generated.resume.title}
                      </span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-600">{generated.notice}</p>
                  <div className="flex flex-wrap gap-2">
                    {generated.resume.id && (
                      <Button asChild size="sm">
                        <Link to={`/builder/${generated.resume.id}`}>
                          <Pencil className="h-3.5 w-3.5" />
                          Edit in Builder
                        </Link>
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={handleDownloadPdf}
                      disabled={exporting}
                    >
                      <Download className="h-3.5 w-3.5" />
                      {exporting ? "Exporting..." : "Download PDF"}
                    </Button>
                    <Button asChild size="sm" variant="outline">
                      <Link to="/chat">
                        <MessageSquareText className="h-3.5 w-3.5" />
                        Chat With AI
                      </Link>
                    </Button>
                  </div>
                </CardContent>
              </Card>

              <ResumePreview
                data={generated.resume}
                scale={0.64}
                customTemplates={customTemplates}
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
