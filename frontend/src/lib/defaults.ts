import type { ResumeData, TemplateType } from "@/types";

export const TEMPLATES: Array<{
  id: TemplateType;
  name: string;
  description: string;
  badge: string;
}> = [
  {
    id: "modern",
    name: "Modern Professional",
    description: "Clean sans-serif hierarchy with subtle blue section dividers.",
    badge: "Popular",
  },
  {
    id: "classic",
    name: "Classic ATS",
    description: "Traditional serif centered layout built for conservative industries.",
    badge: "Traditional",
  },
  {
    id: "minimal",
    name: "Minimal Clean",
    description: "Airy modern typography with restrained slate accents.",
    badge: "Clean",
  },
];

export const EMPTY_RESUME: ResumeData = {
  title: "Untitled Resume",
  full_name: "",
  email: "",
  phone: "",
  location: "",
  linkedin: "",
  github: "",
  summary: "",
  template: "modern",
  education: [],
  experience: [],
  skills: [],
  projects: [],
  certifications: [],
  languages: [],
};

export const SAMPLE_RESUME: ResumeData = {
  title: "Software Engineer Resume (Sample)",
  full_name: "Priya Nair",
  email: "priya.nair@example.com",
  phone: "+91 98765 43210",
  location: "Bengaluru, India",
  linkedin: "https://linkedin.com/in/priyanair-example",
  github: "https://github.com/priyanair-example",
  summary:
    "Full-stack software engineer focused on building maintainable web applications with Python, FastAPI, React, and TypeScript. Experienced in relational database design, automated testing, and clean REST API development.",
  template: "modern",
  experience: [
    {
      company: "Example Tech Solutions",
      role: "Software Engineer",
      start_date: "Jun 2023",
      end_date: "Present",
      description:
        "- Developed REST API services using FastAPI, Pydantic, and SQLAlchemy.\n- Built responsive dashboard views in React, TypeScript, and Tailwind CSS.\n- Wrote automated pytest and Vitest suites to verify validation and CRUD flows.",
    },
  ],
  education: [
    {
      institution: "State Institute of Technology",
      degree: "Bachelor of Technology",
      field: "Computer Science",
      start_date: "2019",
      end_date: "2023",
      description: "Relevant coursework: Data Structures, Databases, Operating Systems, Software Engineering.",
    },
  ],
  skills: [
    { skill_name: "Python", category: "Languages" },
    { skill_name: "TypeScript", category: "Languages" },
    { skill_name: "SQL", category: "Languages" },
    { skill_name: "React", category: "Frontend" },
    { skill_name: "Tailwind CSS", category: "Frontend" },
    { skill_name: "FastAPI", category: "Backend" },
    { skill_name: "SQLAlchemy", category: "Backend" },
    { skill_name: "SQLite", category: "Databases" },
    { skill_name: "PostgreSQL", category: "Databases" },
    { skill_name: "Git", category: "Tools" },
    { skill_name: "pytest", category: "Testing" },
  ],
  projects: [
    {
      project_name: "Local Notes & Task Tracker",
      description:
        "- Created an offline-first web app with full-text search and keyboard shortcuts.\n- Designed normalized SQLite tables with foreign-key cascade deletes.",
      technologies: "React, TypeScript, FastAPI, SQLite",
      project_url: "https://github.com/priyanair-example/local-tracker",
    },
  ],
  certifications: [
    {
      name: "AWS Certified Cloud Practitioner",
      issuer: "Amazon Web Services",
      issue_date: "2024",
      credential_url: "https://aws.amazon.com/certification",
    },
  ],
  languages: [
    { language_name: "English", proficiency: "Fluent" },
    { language_name: "Hindi", proficiency: "Native" },
  ],
};
