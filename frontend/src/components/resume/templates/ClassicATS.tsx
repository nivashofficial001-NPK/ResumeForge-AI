import type { ResumeData } from "@/types";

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

export function ClassicATSTemplate({ data }: { data: ResumeData }) {
  const skillGroups = groupSkills(data.skills);
  const experience = data.experience.filter((e) => e.role || e.company || e.description);
  const projects = data.projects.filter((p) => p.project_name || p.description);
  const education = data.education.filter((e) => e.institution || e.degree);
  const certs = data.certifications.filter((c) => c.name);
  const langs = data.languages.filter((l) => l.language_name);

  return (
    <div
      className="a4-sheet px-12 py-10 text-[10pt] leading-[1.42] text-neutral-950"
      style={{ fontFamily: 'Georgia, "Times New Roman", serif' }}
    >
      {/* Formal Centered Double-Rule Header */}
      <header className="text-center pb-3 mb-5 border-b-4 border-double border-neutral-900">
        <h1 className="text-[21pt] font-bold uppercase tracking-[0.06em] text-neutral-950">
          {data.full_name.trim() || data.title.trim() || "Your Name"}
        </h1>
        <p className="mt-1.5 text-[9pt] text-neutral-700">
          {[data.email, data.phone, data.location, data.linkedin, data.github]
            .filter(Boolean)
            .join("   •   ")}
        </p>
      </header>

      {data.summary.trim() && (
        <section className="mb-4">
          <h2 className="text-[10.5pt] font-bold text-center border-y border-neutral-800 py-0.5 mb-2 tracking-[0.12em]">
            SUMMARY
          </h2>
          <p className="text-[9.5pt] text-justify whitespace-pre-line">{data.summary}</p>
        </section>
      )}

      {experience.length > 0 && (
        <section className="mb-4">
          <h2 className="text-[10.5pt] font-bold text-center border-y border-neutral-800 py-0.5 mb-2 tracking-[0.12em]">
            EXPERIENCE
          </h2>
          <div className="space-y-3">
            {experience.map((exp, idx) => (
              <div key={exp.id || idx}>
                <div className="flex justify-between items-baseline gap-4">
                  <span className="font-bold text-[10pt] uppercase">
                    {[exp.role, exp.company].filter(Boolean).join(" — ") || "Role"}
                  </span>
                  <span className="text-[9pt] italic text-neutral-700 shrink-0">
                    {[exp.start_date, exp.end_date].filter(Boolean).join(" - ")}
                  </span>
                </div>
                {parseBullets(exp.description).length > 0 && (
                  <ul className="mt-1 list-disc pl-5 space-y-0.5 text-[9.4pt]">
                    {parseBullets(exp.description).map((line, i) => (
                      <li key={i}>{line}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {projects.length > 0 && (
        <section className="mb-4">
          <h2 className="text-[10.5pt] font-bold text-center border-y border-neutral-800 py-0.5 mb-2 tracking-[0.12em]">
            PROJECTS
          </h2>
          <div className="space-y-2">
            {projects.map((proj, idx) => (
              <div key={proj.id || idx}>
                <p className="font-bold text-[9.8pt]">
                  {proj.project_name || "Project"}
                  {proj.technologies && (
                    <span className="font-normal italic text-[9pt] text-neutral-700">
                      {" "}
                      ({proj.technologies})
                    </span>
                  )}
                </p>
                {parseBullets(proj.description).length > 0 && (
                  <ul className="mt-0.5 list-disc pl-5 space-y-0.5 text-[9.2pt]">
                    {parseBullets(proj.description).map((line, i) => (
                      <li key={i}>{line}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {skillGroups.length > 0 && (
        <section className="mb-4">
          <h2 className="text-[10.5pt] font-bold text-center border-y border-neutral-800 py-0.5 mb-2 tracking-[0.12em]">
            SKILLS
          </h2>
          <div className="space-y-1 text-[9.4pt]">
            {skillGroups.map(([cat, items]) => (
              <p key={cat}>
                <strong>{cat}:</strong> {items.join(", ")}
              </p>
            ))}
          </div>
        </section>
      )}

      {education.length > 0 && (
        <section className="mb-4">
          <h2 className="text-[10.5pt] font-bold text-center border-y border-neutral-800 py-0.5 mb-2 tracking-[0.12em]">
            EDUCATION
          </h2>
          <div className="space-y-2">
            {education.map((edu, idx) => (
              <div key={edu.id || idx}>
                <div className="flex justify-between items-baseline gap-4">
                  <span className="font-bold text-[9.9pt]">{edu.institution || "Institution"}</span>
                  <span className="text-[9pt] italic text-neutral-700 shrink-0">
                    {[edu.start_date, edu.end_date].filter(Boolean).join(" - ")}
                  </span>
                </div>
                {(edu.degree || edu.field) && (
                  <p className="text-[9.3pt] italic">
                    {[edu.degree, edu.field].filter(Boolean).join(" in ")}
                  </p>
                )}
                {edu.description && <p className="text-[9pt] mt-0.5">{edu.description}</p>}
              </div>
            ))}
          </div>
        </section>
      )}

      {certs.length > 0 && (
        <section className="mb-4">
          <h2 className="text-[10.5pt] font-bold text-center border-y border-neutral-800 py-0.5 mb-2 tracking-[0.12em]">
            CERTIFICATIONS
          </h2>
          <ul className="list-disc pl-5 space-y-0.5 text-[9.3pt]">
            {certs.map((c, idx) => (
              <li key={c.id || idx}>
                {c.name}
                {[c.issuer, c.issue_date].filter(Boolean).length > 0 &&
                  ` — ${[c.issuer, c.issue_date].filter(Boolean).join(", ")}`}
              </li>
            ))}
          </ul>
        </section>
      )}

      {langs.length > 0 && (
        <section>
          <h2 className="text-[10.5pt] font-bold text-center border-y border-neutral-800 py-0.5 mb-2 tracking-[0.12em]">
            LANGUAGES
          </h2>
          <p className="text-center text-[9.3pt]">
            {langs
              .map((l) => (l.proficiency ? `${l.language_name} (${l.proficiency})` : l.language_name))
              .join("   •   ")}
          </p>
        </section>
      )}
    </div>
  );
}
