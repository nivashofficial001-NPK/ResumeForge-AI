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

export function MinimalCleanTemplate({ data }: { data: ResumeData }) {
  const skillGroups = groupSkills(data.skills);
  const experience = data.experience.filter((e) => e.role || e.company || e.description);
  const projects = data.projects.filter((p) => p.project_name || p.description);
  const education = data.education.filter((e) => e.institution || e.degree);
  const certs = data.certifications.filter((c) => c.name);
  const langs = data.languages.filter((l) => l.language_name);

  return (
    <div className="a4-sheet px-12 py-12 text-[9.2pt] leading-[1.48] font-sans text-slate-700">
      {/* Ultra-Clean Split Minimal Header */}
      <header className="flex flex-wrap justify-between items-end gap-4 pb-5 mb-6 border-b border-slate-300">
        <div>
          <h1 className="text-[20pt] font-light tracking-tight text-slate-900">
            {data.full_name.trim() || data.title.trim() || "Your Name"}
          </h1>
          {data.location && <p className="text-[8.5pt] text-slate-400 mt-0.5">{data.location}</p>}
        </div>
        <div className="text-right text-[8.2pt] text-slate-500 space-y-0.5">
          {data.email && <p>{data.email}</p>}
          {data.phone && <p>{data.phone}</p>}
          {data.linkedin && <p>{data.linkedin}</p>}
          {data.github && <p>{data.github}</p>}
        </div>
      </header>

      <div className="space-y-6">
        {data.summary.trim() && (
          <section className="grid grid-cols-12 gap-4">
            <h2 className="col-span-3 text-[7.8pt] font-semibold uppercase tracking-[0.18em] text-slate-400 pt-0.5">
              Summary
            </h2>
            <p className="col-span-9 text-[9pt] text-slate-700 whitespace-pre-line">{data.summary}</p>
          </section>
        )}

        {experience.length > 0 && (
          <section className="grid grid-cols-12 gap-4">
            <h2 className="col-span-3 text-[7.8pt] font-semibold uppercase tracking-[0.18em] text-slate-400 pt-0.5">
              Experience
            </h2>
            <div className="col-span-9 space-y-3.5">
              {experience.map((exp, idx) => (
                <div key={exp.id || idx}>
                  <div className="flex justify-between items-baseline gap-4">
                    <h3 className="font-semibold text-[9.3pt] text-slate-900">
                      {[exp.role, exp.company].filter(Boolean).join(" / ") || "Role"}
                    </h3>
                    <span className="text-[8pt] text-slate-400 shrink-0">
                      {[exp.start_date, exp.end_date].filter(Boolean).join(" – ")}
                    </span>
                  </div>
                  {parseBullets(exp.description).length > 0 && (
                    <ul className="mt-1 space-y-0.5 text-[8.8pt] text-slate-600 pl-3 border-l border-slate-200">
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
          <section className="grid grid-cols-12 gap-4">
            <h2 className="col-span-3 text-[7.8pt] font-semibold uppercase tracking-[0.18em] text-slate-400 pt-0.5">
              Projects
            </h2>
            <div className="col-span-9 space-y-2.5">
              {projects.map((proj, idx) => (
                <div key={proj.id || idx}>
                  <h3 className="font-semibold text-[9.2pt] text-slate-900">
                    {proj.project_name || "Project"}
                    {proj.technologies && (
                      <span className="font-normal text-[8pt] text-slate-400"> · {proj.technologies}</span>
                    )}
                  </h3>
                  {parseBullets(proj.description).length > 0 && (
                    <ul className="mt-1 space-y-0.5 text-[8.7pt] text-slate-600 pl-3 border-l border-slate-200">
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
          <section className="grid grid-cols-12 gap-4">
            <h2 className="col-span-3 text-[7.8pt] font-semibold uppercase tracking-[0.18em] text-slate-400 pt-0.5">
              Skills
            </h2>
            <div className="col-span-9 space-y-1 text-[8.8pt] text-slate-700">
              {skillGroups.map(([cat, items]) => (
                <p key={cat}>
                  <span className="font-medium text-slate-900">{cat} — </span>
                  {items.join(", ")}
                </p>
              ))}
            </div>
          </section>
        )}

        {education.length > 0 && (
          <section className="grid grid-cols-12 gap-4">
            <h2 className="col-span-3 text-[7.8pt] font-semibold uppercase tracking-[0.18em] text-slate-400 pt-0.5">
              Education
            </h2>
            <div className="col-span-9 space-y-2">
              {education.map((edu, idx) => (
                <div key={edu.id || idx}>
                  <div className="flex justify-between items-baseline gap-4">
                    <h3 className="font-semibold text-[9.1pt] text-slate-900">{edu.institution || "Institution"}</h3>
                    <span className="text-[8pt] text-slate-400 shrink-0">
                      {[edu.start_date, edu.end_date].filter(Boolean).join(" – ")}
                    </span>
                  </div>
                  {(edu.degree || edu.field) && (
                    <p className="text-[8.6pt] text-slate-500">
                      {[edu.degree, edu.field].filter(Boolean).join(" in ")}
                    </p>
                  )}
                  {edu.description && <p className="text-[8.5pt] text-slate-600 mt-0.5">{edu.description}</p>}
                </div>
              ))}
            </div>
          </section>
        )}

        {certs.length > 0 && (
          <section className="grid grid-cols-12 gap-4">
            <h2 className="col-span-3 text-[7.8pt] font-semibold uppercase tracking-[0.18em] text-slate-400 pt-0.5">
              Certifications
            </h2>
            <ul className="col-span-9 space-y-0.5 text-[8.8pt] text-slate-600">
              {certs.map((c, idx) => (
                <li key={c.id || idx}>
                  <span className="font-medium text-slate-900">{c.name}</span>
                  {[c.issuer, c.issue_date].filter(Boolean).length > 0 &&
                    ` · ${[c.issuer, c.issue_date].filter(Boolean).join(" · ")}`}
                </li>
              ))}
            </ul>
          </section>
        )}

        {langs.length > 0 && (
          <section className="grid grid-cols-12 gap-4">
            <h2 className="col-span-3 text-[7.8pt] font-semibold uppercase tracking-[0.18em] text-slate-400 pt-0.5">
              Languages
            </h2>
            <p className="col-span-9 text-[8.8pt] text-slate-600">
              {langs
                .map((l) => (l.proficiency ? `${l.language_name} (${l.proficiency})` : l.language_name))
                .join(", ")}
            </p>
          </section>
        )}
      </div>
    </div>
  );
}
