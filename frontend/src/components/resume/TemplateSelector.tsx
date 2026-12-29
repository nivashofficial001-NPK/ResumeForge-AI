import { Check, Upload } from "lucide-react";
import { TEMPLATES } from "@/lib/defaults";
import type { CustomTemplate, TemplateType } from "@/types";
import { cn } from "@/lib/utils";

interface TemplateSelectorProps {
  value: TemplateType;
  onChange: (value: TemplateType) => void;
  customTemplates?: CustomTemplate[];
}

export function TemplateSelector({ value, onChange, customTemplates = [] }: TemplateSelectorProps) {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3" role="radiogroup" aria-label="Built-in resume templates">
        {TEMPLATES.map((tpl) => {
          const selected = value === tpl.id;
          return (
            <button
              key={tpl.id}
              type="button"
              role="radio"
              aria-checked={selected}
              onClick={() => onChange(tpl.id)}
              className={cn(
                "relative rounded-xl border p-3 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500",
                selected
                  ? "border-blue-600 bg-blue-50/70 ring-1 ring-blue-600"
                  : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-900">{tpl.name}</span>
                {selected && (
                  <span className="flex h-4 w-4 items-center justify-center rounded-full bg-blue-600 text-white">
                    <Check className="h-3 w-3" />
                  </span>
                )}
              </div>
              <p className="mt-1 text-[11px] leading-snug text-slate-500">{tpl.description}</p>
            </button>
          );
        })}
      </div>

      {customTemplates.length > 0 && (
        <div className="space-y-2 pt-2 border-t border-slate-200">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
            <Upload className="h-3.5 w-3.5 text-blue-600" />
            <span>Your Uploaded Templates ({customTemplates.length})</span>
          </div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2" role="radiogroup" aria-label="Uploaded custom templates">
            {customTemplates.map((tpl) => {
              const selected = value === tpl.template_key;
              return (
                <button
                  key={tpl.id}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => onChange(tpl.template_key)}
                  className={cn(
                    "relative rounded-xl border p-3 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500",
                    selected
                      ? "border-blue-600 bg-blue-50/70 ring-1 ring-blue-600"
                      : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="flex items-center gap-2 text-xs font-semibold text-slate-900 truncate">
                      <span
                        className="h-2.5 w-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: tpl.accent_color }}
                      />
                      <span className="truncate">{tpl.name}</span>
                    </span>
                    {selected && (
                      <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-blue-600 text-white">
                        <Check className="h-3 w-3" />
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-[11px] text-slate-500">
                    {tpl.source_type.toUpperCase()} · {tpl.font_family} · {tpl.header_alignment} header
                  </p>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
