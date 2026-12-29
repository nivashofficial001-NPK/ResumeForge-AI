import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AiChatPage } from "@/pages/AiChatPage";
import * as api from "@/lib/api";

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    fetchAIStatus: vi.fn(),
    fetchResumes: vi.fn(),
    sendAiChatMessage: vi.fn(),
  };
});

describe("AiChatPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.HTMLElement.prototype.scrollIntoView = vi.fn();
    vi.mocked(api.fetchAIStatus).mockResolvedValue({
      available: true,
      provider: "gemini",
      model: "gemini-3.5-flash-lite",
      api_key_configured: true,
      message: "Connected",
    });
    vi.mocked(api.fetchResumes).mockResolvedValue([]);
  });

  it("sends a chat message and renders Gemini reply", async () => {
    vi.mocked(api.sendAiChatMessage).mockResolvedValue({
      reply: "Focus your summary on Python, FastAPI, and testing experience.",
      model: "gemini-3.5-flash-lite",
      used_fallback: false,
      resume_title: null,
      notice: "Powered by Google Gemini.",
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AiChatPage />
      </MemoryRouter>
    );

    const box = screen.getByLabelText(/Chat message/i);
    await user.type(box, "How can I improve my summary?");
    await user.click(screen.getByRole("button", { name: /Send message/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Focus your summary on Python, FastAPI, and testing experience/i)
      ).toBeInTheDocument();
    });
  });
});
