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

export function ModernProfessionalTemplate({ data }: { data: ResumeData }) {
  const skillGroups = groupSkills(data.skills);
  const experience = data.experience.filter((e) => e.role || e.company || e.description);
  const projects = data.projects.filter((p) => p.project_name || p.description);
  const education = data.education.filter((e) => e.institution || e.degree);
  const certs = data.certifications.filter((c) => c.name);
  const langs = data.languages.filter((l) => l.language_name);

  return (
    <div className="a4-sheet text-[9.5pt] leading-[1.42] font-sans text-slate-800 overflow-hidden">
      {/* Bold Navy Banner Header */}
      <header className="bg-navy-900 px-11 py-8 text-white">
        <h1 className="text-[22pt] font-bold tracking-tight leading-tight">
          {data.full_name.trim() || data.title.trim() || "Your Name"}
        </h1>
        <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1 text-[8.6pt] text-blue-100">
          {data.email && <span>{data.email}</span>}
          {data.phone && <span>{data.phone}</span>}
          {data.location && <span>{data.location}</span>}
          {data.linkedin && <span className="underline text-blue-200">{data.linkedin}</span>}
          {data.github && <span className="underline text-blue-200">{data.github}</span>}
        </div>
      </header>
      <div className="h-1.5 bg-blue-600" />

      <div className="px-11 py-7 space-y-5">
        {data.summary.trim() && (
          <section>
            <h2 className="flex items-center gap-2 text-[9.6pt] font-bold uppercase tracking-wider text-navy-900 border-b border-blue-200 pb-1 mb-2">
              <span className="inline-block h-3.5 w-1 bg-blue-600 rounded-sm" />
              Professional Summary
            </h2>
            <p className="whitespace-pre-line text-[9.2pt] text-slate-700">{data.summary}</p>
          </section>
        )}

        {experience.length > 0 && (
          <section>
            <h2 className="flex items-center gap-2 text-[9.6pt] font-bold uppercase tracking-wider text-navy-900 border-b border-blue-200 pb-1 mb-2.5">
              <span className="inline-block h-3.5 w-1 bg-blue-600 rounded-sm" />
              Experience
            </h2>
            <div className="space-y-3.5">
              {experience.map((exp, idx) => (
                <div key={exp.id || idx}>
                  <div className="flex justify-between items-baseline gap-4">
                    <h3 className="font-bold text-[9.9pt] text-navy-900">
                      {exp.role || "Role"}
                      {exp.company && (
                        <span className="font-semibold text-blue-700"> · {exp.company}</span>
                      )}
                    </h3>
                    <span className="text-[8.1pt] font-medium bg-blue-50 text-blue-800 px-2 py-0.5 rounded shrink-0">
                      {[exp.start_date, exp.end_date].filter(Boolean).join(" – ")}
                    </span>
                  </div>
                  {parseBullets(exp.description).length > 0 && (
                    <ul className="mt-1.5 list-disc pl-4 space-y-0.5 text-[9pt] text-slate-700">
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
          <section>
            <h2 className="flex items-center gap-2 text-[9.6pt] font-bold uppercase tracking-wider text-navy-900 border-b border-blue-200 pb-1 mb-2.5">
              <span className="inline-block h-3.5 w-1 bg-blue-600 rounded-sm" />
              Projects
            </h2>
            <div className="space-y-2.5">
              {projects.map((proj, idx) => (
                <div key={proj.id || idx} className="rounded-md bg-slate-50 border border-slate-100 p-2.5">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <h3 className="font-bold text-[9.5pt] text-navy-900">{proj.project_name || "Project"}</h3>
                    {proj.technologies && (
                      <span className="text-[8pt] text-blue-700 font-medium">{proj.technologies}</span>
                    )}
                  </div>
                  {parseBullets(proj.description).length > 0 && (
                    <ul className="mt-1 list-disc pl-4 space-y-0.5 text-[8.9pt] text-slate-700">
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
          <section>
            <h2 className="flex items-center gap-2 text-[9.6pt] font-bold uppercase tracking-wider text-navy-900 border-b border-blue-200 pb-1 mb-2">
              <span className="inline-block h-3.5 w-1 bg-blue-600 rounded-sm" />
              Skills
            </h2>
            <div className="space-y-1.5 text-[8.9pt]">
              {skillGroups.map(([cat, items]) => (
                <div key={cat} className="flex flex-wrap items-center gap-1.5">
                  <span className="font-bold text-navy-900 mr-1">{cat}:</span>
                  {items.map((item) => (
                    <span
                      key={item}
                      className="inline-block rounded bg-blue-50 border border-blue-100 px-2 py-0.5 text-[8.2pt] text-blue-900 font-medium"
                    >
                      {item}
                    </span>
                  ))}
                </div>
              ))}
            </div>
          </section>
        )}

        {education.length > 0 && (
          <section>
            <h2 className="flex items-center gap-2 text-[9.6pt] font-bold uppercase tracking-wider text-navy-900 border-b border-blue-200 pb-1 mb-2">
              <span className="inline-block h-3.5 w-1 bg-blue-600 rounded-sm" />
              Education
            </h2>
            <div className="space-y-2">
              {education.map((edu, idx) => (
                <div key={edu.id || idx}>
                  <div className="flex justify-between items-baseline gap-4">
                    <h3 className="font-bold text-[9.6pt] text-navy-900">{edu.institution || "Institution"}</h3>
                    <span className="text-[8.3pt] text-slate-500 shrink-0">
                      {[edu.start_date, edu.end_date].filter(Boolean).join(" – ")}
                    </span>
                  </div>
                  {(edu.degree || edu.field) && (
                    <p className="text-[9pt] italic text-blue-700">
                      {[edu.degree, edu.field].filter(Boolean).join(" in ")}
                    </p>
                  )}
                  {edu.description && <p className="text-[8.7pt] text-slate-700 mt-0.5">{edu.description}</p>}
                </div>
              ))}
            </div>
          </section>
        )}

        {certs.length > 0 && (
          <section>
            <h2 className="flex items-center gap-2 text-[9.6pt] font-bold uppercase tracking-wider text-navy-900 border-b border-blue-200 pb-1 mb-2">
              <span className="inline-block h-3.5 w-1 bg-blue-600 rounded-sm" />
              Certifications
            </h2>
            <ul className="list-disc pl-4 space-y-0.5 text-[9pt] text-slate-700">
              {certs.map((c, idx) => (
                <li key={c.id || idx}>
                  <span className="font-semibold text-navy-900">{c.name}</span>
                  {[c.issuer, c.issue_date].filter(Boolean).length > 0 &&
                    ` — ${[c.issuer, c.issue_date].filter(Boolean).join(" • ")}`}
                </li>
              ))}
            </ul>
          </section>
        )}

        {langs.length > 0 && (
          <section>
            <h2 className="flex items-center gap-2 text-[9.6pt] font-bold uppercase tracking-wider text-navy-900 border-b border-blue-200 pb-1 mb-2">
              <span className="inline-block h-3.5 w-1 bg-blue-600 rounded-sm" />
              Languages
            </h2>
            <p className="text-[9pt] text-slate-700">
              {langs
                .map((l) => (l.proficiency ? `${l.language_name} (${l.proficiency})` : l.language_name))
                .join("  ·  ")}
            </p>
          </section>
        )}
      </div>
    </div>
  );
}
