import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useFieldArray, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  CheckCircle2,
  Download,
  Loader2,
  Plus,
  Save,
  Sparkles,
  Trash2,
  ZoomIn,
  ZoomOut,
  AlertCircle,
} from "lucide-react";
import {
  createResume,
  downloadResumePdf,
  extractErrorMessage,
  fetchCustomTemplates,
  fetchResume,
  fetchResumes,
  optimizeResumeWithAI,
  updateResume,
} from "@/lib/api";
import { EMPTY_RESUME, SAMPLE_RESUME } from "@/lib/defaults";
import { resumeSchema, type ResumeFormValues } from "@/lib/validation";
import type { CustomTemplate, ResumeData, ResumeOptimizeResponse, TemplateType } from "@/types";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { ResumePreview } from "@/components/resume/ResumePreview";
import { TemplateSelector } from "@/components/resume/TemplateSelector";

type SaveStatus = "idle" | "dirty" | "saving" | "saved" | "error";

export function ResumeBuilderPage() {
  const { id: routeId } = useParams<{ id?: string }>();
  const navigate = useNavigate();

  const [resumeId, setResumeId] = useState<string | null>(routeId || null);
  const [customTemplates, setCustomTemplates] = useState<CustomTemplate[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [saveError, setSaveError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [previewScale, setPreviewScale] = useState(0.68);
  const [optDialogOpen, setOptDialogOpen] = useState(false);
  const [optLoading, setOptLoading] = useState(false);
  const [optResult, setOptResult] = useState<ResumeOptimizeResponse | null>(null);
  const hydratedRef = useRef(false);
  const autosaveTimerRef = useRef<number | null>(null);

  useEffect(() => {
    fetchCustomTemplates()
      .then(setCustomTemplates)
      .catch(() => {
        // Built-in templates remain available
      });
  }, []);

  const form = useForm<ResumeFormValues>({
    resolver: zodResolver(resumeSchema),
    defaultValues: EMPTY_RESUME,
    mode: "onBlur",
  });

  const {
    register,
    control,
    reset,
    watch,
    setValue,
    getValues,
    trigger,
    formState: { errors },
  } = form;

  const educationArray = useFieldArray({ control, name: "education" });
  const experienceArray = useFieldArray({ control, name: "experience" });
  const skillsArray = useFieldArray({ control, name: "skills" });
  const projectsArray = useFieldArray({ control, name: "projects" });
  const certificationsArray = useFieldArray({ control, name: "certifications" });
  const languagesArray = useFieldArray({ control, name: "languages" });

  const liveValues = watch();

  // Load target resume + custom templates together so uploaded formats render immediately
  useEffect(() => {
    let active = true;
    hydratedRef.current = false;
    setLoading(true);
    setSaveError(null);

    const load = async () => {
      try {
        const templatesPromise = fetchCustomTemplates().catch(() => []);
        if (routeId) {
          const [data, templatesList] = await Promise.all([fetchResume(routeId), templatesPromise]);
          if (!active) return;
          setCustomTemplates(templatesList);
          setResumeId(data.id || routeId);
          reset(data);
        } else {
          const [list, templatesList] = await Promise.all([fetchResumes(), templatesPromise]);
          if (!active) return;
          setCustomTemplates(templatesList);
          if (list.length > 0) {
            navigate(`/builder/${list[0].id}`, { replace: true });
            return;
          }
          setResumeId(null);
          reset(EMPTY_RESUME);
        }
        setSaveStatus("saved");
      } catch (err) {
        if (!active) return;
        setSaveError(extractErrorMessage(err));
        setSaveStatus("error");
      } finally {
        if (active) {
          setLoading(false);
          setTimeout(() => {
            hydratedRef.current = true;
          }, 150);
        }
      }
    };

    load();
    return () => {
      active = false;
    };
  }, [routeId, reset, navigate]);

  const persistResume = useCallback(
    async (values: ResumeFormValues, navigateOnCreate = true): Promise<string | null> => {
      const valid = await trigger();
      if (!valid) {
        setSaveStatus("error");
        setSaveError("Please fix highlighted validation errors before saving.");
        return null;
      }

      setSaveStatus("saving");
      setSaveError(null);
      try {
        if (resumeId) {
          const updated = await updateResume(resumeId, values as ResumeData);
          setSaveStatus("saved");
          return updated.id || resumeId;
        } else {
          const created = await createResume(values as ResumeData);
          const newId = created.id || null;
          if (newId) {
            setResumeId(newId);
            if (navigateOnCreate) {
              navigate(`/builder/${newId}`, { replace: true });
            }
          }
          setSaveStatus("saved");
          return newId;
        }
      } catch (err) {
        setSaveStatus("error");
        setSaveError(extractErrorMessage(err));
        return null;
      }
    },
    [resumeId, trigger, navigate]
  );

  // Debounced autosave when editing an existing saved resume
  useEffect(() => {
    const subscription = watch(() => {
      if (!hydratedRef.current || !resumeId) return;
      setSaveStatus("dirty");
      if (autosaveTimerRef.current) window.clearTimeout(autosaveTimerRef.current);
      autosaveTimerRef.current = window.setTimeout(() => {
        void persistResume(getValues(), false);
      }, 1200);
    });
    return () => {
      subscription.unsubscribe();
      if (autosaveTimerRef.current) window.clearTimeout(autosaveTimerRef.current);
    };
  }, [watch, resumeId, persistResume, getValues]);

  const handleTemplateSwitch = (tpl: TemplateType) => {
    setValue("template", tpl, { shouldDirty: true, shouldTouch: true, shouldValidate: true });
    if (resumeId) {
      if (autosaveTimerRef.current) window.clearTimeout(autosaveTimerRef.current);
      const nextValues = { ...getValues(), template: tpl };
      void persistResume(nextValues, false);
    } else {
      setSaveStatus("dirty");
    }
  };

  const getTemplateLabel = (tpl: string) => {
    if (tpl === "modern") return "Modern Professional";
    if (tpl === "classic") return "Classic ATS";
    if (tpl === "minimal") return "Minimal Clean";
    const found = customTemplates.find((t) => t.template_key === tpl);
    return found ? found.name : "Custom Template";
  };

  const handleManualSave = async () => {
    if (autosaveTimerRef.current) window.clearTimeout(autosaveTimerRef.current);
    await persistResume(getValues(), true);
  };

  const handleExportPdf = async () => {
    if (autosaveTimerRef.current) window.clearTimeout(autosaveTimerRef.current);
    setExporting(true);
    try {
      const savedId = await persistResume(getValues(), true);
      if (!savedId) return;
      const tpl = getValues("template") as TemplateType;
      const { blob, filename } = await downloadResumePdf(savedId, tpl);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setSaveError(extractErrorMessage(err));
    } finally {
      setExporting(false);
    }
  };

  const handleFillSample = () => {
    reset({ ...SAMPLE_RESUME, id: resumeId || undefined });
    setSaveStatus("dirty");
  };

  const handleOpenOptimize = async () => {
    setOptDialogOpen(true);
    setOptLoading(true);
    setOptResult(null);
    setSaveError(null);
    try {
      const savedId = await persistResume(getValues(), true);
      if (!savedId) {
        setOptDialogOpen(false);
        return;
      }
      const res = await optimizeResumeWithAI({ resume_id: savedId });
      setOptResult(res);
    } catch (err) {
      setSaveError(extractErrorMessage(err));
      setOptDialogOpen(false);
    } finally {
      setOptLoading(false);
    }
  };

  const handleApplyOptimization = () => {
    if (!optResult) return;
    if (optResult.improved_summary.trim()) {
      setValue("summary", optResult.improved_summary, { shouldDirty: true });
    }
    for (const upd of optResult.experience_updates) {
      if (upd.improved_description.trim()) {
        setValue(`experience.${upd.experience_index}.description`, upd.improved_description, {
          shouldDirty: true,
        });
      }
    }
    setSaveStatus("dirty");
    setOptDialogOpen(false);
  };

  if (loading) {
    return (
      <div className="flex min-h-[420px] items-center justify-center text-sm text-slate-500 gap-2">
        <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
        Loading resume builder...
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Top Toolbar */}
      <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:flex-row lg:items-center lg:justify-between">
        <div className="flex-1 min-w-0 max-w-md space-y-1">
          <Label htmlFor="resume-title" className="text-[11px] uppercase tracking-wider text-slate-500">
            Resume Title
          </Label>
          <Input
            id="resume-title"
            {...register("title")}
            placeholder="e.g., Backend Engineer Resume"
            className="font-semibold text-navy-900"
          />
          {errors.title && (
            <p className="text-xs text-red-600" role="alert">
              {errors.title.message}
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {/* Save Status Indicator */}
          <div className="flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600">
            {saveStatus === "saving" && (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-600" />
                <span>Saving...</span>
              </>
            )}
            {saveStatus === "saved" && (
              <>
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                <span>{resumeId ? "All changes saved" : "Ready to save"}</span>
              </>
            )}
            {saveStatus === "dirty" && (
              <>
                <span className="h-2 w-2 rounded-full bg-amber-500" />
                <span>Unsaved changes</span>
              </>
            )}
            {saveStatus === "error" && (
              <>
                <AlertCircle className="h-3.5 w-3.5 text-red-600" />
                <span className="text-red-700">Save issue</span>
              </>
            )}
            {saveStatus === "idle" && <span>Draft</span>}
          </div>

          <Button variant="outline" size="sm" type="button" onClick={handleFillSample}>
            Sample Data
          </Button>

          <Button variant="outline" size="sm" type="button" onClick={handleOpenOptimize}>
            <Sparkles className="h-3.5 w-3.5 text-blue-600" />
            AI Optimize ATS
          </Button>

          <Button variant="outline" size="sm" type="button" onClick={handleManualSave}>
            <Save className="h-3.5 w-3.5" />
            Save
          </Button>

          <Button size="sm" type="button" onClick={handleExportPdf} disabled={exporting}>
            {exporting ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="h-3.5 w-3.5" />
            )}
            {exporting ? "Exporting..." : "Download PDF"}
          </Button>
        </div>
      </div>

      {saveError && <Alert variant="destructive">{saveError}</Alert>}

      {/* Main Split View */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12 items-start">
        {/* Left: Form Editor */}
        <Card className="xl:col-span-6">
          <CardContent className="p-4 sm:p-5">
            <Tabs defaultValue="personal">
              <TabsList className="w-full justify-start overflow-x-auto">
                <TabsTrigger value="personal">Personal</TabsTrigger>
                <TabsTrigger value="experience">Experience ({experienceArray.fields.length})</TabsTrigger>
                <TabsTrigger value="education">Education ({educationArray.fields.length})</TabsTrigger>
                <TabsTrigger value="skills">Skills ({skillsArray.fields.length})</TabsTrigger>
                <TabsTrigger value="projects">Projects ({projectsArray.fields.length})</TabsTrigger>
                <TabsTrigger value="more">More</TabsTrigger>
                <TabsTrigger value="template">Template</TabsTrigger>
              </TabsList>

              {/* PERSONAL */}
              <TabsContent value="personal" className="space-y-4">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <Label htmlFor="full_name">Full Name</Label>
                    <Input id="full_name" className="mt-1" placeholder="Priya Nair" {...register("full_name")} />
                  </div>
                  <div>
                    <Label htmlFor="email">Email Address</Label>
                    <Input id="email" type="email" className="mt-1" placeholder="you@example.com" {...register("email")} />
                    {errors.email && (
                      <p className="mt-1 text-xs text-red-600" role="alert">
                        {errors.email.message}
                      </p>
                    )}
                  </div>
                  <div>
                    <Label htmlFor="phone">Phone</Label>
                    <Input id="phone" className="mt-1" placeholder="+91 98765 43210" {...register("phone")} />
                  </div>
                  <div>
                    <Label htmlFor="location">Location</Label>
                    <Input id="location" className="mt-1" placeholder="City, Country" {...register("location")} />
                  </div>
                  <div>
                    <Label htmlFor="linkedin">LinkedIn URL</Label>
                    <Input id="linkedin" className="mt-1" placeholder="https://linkedin.com/in/..." {...register("linkedin")} />
                    {errors.linkedin && (
                      <p className="mt-1 text-xs text-red-600" role="alert">
                        {errors.linkedin.message}
                      </p>
                    )}
                  </div>
                  <div>
                    <Label htmlFor="github">GitHub URL</Label>
                    <Input id="github" className="mt-1" placeholder="https://github.com/..." {...register("github")} />
                    {errors.github && (
                      <p className="mt-1 text-xs text-red-600" role="alert">
                        {errors.github.message}
                      </p>
                    )}
                  </div>
                </div>

                <div>
                  <Label htmlFor="summary">Professional Summary</Label>
                  <Textarea
                    id="summary"
                    rows={5}
                    className="mt-1"
                    placeholder="Write a concise 2-3 sentence summary highlighting your real skills and experience..."
                    {...register("summary")}
                  />
                </div>
              </TabsContent>

              {/* EXPERIENCE */}
              <TabsContent value="experience" className="space-y-4">
                {experienceArray.fields.map((field, index) => (
                  <div key={field.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-navy-900">Experience #{index + 1}</span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="text-slate-500 hover:text-red-600"
                        onClick={() => experienceArray.remove(index)}
                      >
                        <Trash2 className="h-3.5 w-3.5" /> Remove
                      </Button>
                    </div>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div>
                        <Label>Role / Title</Label>
                        <Input className="mt-1" placeholder="Software Engineer" {...register(`experience.${index}.role`)} />
                      </div>
                      <div>
                        <Label>Company</Label>
                        <Input className="mt-1" placeholder="Acme Corp" {...register(`experience.${index}.company`)} />
                      </div>
                      <div>
                        <Label>Start Date</Label>
                        <Input className="mt-1" placeholder="Jun 2023" {...register(`experience.${index}.start_date`)} />
                      </div>
                      <div>
                        <Label>End Date</Label>
                        <Input className="mt-1" placeholder="Present" {...register(`experience.${index}.end_date`)} />
                      </div>
                    </div>
                    <div>
                      <Label>Description (one bullet per line)</Label>
                      <Textarea
                        rows={4}
                        className="mt-1"
                        placeholder="- Built REST APIs with FastAPI&#10;- Wrote unit tests using pytest"
                        {...register(`experience.${index}.description`)}
                      />
                    </div>
                  </div>
                ))}
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={() =>
                    experienceArray.append({ company: "", role: "", start_date: "", end_date: "", description: "" })
                  }
                >
                  <Plus className="h-4 w-4" /> Add Work Experience
                </Button>
              </TabsContent>

              {/* EDUCATION */}
              <TabsContent value="education" className="space-y-4">
                {educationArray.fields.map((field, index) => (
                  <div key={field.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-navy-900">Education #{index + 1}</span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="text-slate-500 hover:text-red-600"
                        onClick={() => educationArray.remove(index)}
                      >
                        <Trash2 className="h-3.5 w-3.5" /> Remove
                      </Button>
                    </div>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div className="sm:col-span-2">
                        <Label>Institution</Label>
                        <Input className="mt-1" placeholder="University Name" {...register(`education.${index}.institution`)} />
                      </div>
                      <div>
                        <Label>Degree</Label>
                        <Input className="mt-1" placeholder="Bachelor of Technology" {...register(`education.${index}.degree`)} />
                      </div>
                      <div>
                        <Label>Field of Study</Label>
                        <Input className="mt-1" placeholder="Computer Science" {...register(`education.${index}.field`)} />
                      </div>
                      <div>
                        <Label>Start Date</Label>
                        <Input className="mt-1" placeholder="2019" {...register(`education.${index}.start_date`)} />
                      </div>
                      <div>
                        <Label>End Date</Label>
                        <Input className="mt-1" placeholder="2023" {...register(`education.${index}.end_date`)} />
                      </div>
                    </div>
                    <div>
                      <Label>Description / Coursework</Label>
                      <Textarea rows={2} className="mt-1" {...register(`education.${index}.description`)} />
                    </div>
                  </div>
                ))}
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={() =>
                    educationArray.append({
                      institution: "",
                      degree: "",
                      field: "",
                      start_date: "",
                      end_date: "",
                      description: "",
                    })
                  }
                >
                  <Plus className="h-4 w-4" /> Add Education
                </Button>
              </TabsContent>

              {/* SKILLS */}
              <TabsContent value="skills" className="space-y-3">
                {skillsArray.fields.map((field, index) => (
                  <div key={field.id} className="flex items-center gap-2">
                    <Input
                      placeholder="Skill (e.g., Python)"
                      {...register(`skills.${index}.skill_name`)}
                      className="flex-1"
                    />
                    <Input
                      placeholder="Category (e.g., Backend)"
                      {...register(`skills.${index}.category`)}
                      className="w-40"
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      onClick={() => skillsArray.remove(index)}
                      aria-label="Remove skill"
                      className="text-slate-400 hover:text-red-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={() => skillsArray.append({ skill_name: "", category: "Technical" })}
                >
                  <Plus className="h-4 w-4" /> Add Skill
                </Button>
              </TabsContent>

              {/* PROJECTS */}
              <TabsContent value="projects" className="space-y-4">
                {projectsArray.fields.map((field, index) => (
                  <div key={field.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-navy-900">Project #{index + 1}</span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="text-slate-500 hover:text-red-600"
                        onClick={() => projectsArray.remove(index)}
                      >
                        <Trash2 className="h-3.5 w-3.5" /> Remove
                      </Button>
                    </div>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div>
                        <Label>Project Name</Label>
                        <Input className="mt-1" {...register(`projects.${index}.project_name`)} />
                      </div>
                      <div>
                        <Label>Technologies</Label>
                        <Input className="mt-1" placeholder="React, FastAPI, SQLite" {...register(`projects.${index}.technologies`)} />
                      </div>
                      <div className="sm:col-span-2">
                        <Label>Project URL</Label>
                        <Input className="mt-1" placeholder="https://github.com/..." {...register(`projects.${index}.project_url`)} />
                      </div>
                    </div>
                    <div>
                      <Label>Description</Label>
                      <Textarea rows={3} className="mt-1" {...register(`projects.${index}.description`)} />
                    </div>
                  </div>
                ))}
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={() =>
                    projectsArray.append({ project_name: "", description: "", technologies: "", project_url: "" })
                  }
                >
                  <Plus className="h-4 w-4" /> Add Project
                </Button>
              </TabsContent>

              {/* CERTIFICATIONS + LANGUAGES */}
              <TabsContent value="more" className="space-y-6">
                <div className="space-y-3">
                  <h3 className="text-sm font-semibold text-navy-900">Certifications</h3>
                  {certificationsArray.fields.map((field, index) => (
                    <div key={field.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 space-y-2.5">
                      <div className="flex justify-between items-center">
                        <span className="text-xs font-medium text-slate-600">Certification #{index + 1}</span>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          className="text-slate-500 hover:text-red-600 h-7"
                          onClick={() => certificationsArray.remove(index)}
                        >
                          <Trash2 className="h-3.5 w-3.5" /> Remove
                        </Button>
                      </div>
                      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                        <Input placeholder="Certification name" {...register(`certifications.${index}.name`)} />
                        <Input placeholder="Issuer" {...register(`certifications.${index}.issuer`)} />
                        <Input placeholder="Issue date (e.g., 2024)" {...register(`certifications.${index}.issue_date`)} />
                        <Input placeholder="Credential URL" {...register(`certifications.${index}.credential_url`)} />
                      </div>
                    </div>
                  ))}
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      certificationsArray.append({ name: "", issuer: "", issue_date: "", credential_url: "" })
                    }
                  >
                    <Plus className="h-3.5 w-3.5" /> Add Certification
                  </Button>
                </div>

                <div className="space-y-3 border-t border-slate-200 pt-5">
                  <h3 className="text-sm font-semibold text-navy-900">Languages</h3>
                  {languagesArray.fields.map((field, index) => (
                    <div key={field.id} className="flex items-center gap-2">
                      <Input placeholder="Language (e.g., English)" {...register(`languages.${index}.language_name`)} />
                      <Input placeholder="Proficiency (e.g., Fluent)" {...register(`languages.${index}.proficiency`)} className="w-40" />
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        onClick={() => languagesArray.remove(index)}
                        aria-label="Remove language"
                        className="text-slate-400 hover:text-red-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  ))}
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => languagesArray.append({ language_name: "", proficiency: "Professional" })}
                  >
                    <Plus className="h-3.5 w-3.5" /> Add Language
                  </Button>
                </div>
              </TabsContent>

              {/* TEMPLATE */}
              <TabsContent value="template" className="space-y-4">
                <div>
                  <h3 className="text-sm font-semibold text-navy-900 mb-1">Choose Resume Template</h3>
                  <p className="text-xs text-slate-500 mb-3">
                    All three templates are ATS-readable single-column layouts matching the exported A4 PDF.
                  </p>
                  <TemplateSelector
                    value={liveValues.template}
                    onChange={handleTemplateSwitch}
                    customTemplates={customTemplates}
                  />
                </div>
              </TabsContent>
            </Tabs>
          </CardContent>
        </Card>

        {/* Right: Live A4 Preview */}
        <div className="xl:col-span-6 space-y-3 sticky top-4">
          <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-navy-900">
                Live A4 Preview · <span className="text-blue-600">{getTemplateLabel(liveValues.template)}</span>
              </span>
              <div className="flex items-center gap-1.5">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7"
                  onClick={() => setPreviewScale((s) => Math.max(0.45, Number((s - 0.1).toFixed(2))))}
                  aria-label="Zoom out preview"
                >
                  <ZoomOut className="h-3.5 w-3.5" />
                </Button>
                <span className="w-11 text-center text-xs font-medium text-slate-600">
                  {Math.round(previewScale * 100)}%
                </span>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7"
                  onClick={() => setPreviewScale((s) => Math.min(1, Number((s + 0.1).toFixed(2))))}
                  aria-label="Zoom in preview"
                >
                  <ZoomIn className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>

            {/* Instant 1-Click Template Switcher */}
            <div className="flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-2">
              <span className="text-[11px] font-medium text-slate-500 mr-1">Format:</span>
              {[
                { key: "modern", label: "Modern" },
                { key: "classic", label: "Classic" },
                { key: "minimal", label: "Minimal" },
                ...customTemplates.map((ct) => ({ key: ct.template_key, label: ct.name })),
              ].map((opt) => (
                <button
                  key={opt.key}
                  type="button"
                  onClick={() => handleTemplateSwitch(opt.key)}
                  className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                    liveValues.template === opt.key
                      ? "bg-blue-600 text-white shadow-sm"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <ResumePreview
            data={liveValues as ResumeData}
            scale={previewScale}
            customTemplates={customTemplates}
          />
        </div>
      </div>

      {/* Gemini AI ATS Optimizer Dialog */}
      <Dialog open={optDialogOpen} onOpenChange={setOptDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-blue-600" />
              AI Optimize Resume for ATS (Gemini)
            </DialogTitle>
            <DialogDescription>
              Polishes phrasing using only facts already in your resume—never invents skills or metrics.
            </DialogDescription>
          </DialogHeader>

          {optLoading ? (
            <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
              Reviewing your resume with Gemini AI (or rule-based fallback)...
            </div>
          ) : optResult ? (
            <div className="space-y-4 text-sm">
              <div className="flex items-center gap-2">
                <Badge variant={optResult.used_fallback ? "warning" : "success"}>
                  {optResult.used_fallback ? "Rule-based fallback" : `Gemini · ${optResult.model}`}
                </Badge>
                <span className="text-xs text-slate-500">{optResult.notice}</span>
              </div>

              {optResult.improved_summary && (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <p className="text-xs font-semibold text-navy-900 mb-1">Suggested Summary</p>
                  <p className="text-xs text-slate-700 whitespace-pre-line">{optResult.improved_summary}</p>
                </div>
              )}

              {optResult.experience_updates.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-navy-900">Suggested Experience Bullets</p>
                  {optResult.experience_updates.map((upd) => (
                    <div key={upd.experience_index} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <p className="text-[11px] font-medium text-slate-500 mb-1">
                        {[upd.role, upd.company].filter(Boolean).join(" — ") || `Role #${upd.experience_index + 1}`}
                      </p>
                      <p className="text-xs text-slate-700 whitespace-pre-line">{upd.improved_description}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : null}

          <DialogFooter>
            <Button variant="outline" onClick={() => setOptDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleApplyOptimization} disabled={optLoading || !optResult}>
              Apply Suggestions
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
