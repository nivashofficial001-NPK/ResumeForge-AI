import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DashboardPage } from "@/pages/DashboardPage";
import * as api from "@/lib/api";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    fetchDashboard: vi.fn(),
  };
});

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("displays resumes and metrics from backend", async () => {
    vi.mocked(api.fetchDashboard).mockResolvedValue({
      total_resumes: 2,
      total_jobs_saved: 1,
      ai_available: false,
      ai_model: "llama3.2",
      recent_resumes: [
        {
          id: "abc-123",
          title: "Backend Developer Resume",
          full_name: "Priya Nair",
          template: "modern",
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          skills_count: 8,
          experience_count: 1,
          completeness: 90,
        },
      ],
      recent_activity: [
        {
          id: "act-1",
          action: "created",
          entity_title: "Backend Developer Resume",
          resume_id: "abc-123",
          created_at: new Date().toISOString(),
        },
      ],
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText("Backend Developer Resume").length).toBeGreaterThanOrEqual(1);
    });
    expect(screen.getByText("Offline Mode Active")).toBeInTheDocument();
  });

  it("shows API error state with retry button", async () => {
    vi.mocked(api.fetchDashboard).mockRejectedValue(new Error("Network error"));

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Network error");
    });
    expect(screen.getByRole("button", { name: /Retry/i })).toBeInTheDocument();
  });
});
