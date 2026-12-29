import { describe, expect, it } from "vitest";
import { resumeSchema } from "@/lib/validation";
import { EMPTY_RESUME, SAMPLE_RESUME } from "@/lib/defaults";

describe("resumeSchema validation", () => {
  it("accepts a valid populated resume", () => {
    const result = resumeSchema.safeParse(SAMPLE_RESUME);
    expect(result.success).toBe(true);
  });

  it("rejects empty title", () => {
    const result = resumeSchema.safeParse({ ...EMPTY_RESUME, title: "   " });
    expect(result.success).toBe(false);
  });

  it("rejects invalid email address", () => {
    const result = resumeSchema.safeParse({ ...EMPTY_RESUME, email: "invalid-email" });
    expect(result.success).toBe(false);
  });

  it("rejects invalid profile URL", () => {
    const result = resumeSchema.safeParse({ ...EMPTY_RESUME, linkedin: "not a url" });
    expect(result.success).toBe(false);
  });

  it("accepts blank optional email and URLs", () => {
    const result = resumeSchema.safeParse({
      ...EMPTY_RESUME,
      title: "Draft",
      email: "",
      linkedin: "",
      github: "",
    });
    expect(result.success).toBe(true);
  });
});
