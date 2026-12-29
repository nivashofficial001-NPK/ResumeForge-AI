import axios from "axios";
import type {
  AIChatResponse,
  AIImproveResponse,
  AIStatusResponse,
  AITaskType,
  ActionVerbsResponse,
  AppSettings,
  ATSFileCheckResponse,
  ATSFixRequest,
  ATSFixResponse,
  ChatMessage,
  CustomTemplate,
  CustomTemplateUploadResponse,
  DashboardData,
  FullResumeGenerateRequest,
  FullResumeGenerateResponse,
  ResumeData,
  ResumeOptimizeResponse,
  ResumeSummary,
  TemplateType,
} from "@/types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 60000,
});

export function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { detail?: string; errors?: string[] } | undefined;
    if (data?.errors && data.errors.length > 0) {
      return `${data.detail || "Validation error"} ${data.errors.join(" ")}`;
    }
    if (data?.detail) return data.detail;
    if (err.code === "ERR_NETWORK") {
      return "Cannot reach the local backend server at http://127.0.0.1:8000. Make sure FastAPI is running.";
    }
    return err.message;
  }
  if (err instanceof Error) return err.message;
  return "An unexpected error occurred.";
}

// Health & Dashboard
export async function fetchDashboard(): Promise<DashboardData> {
  const { data } = await apiClient.get<DashboardData>("/dashboard");
  return data;
}

// Resumes CRUD
export async function fetchResumes(): Promise<ResumeSummary[]> {
  const { data } = await apiClient.get<ResumeSummary[]>("/resumes");
  return data;
}

export async function fetchResume(id: string): Promise<ResumeData> {
  const { data } = await apiClient.get<ResumeData>(`/resumes/${id}`);
  return data;
}

export async function createResume(payload: ResumeData): Promise<ResumeData> {
  const { data } = await apiClient.post<ResumeData>("/resumes", payload);
  return data;
}

export async function updateResume(id: string, payload: Partial<ResumeData>): Promise<ResumeData> {
  const { data } = await apiClient.put<ResumeData>(`/resumes/${id}`, payload);
  return data;
}

export async function deleteResume(id: string): Promise<void> {
  await apiClient.delete(`/resumes/${id}`);
}

export async function duplicateResume(id: string): Promise<ResumeData> {
  const { data } = await apiClient.post<ResumeData>(`/resumes/${id}/duplicate`);
  return data;
}

export async function downloadResumePdf(id: string, template?: TemplateType): Promise<{ blob: Blob; filename: string }> {
  const resp = await apiClient.get(`/resumes/${id}/pdf`, {
    params: template ? { template } : undefined,
    responseType: "blob",
  });
  const disposition = resp.headers["content-disposition"] as string | undefined;
  let filename = `resume_${template || "modern"}.pdf`;
  if (disposition) {
    const match = disposition.match(/filename="?([^"]+)"?/i);
    if (match?.[1]) filename = match[1];
  }
  return { blob: resp.data as Blob, filename };
}

// Custom Uploaded Templates
export async function fetchCustomTemplates(): Promise<CustomTemplate[]> {
  const { data } = await apiClient.get<CustomTemplate[]>("/templates");
  return data;
}

export async function uploadTemplateFile(file: File, name?: string): Promise<CustomTemplateUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (name?.trim()) formData.append("name", name.trim());
  const { data } = await apiClient.post<CustomTemplateUploadResponse>("/templates/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function updateCustomTemplate(
  id: string,
  payload: Partial<Pick<CustomTemplate, "name" | "section_order" | "section_labels" | "header_alignment" | "font_family" | "accent_color">>
): Promise<CustomTemplate> {
  const { data } = await apiClient.put<CustomTemplate>(`/templates/${id}`, payload);
  return data;
}

export async function deleteCustomTemplate(id: string): Promise<void> {
  await apiClient.delete(`/templates/${id}`);
}

export async function createResumeFromTemplate(
  id: string,
  payload: { title?: string; prefill_from_upload?: boolean }
): Promise<ResumeData> {
  const { data } = await apiClient.post<ResumeData>(`/templates/${id}/create-resume`, payload);
  return data;
}

export async function optimizeResumeWithAI(payload: {
  resume_id: string;
  job_description?: string;
}): Promise<ResumeOptimizeResponse> {
  const { data } = await apiClient.post<ResumeOptimizeResponse>("/ai/optimize-resume", payload);
  return data;
}

export async function generateFullResumeWithAI(
  payload: FullResumeGenerateRequest
): Promise<FullResumeGenerateResponse> {
  const { data } = await apiClient.post<FullResumeGenerateResponse>("/ai/generate-resume", payload);
  return data;
}

// AI Assistant & Interactive Gemini Chat
export async function fetchAIStatus(): Promise<AIStatusResponse> {
  const { data } = await apiClient.get<AIStatusResponse>("/ai/status");
  return data;
}

export async function improveTextWithAI(payload: {
  task: AITaskType;
  text: string;
  target_role?: string;
}): Promise<AIImproveResponse> {
  const { data } = await apiClient.post<AIImproveResponse>("/ai/improve", payload);
  return data;
}

export async function sendAiChatMessage(payload: {
  messages: ChatMessage[];
  resume_id?: string;
}): Promise<AIChatResponse> {
  const { data } = await apiClient.post<AIChatResponse>("/ai/chat", payload);
  return data;
}

// ATS Score Checker (Gemini AI)
export async function checkUploadedResumeATS(
  file: File,
  jobDescription?: string
): Promise<ATSFileCheckResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (jobDescription?.trim()) formData.append("job_description", jobDescription.trim());
  const { data } = await apiClient.post<ATSFileCheckResponse>("/ats-checker/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function checkSavedResumeATS(payload: {
  resume_id: string;
  job_description?: string;
}): Promise<ATSFileCheckResponse> {
  const { data } = await apiClient.post<ATSFileCheckResponse>("/ats-checker/saved", payload);
  return data;
}

export async function fixResumeIssuesWithAI(payload: ATSFixRequest): Promise<ATSFixResponse> {
  const { data } = await apiClient.post<ATSFixResponse>("/ats-checker/fix-issues", payload);
  return data;
}

export async function fetchActionVerbs(text: string, category?: string): Promise<ActionVerbsResponse> {
  const { data } = await apiClient.post<ActionVerbsResponse>("/ai/action-verbs", { text, category });
  return data;
}

// Settings
export async function fetchSettings(): Promise<AppSettings> {
  const { data } = await apiClient.get<AppSettings>("/settings");
  return data;
}

export async function updateSettings(payload: {
  gemini_model: string;
  gemini_api_key?: string;
  clear_api_key?: boolean;
}): Promise<AppSettings> {
  const { data } = await apiClient.put<AppSettings>("/settings", payload);
  return data;
}

export async function exportAllDataJson(): Promise<ResumeData[]> {
  const { data } = await apiClient.get<ResumeData[]>("/settings/export");
  return data;
}

export async function clearAllLocalData(): Promise<void> {
  await apiClient.delete("/settings/data");
}
