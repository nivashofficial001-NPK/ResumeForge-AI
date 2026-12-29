import { z } from "zod";

const optionalUrl = z
  .string()
  .max(500, "URL is too long.")
  .refine(
    (val) => {
      const trimmed = val.trim();
      if (!trimmed) return true;
      const withScheme = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
      try {
        const parsed = new URL(withScheme);
        return (parsed.protocol === "http:" || parsed.protocol === "https:") && parsed.hostname.includes(".");
      } catch {
        return false;
      }
    },
    { message: "Enter a valid URL (e.g., https://linkedin.com/in/yourname)." }
  );

export const educationSchema = z.object({
  id: z.string().optional(),
  institution: z.string().max(200),
  degree: z.string().max(200),
  field: z.string().max(200),
  start_date: z.string().max(50),
  end_date: z.string().max(50),
  description: z.string().max(4000),
});

export const experienceSchema = z.object({
  id: z.string().optional(),
  company: z.string().max(200),
  role: z.string().max(200),
  start_date: z.string().max(50),
  end_date: z.string().max(50),
  description: z.string().max(6000),
});

export const skillSchema = z.object({
  id: z.string().optional(),
  skill_name: z.string().max(120),
  category: z.string().max(120),
});

export const projectSchema = z.object({
  id: z.string().optional(),
  project_name: z.string().max(200),
  description: z.string().max(4000),
  technologies: z.string().max(500),
  project_url: optionalUrl,
});

export const certificationSchema = z.object({
  id: z.string().optional(),
  name: z.string().max(200),
  issuer: z.string().max(200),
  issue_date: z.string().max(50),
  credential_url: optionalUrl,
});

export const languageSchema = z.object({
  id: z.string().optional(),
  language_name: z.string().max(100),
  proficiency: z.string().max(60),
});

export const resumeSchema = z.object({
  id: z.string().optional(),
  title: z.string().trim().min(1, "Resume title is required.").max(200),
  full_name: z.string().max(200),
  email: z
    .string()
    .max(254)
    .refine(
      (val) => {
        const trimmed = val.trim();
        if (!trimmed) return true;
        return z.string().email().safeParse(trimmed).success;
      },
      { message: "Please enter a valid email address." }
    ),
  phone: z.string().max(60),
  location: z.string().max(200),
  linkedin: optionalUrl,
  github: optionalUrl,
  summary: z.string().max(5000),
  template: z
    .string()
    .refine(
      (val) => ["modern", "classic", "minimal"].includes(val) || /^custom:[0-9a-fA-F-]{36}$/.test(val),
      { message: "Select a valid built-in or uploaded template." }
    ),
  education: z.array(educationSchema),
  experience: z.array(experienceSchema),
  skills: z.array(skillSchema),
  projects: z.array(projectSchema),
  certifications: z.array(certificationSchema),
  languages: z.array(languageSchema),
});

export type ResumeFormValues = z.infer<typeof resumeSchema>;
