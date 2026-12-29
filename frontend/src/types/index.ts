export type TemplateType = string;

export interface CustomTemplate {
  id: string;
  template_key: string;
  name: string;
  source_filename: string;
  source_type: string;
  section_order: string[];
  section_labels: Record<string, string>;
  header_alignment: "left" | "center";
  font_family: "sans" | "serif";
  accent_color: string;
  detected_headings: string[];
  raw_preview_text: string;
  created_at: string;
}

export interface CustomTemplateUploadResponse {
  template: CustomTemplate;
  parsed_with_ai: boolean;
  message: string;
}

export interface EducationItem {
  id?: string;
  institution: string;
  degree: string;
  field: string;
  start_date: string;
  end_date: string;
  description: string;
}

export interface ExperienceItem {
  id?: string;
  company: string;
  role: string;
  start_date: string;
  end_date: string;
  description: string;
}

export interface SkillItem {
  id?: string;
  skill_name: string;
  category: string;
}

export interface ProjectItem {
  id?: string;
  project_name: string;
  description: string;
  technologies: string;
  project_url: string;
}

export interface CertificationItem {
  id?: string;
  name: string;
  issuer: string;
  issue_date: string;
  credential_url: string;
}

export interface LanguageItem {
  id?: string;
  language_name: string;
  proficiency: string;
}

export interface ResumeData {
  id?: string;
  title: string;
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  summary: string;
  template: TemplateType;
  created_at?: string;
  updated_at?: string;
  education: EducationItem[];
  experience: ExperienceItem[];
  skills: SkillItem[];
  projects: ProjectItem[];
  certifications: CertificationItem[];
  languages: LanguageItem[];
}

export interface ResumeSummary {
  id: string;
  title: string;
  full_name: string;
  template: TemplateType;
  created_at: string;
  updated_at: string;
  skills_count: number;
  experience_count: number;
  completeness: number;
}

export interface ActivityItem {
  id: string;
  action: string;
  entity_title: string;
  resume_id: string | null;
  created_at: string;
}

export interface DashboardData {
  total_resumes: number;
  total_jobs_saved: number;
  recent_resumes: ResumeSummary[];
  recent_activity: ActivityItem[];
  ai_available: boolean;
  ai_model: string;
}

export interface SectionCheck {
  section: string;
  present: boolean;
  note: string;
}

export interface ATSAnalyzeResponse {
  keyword_score: number;
  matched_keywords: string[];
  missing_keywords: string[];
  total_keywords_considered: number;
  section_score: number;
  section_checks: SectionCheck[];
  formatting_issues: string[];
  action_verb_suggestions: string[];
  recommendations: string[];
  disclaimer: string;
}

export interface AISectionFeedback {
  section: string;
  advice: string;
}

export interface ATSAIAnalyzeResponse {
  deterministic: ATSAnalyzeResponse;
  ai_readiness_score: number;
  overall_assessment: string;
  strengths: string[];
  critical_gaps: string[];
  section_feedback: AISectionFeedback[];
  bullet_rewrite_tips: string[];
  ats_checklist: string[];
  model: string;
  used_fallback: boolean;
  notice: string;
}

export interface BulletOptimization {
  experience_index: number;
  role: string;
  company: string;
  improved_description: string;
}

export interface ResumeOptimizeResponse {
  improved_summary: string;
  experience_updates: BulletOptimization[];
  ats_tips: string[];
  model: string;
  used_fallback: boolean;
  notice: string;
}

export interface FullResumeGenerateRequest {
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  target_role: string;
  experience_level: string;
  skills_input: string;
  education_notes: string;
  experience_notes: string;
  projects_notes: string;
  certifications_notes: string;
  languages_notes: string;
  job_description: string;
  template: string;
}

export interface FullResumeGenerateResponse {
  resume: ResumeData;
  model: string;
  used_fallback: boolean;
  notice: string;
}

export interface ChatMessage {
  role: "user" | "model";
  content: string;
}

export interface AIChatResponse {
  reply: string;
  model: string;
  used_fallback: boolean;
  resume_title: string | null;
  notice: string;
}

export interface ATSSubScores {
  formatting: number;
  keywords: number;
  clarity: number;
  completeness: number;
}

export interface ATSSectionFeedback {
  section: string;
  status: "good" | "improve" | "missing";
  feedback: string;
}

export interface ATSFileCheckResponse {
  filename: string;
  word_count: number;
  overall_score: number;
  grade: string;
  sub_scores: ATSSubScores;
  summary: string;
  strengths: string[];
  issues: string[];
  matched_keywords: string[];
  missing_keywords: string[];
  section_feedback: ATSSectionFeedback[];
  action_plan: string[];
  model: string;
  used_fallback: boolean;
  disclaimer: string;
  resume_text?: string;
}

export interface ATSFixRequest {
  filename: string;
  resume_text: string;
  issues: string[];
  action_plan: string[];
  job_description?: string;
  template?: string;
}

export interface BeforeAfterDiff {
  section: string;
  reason: string;
  before: string;
  after: string;
}

export interface ATSFixResponse {
  resume: ResumeData;
  changes_made: string[];
  diffs: BeforeAfterDiff[];
  model: string;
  used_fallback: boolean;
  notice: string;
}

export interface JobMatchResponse {
  required_skills: string[];
  preferred_skills: string[];
  experience_requirements: string[];
  education_requirements: string[];
  important_keywords: string[];
  matching_skills: string[];
  matching_preferred_skills: string[];
  missing_skills: string[];
  missing_preferred_skills: string[];
  keyword_coverage: number;
  suggestions: string[];
  saved_job_id: string | null;
  disclaimer: string;
}

export interface SavedJob {
  id: string;
  resume_id: string;
  job_title: string;
  company: string;
  job_description: string;
  created_at: string;
}

export type AITaskType =
  | "improve_summary"
  | "rewrite_bullets"
  | "action_verbs"
  | "skills_description"
  | "grammar_clarity";

export interface AIStatusResponse {
  available: boolean;
  provider: string;
  model: string;
  api_key_configured: boolean;
  message: string;
}

export interface AIImproveResponse {
  task: AITaskType;
  model: string;
  output: string;
  used_fallback: boolean;
  notice: string;
}

export interface ActionVerbsResponse {
  weak_verbs_found: string[];
  suggested_verbs: Record<string, string[]>;
  tip: string;
}

export interface AppSettings {
  gemini_model: string;
  gemini_api_key_configured: boolean;
  gemini_api_key_masked: string;
  gemini_timeout_seconds: number;
  app_name: string;
  app_version: string;
  storage_type: string;
  database_exists: boolean;
  database_size_bytes: number;
  total_resumes: number;
  total_jobs: number;
  privacy_note: string;
}
