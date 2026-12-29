import { useEffect, useRef, useState } from "react";
import type { CustomTemplate, ResumeData } from "@/types";
import { ModernProfessionalTemplate } from "@/components/resume/templates/ModernProfessional";
import { ClassicATSTemplate } from "@/components/resume/templates/ClassicATS";
import { MinimalCleanTemplate } from "@/components/resume/templates/MinimalClean";
import { CustomUploadedTemplate } from "@/components/resume/templates/CustomTemplate";

interface ResumePreviewProps {
  data: ResumeData;
  scale?: number;
  customTemplates?: CustomTemplate[];
}

const A4_WIDTH_PX = 794; // 210mm at 96dpi
const A4_MIN_HEIGHT_PX = 1123; // 297mm at 96dpi

export function ResumePreview({ data, scale = 0.72, customTemplates = [] }: ResumePreviewProps) {
  const sheetRef = useRef<HTMLDivElement | null>(null);
  const [sheetHeight, setSheetHeight] = useState<number>(A4_MIN_HEIGHT_PX);

  useEffect(() => {
    const el = sheetRef.current;
    if (!el) return;

    const measure = () => {
      const next = Math.max(A4_MIN_HEIGHT_PX, el.scrollHeight || A4_MIN_HEIGHT_PX);
      setSheetHeight(next);
    };

    measure();

    if (typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(measure);
      ro.observe(el);
      return () => ro.disconnect();
    }
    return undefined;
  }, [data, scale, customTemplates]);

  const renderTemplate = () => {
    if (data.template?.startsWith("custom:")) {
      const matched = customTemplates.find((t) => t.template_key === data.template);
      if (matched) {
        return <CustomUploadedTemplate key={matched.template_key} data={data} template={matched} />;
      }
    }
    switch (data.template) {
      case "classic":
        return <ClassicATSTemplate key="classic" data={data} />;
      case "minimal":
        return <MinimalCleanTemplate key="minimal" data={data} />;
      case "modern":
      default:
        return <ModernProfessionalTemplate key="modern" data={data} />;
    }
  };

  const scaledWidth = Math.round(A4_WIDTH_PX * scale);
  const scaledHeight = Math.round(sheetHeight * scale);

  return (
    <div
      className="flex justify-center overflow-x-auto rounded-xl border border-slate-200 bg-slate-100/90 p-4 sm:p-6"
      data-testid="resume-preview"
    >
      {/* Explicit scaled bounding box eliminates negative margins, clipping, and overlap */}
      <div
        className="relative shrink-0"
        style={{
          width: `${scaledWidth}px`,
          height: `${scaledHeight}px`,
        }}
      >
        <div
          ref={sheetRef}
          key={data.template}
          style={{
            width: `${A4_WIDTH_PX}px`,
            transform: `scale(${scale})`,
            transformOrigin: "top left",
          }}
        >
          {renderTemplate()}
        </div>
      </div>
    </div>
  );
}
