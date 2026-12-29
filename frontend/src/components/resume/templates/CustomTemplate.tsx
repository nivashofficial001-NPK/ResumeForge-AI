import type { CustomTemplate, ResumeData } from "@/types";

function parseBullets(text: string): string[] {
  return text
    .split("\n")
    .map((line) => line.trim().replace(/^[•\-*]\s*/, ""))
    .filter(Boolean);
}

function groupSkills(skills: ResumeData["skills"]): Array<[string, string[]]> {
  const map = new Map<string, string[]>();
  for (const s of skills) {
    const name = s.skill_name.trim();
    if (!name) continue;
    const cat = s.category.trim() || "Technical";
    if (!map.has(cat)) map.set(cat, []);
    map.get(cat)!.push(name);
  }
  return Array.from(map.entries());
}

const DEFAULT_ORDER = [
  "summary",
  "experience",
  "projects",
  "skills",
  "education",
  "certifications",
  "languages",
];

export function CustomUploadedTemplate({
  data,
  template,
}: {
  data: ResumeData;
  template: CustomTemplate;
}) {
  const skillGroups = groupSkills(data.skills);
  const experience = data.experience.filter((e) => e.role || e.company || e.description);
  const projects = data.projects.filter((p) => p.project_name || p.description);
  const education = data.education.filter((e) => e.institution || e.degree);
  const certs = data.certifications.filter((c) => c.name);
  const langs = data.languages.filter((l) => l.language_name);

  const accent = template.accent_color || "#1d4ed8";
  const isCentered = template.header_alignment === "center";
  const fontStyle =
    template.font_family === "serif"
      ? { fontFamily: 'Georgia, "Times New Roman", serif' }
      : undefined;
  const order = template.section_order?.length ? template.section_order : DEFAULT_ORDER;

  const headingFor = (key: string) =>
    (template.section_labels?.[key] || key).toUpperCase();

  const renderSection = (key: string) => {
    switch (key) {
      case "summary":
        if (!data.summary.trim()) return null;
        return (
          <section key={key} className="mb-4">
            <h2
              className="text-[9.5pt] font-bold tracking-wider pb-0.5 mb-2 border-b"
              style={{ color: accent, borderColor: accent }}
            >
              {headingFor("summary")}
            </h2>
            <p className="whitespace-pre-line text-[9.2pt] text-slate-700">{data.summary}</p>
          </section>
        );
      case "experience":
        if (experience.length === 0) return null;
        return (
          <section key={key} className="mb-4">
            <h2
              className="text-[9.5pt] font-bold tracking-wider pb-0.5 mb-2 border-b"
              style={{ color: accent, borderColor: accent }}
            >
              {headingFor("experience")}
            </h2>
            <div className="space-y-3">
              {experience.map((exp, idx) => (
                <div key={exp.id || idx}>
                  <div className="flex justify-between items-baseline gap-4">
                    <h3 className="font-bold text-[9.8pt] text-slate-900">
                      {[exp.role, exp.company].filter(Boolean).join(" — ") || "Role"}
                    </h3>
                    <span className="text-[8.5pt] italic text-slate-500 shrink-0">
                      {[exp.start_date, exp.end_date].filter(Boolean).join(" – ")}
                    </span>
                  </div>
                  {parseBullets(exp.description).length > 0 && (
                    <ul className="mt-1 list-disc pl-4 space-y-0.5 text-[9.1pt] text-slate-700">
                      {parseBullets(exp.description).map((line, i) => (
                        <li key={i}>{line}</li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </section>
        );
      case "projects":
        if (projects.length === 0) return null;
        return (
          <section key={key} className="mb-4">
            <h2
              className="text-[9.5pt] font-bold tracking-wider pb-0.5 mb-2 border-b"
              style={{ color: accent, borderColor: accent }}
            >
              {headingFor("projects")}
            </h2>
            <div className="space-y-2.5">
              {projects.map((proj, idx) => (
                <div key={proj.id || idx}>
                  <h3 className="font-bold text-[9.6pt] text-slate-900">
                    {proj.project_name || "Project"}
                  </h3>
                  {proj.technologies && (
                    <p className="text-[8.5pt] italic text-slate-500">
                      Technologies: {proj.technologies}
                    </p>
                  )}
                  {parseBullets(proj.description).length > 0 && (
                    <ul className="mt-1 list-disc pl-4 space-y-0.5 text-[9pt] text-slate-700">
                      {parseBullets(proj.description).map((line, i) => (
                        <li key={i}>{line}</li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </section>
        );
      case "skills":
        if (skillGroups.length === 0) return null;
        return (
          <section key={key} className="mb-4">
            <h2
              className="text-[9.5pt] font-bold tracking-wider pb-0.5 mb-2 border-b"
              style={{ color: accent, borderColor: accent }}
            >
              {headingFor("skills")}
            </h2>
            <div className="space-y-1 text-[9.1pt]">
              {skillGroups.map(([cat, items]) => (
                <p key={cat}>
                  <span className="font-semibold text-slate-900">{cat}:</span>{" "}
                  <span className="text-slate-700">{items.join(", ")}</span>
                </p>
              ))}
            </div>
          </section>
        );
      case "education":
        if (education.length === 0) return null;
        return (
          <section key={key} className="mb-4">
            <h2
              className="text-[9.5pt] font-bold tracking-wider pb-0.5 mb-2 border-b"
              style={{ color: accent, borderColor: accent }}
            >
              {headingFor("education")}
            </h2>
            <div className="space-y-2">
              {education.map((edu, idx) => (
                <div key={edu.id || idx}>
                  <div className="flex justify-between items-baseline gap-4">
                    <h3 className="font-bold text-[9.6pt] text-slate-900">
                      {edu.institution || "Institution"}
                    </h3>
                    <span className="text-[8.5pt] italic text-slate-500 shrink-0">
                      {[edu.start_date, edu.end_date].filter(Boolean).join(" – ")}
                    </span>
                  </div>
                  {(edu.degree || edu.field) && (
                    <p className="text-[9pt] italic text-slate-600">
                      {[edu.degree, edu.field].filter(Boolean).join(" in ")}
                    </p>
                  )}
                  {edu.description && (
                    <p className="text-[8.8pt] text-slate-700 mt-0.5">{edu.description}</p>
                  )}
                </div>
              ))}
            </div>
          </section>
        );
      case "certifications":
        if (certs.length === 0) return null;
        return (
          <section key={key} className="mb-4">
            <h2
              className="text-[9.5pt] font-bold tracking-wider pb-0.5 mb-2 border-b"
              style={{ color: accent, borderColor: accent }}
            >
              {headingFor("certifications")}
            </h2>
            <ul className="list-disc pl-4 space-y-0.5 text-[9pt] text-slate-700">
              {certs.map((c, idx) => (
                <li key={c.id || idx}>
                  <span className="font-medium text-slate-900">{c.name}</span>
                  {[c.issuer, c.issue_date].filter(Boolean).length > 0 &&
                    ` — ${[c.issuer, c.issue_date].filter(Boolean).join(" • ")}`}
                </li>
              ))}
            </ul>
          </section>
        );
      case "languages":
        if (langs.length === 0) return null;
        return (
          <section key={key}>
            <h2
              className="text-[9.5pt] font-bold tracking-wider pb-0.5 mb-2 border-b"
              style={{ color: accent, borderColor: accent }}
            >
              {headingFor("languages")}
            </h2>
            <p className="text-[9.1pt] text-slate-700">
              {langs
                .map((l) => (l.proficiency ? `${l.language_name} (${l.proficiency})` : l.language_name))
                .join(", ")}
            </p>
          </section>
        );
      default:
        return null;
    }
  };

  return (
    <div
      className="a4-sheet px-12 py-10 text-[10pt] leading-[1.42] text-slate-800"
      style={fontStyle}
    >
      <header
        className={`border-b-2 pb-3 mb-4 ${isCentered ? "text-center" : "text-left"}`}
        style={{ borderColor: accent }}
      >
        <h1 className="text-[20pt] font-bold tracking-tight text-slate-900 leading-tight">
          {data.full_name.trim() || data.title.trim() || "Your Name"}
        </h1>
        <div
          className={`mt-1.5 flex flex-wrap gap-x-3 gap-y-1 text-[8.8pt] text-slate-600 ${
            isCentered ? "justify-center" : "justify-start"
          }`}
        >
          {data.email && <span style={{ color: accent }}>{data.email}</span>}
          {data.phone && <span>{data.phone}</span>}
          {data.location && <span>{data.location}</span>}
          {data.linkedin && (
            <span className="underline" style={{ color: accent }}>
              {data.linkedin}
            </span>
          )}
          {data.github && (
            <span className="underline" style={{ color: accent }}>
              {data.github}
            </span>
          )}
        </div>
      </header>

      {order.map((sectionKey) => renderSection(sectionKey))}
    </div>
  );
}
