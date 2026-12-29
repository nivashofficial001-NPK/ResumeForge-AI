import { useState } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { SAMPLE_RESUME } from "@/lib/defaults";
import { ResumePreview } from "@/components/resume/ResumePreview";
import { TemplateSelector } from "@/components/resume/TemplateSelector";
import type { TemplateType } from "@/types";

function Harness() {
  const [template, setTemplate] = useState<TemplateType>("modern");
  return (
    <div>
      <TemplateSelector value={template} onChange={setTemplate} />
      <ResumePreview data={{ ...SAMPLE_RESUME, template }} />
    </div>
  );
}

describe("ResumePreview & TemplateSelector", () => {
  it("renders user resume details in live preview", () => {
    render(<ResumePreview data={SAMPLE_RESUME} />);
    expect(screen.getByText("Priya Nair")).toBeInTheDocument();
    expect(screen.getByText(/Example Tech Solutions/)).toBeInTheDocument();
    expect(screen.getByText(/PROFESSIONAL SUMMARY/i)).toBeInTheDocument();
  });

  it("switches cleanly between modern, classic, and minimal templates", async () => {
    const user = userEvent.setup();
    render(<Harness />);

    const classicRadio = screen.getByRole("radio", { name: /Classic ATS/i });
    await user.click(classicRadio);
    expect(classicRadio).toHaveAttribute("aria-checked", "true");
    expect(screen.getByText("SUMMARY")).toBeInTheDocument();

    const minimalRadio = screen.getByRole("radio", { name: /Minimal Clean/i });
    await user.click(minimalRadio);
    expect(minimalRadio).toHaveAttribute("aria-checked", "true");
    expect(screen.getByText("Priya Nair")).toBeInTheDocument();
  });
});
