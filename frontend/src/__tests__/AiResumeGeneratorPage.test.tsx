import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AiResumeGeneratorPage } from "@/pages/AiResumeGeneratorPage";
import * as api from "@/lib/api";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    fetchCustomTemplates: vi.fn(),
    generateFullResumeWithAI: vi.fn(),
  };
});

describe("AiResumeGeneratorPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.fetchCustomTemplates).mockResolvedValue([]);
  });

  it("loads example details and generates a live resume preview", async () => {
    vi.mocked(api.generateFullResumeWithAI).mockResolvedValue({
      model: "gemini-3.5-flash-lite",
      used_fallback: false,
      notice: "Generated via Google Gemini.",
      resume: {
        id: "gen-uuid-123",
        title: "Arjun Mehta - Backend Python Developer",
        full_name: "Arjun Mehta",
        email: "arjun.mehta@example.com",
        phone: "+91 98765 43210",
        location: "Hyderabad, India",
        linkedin: "",
        github: "",
        summary: "Backend Python developer focused on FastAPI and PostgreSQL.",
        template: "modern",
        education: [],
        experience: [
          {
            company: "BrightTech Solutions",
            role: "Junior Backend Developer",
            start_date: "Jul 2024",
            end_date: "Present",
            description: "- Developed authentication and reporting REST APIs using FastAPI.",
          },
        ],
        skills: [{ skill_name: "Python", category: "Languages" }],
        projects: [],
        certifications: [],
        languages: [],
      },
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AiResumeGeneratorPage />
      </MemoryRouter>
    );

    await user.click(screen.getByRole("button", { name: /Load Example Details/i }));
    await user.click(screen.getByRole("button", { name: /Generate Full Resume with Gemini AI/i }));

    await waitFor(() => {
      expect(screen.getByTestId("resume-preview")).toBeInTheDocument();
    });
    expect(screen.getByText("Arjun Mehta")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Edit in Builder/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Download PDF/i })).toBeInTheDocument();
  });
});
