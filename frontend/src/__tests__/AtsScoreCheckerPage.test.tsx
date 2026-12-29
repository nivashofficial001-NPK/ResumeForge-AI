import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AtsScoreCheckerPage } from "@/pages/AtsScoreCheckerPage";
import * as api from "@/lib/api";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    fetchResumes: vi.fn(),
    checkUploadedResumeATS: vi.fn(),
    fixResumeIssuesWithAI: vi.fn(),
  };
});

describe("AtsScoreCheckerPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.fetchResumes).mockResolvedValue([]);
  });

  it("uploads a resume, opens Resume Preview tab, and fixes issues with Gemini AI", async () => {
    vi.mocked(api.checkUploadedResumeATS).mockResolvedValue({
      filename: "resume.txt",
      word_count: 240,
      overall_score: 74,
      grade: "Strong",
      sub_scores: { formatting: 80, keywords: 72, clarity: 70, completeness: 74 },
      summary: "Solid resume with room to tighten verbs.",
      strengths: ["Clean single-column formatting"],
      issues: ["Passive verbs detected"],
      matched_keywords: ["python", "fastapi"],
      missing_keywords: ["docker"],
      section_feedback: [{ section: "Experience", status: "improve", feedback: "Use active verbs." }],
      action_plan: ["Strengthen bullets"],
      model: "gemini-3.5-flash-lite",
      used_fallback: false,
      disclaimer: "Practical ATS readiness estimate.",
      resume_text: "Priya Nair\npriya@example.com\nPython FastAPI developer",
    });

    vi.mocked(api.fixResumeIssuesWithAI).mockResolvedValue({
      model: "gemini-3.5-flash-lite",
      used_fallback: false,
      notice: "Fixed via Google Gemini.",
      changes_made: ["Replaced passive verbs with active verbs."],
      diffs: [
        {
          section: "Experience",
          reason: "Replaced weak passive phrasing with an active verb.",
          before: "helped build python backend apis",
          after: "Developed Python backend APIs",
        },
      ],
      resume: {
        id: "fixed-uuid-1",
        title: "Priya Nair (ATS Fixed)",
        full_name: "Priya Nair",
        email: "priya@example.com",
        phone: "",
        location: "",
        linkedin: "",
        github: "",
        summary: "Python developer building FastAPI backend services.",
        template: "modern",
        education: [],
        experience: [],
        skills: [{ skill_name: "Python", category: "Languages" }],
        projects: [],
        certifications: [],
        languages: [],
      },
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AtsScoreCheckerPage />
      </MemoryRouter>
    );

    const fileInput = screen.getByTestId("ats-file-input") as HTMLInputElement;
    const file = new File(["Python FastAPI resume content"], "resume.txt", { type: "text/plain" });
    await user.upload(fileInput, file);
    await user.click(screen.getByRole("button", { name: /Analyze ATS Score with Gemini AI/i }));

    await waitFor(() => {
      expect(screen.getByTestId("ats-checker-results")).toBeInTheDocument();
    });
    expect(screen.getByText("74")).toBeInTheDocument();

    // Switch to Resume Preview tab
    await user.click(screen.getByRole("tab", { name: /Resume Preview/i }));
    await waitFor(() => {
      expect(screen.getByTestId("ats-resume-preview-tab")).toBeInTheDocument();
    });

    // Click Fix Issues with Gemini AI below the preview
    await user.click(screen.getByTestId("fix-issues-button"));
    await waitFor(() => {
      expect(screen.getByText(/Resume Fixed by Gemini AI/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Replaced passive verbs with active verbs/i)).toBeInTheDocument();
    expect(screen.getByTestId("before-after-diff-view")).toBeInTheDocument();
    expect(screen.getByText(/Before \(Original\)/i)).toBeInTheDocument();
    expect(screen.getByText(/After \(Gemini Fixed\)/i)).toBeInTheDocument();
    expect(screen.getByTestId("resume-preview")).toBeInTheDocument();
  });
});
