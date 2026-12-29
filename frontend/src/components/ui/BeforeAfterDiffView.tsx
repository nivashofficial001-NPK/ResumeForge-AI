import { ArrowRight } from "lucide-react";
import type { BeforeAfterDiff } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

interface DiffToken {
  text: string;
  kind: "same" | "removed" | "added";
}

/** Simple LCS word-level diff so exact removed/added words pop clearly. */
function computeWordDiff(before: string, after: string): {
  beforeTokens: DiffToken[];
  afterTokens: DiffToken[];
} {
  const a = before.split(/(\s+)/).filter((t) => t.length > 0);
  const b = after.split(/(\s+)/).filter((t) => t.length > 0);

  // Guard against very long snippets to keep rendering instant
  if (a.length * b.length > 12000) {
    return {
      beforeTokens: [{ text: before, kind: "removed" }],
      afterTokens: [{ text: after, kind: "added" }],
    };
  }

  const m = a.length;
  const n = b.length;
  const dp: number[][] = Array.from({ length: m + 1 }, () => new Array<number>(n + 1).fill(0));

  for (let i = m - 1; i >= 0; i--) {
    for (let j = n - 1; j >= 0; j--) {
      if (a[i].toLowerCase() === b[j].toLowerCase()) {
        dp[i][j] = dp[i + 1][j + 1] + 1;
      } else {
        dp[i][j] = Math.max(dp[i + 1][j], dp[i][j + 1]);
      }
    }
  }

  const beforeTokens: DiffToken[] = [];
  const afterTokens: DiffToken[] = [];
  let i = 0;
  let j = 0;

  while (i < m && j < n) {
    if (a[i].toLowerCase() === b[j].toLowerCase()) {
      beforeTokens.push({ text: a[i], kind: "same" });
      afterTokens.push({ text: b[j], kind: "same" });
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      beforeTokens.push({ text: a[i], kind: "removed" });
      i++;
    } else {
      afterTokens.push({ text: b[j], kind: "added" });
      j++;
    }
  }
  while (i < m) {
    beforeTokens.push({ text: a[i], kind: "removed" });
    i++;
  }
  while (j < n) {
    afterTokens.push({ text: b[j], kind: "added" });
    j++;
  }

  return { beforeTokens, afterTokens };
}

export function BeforeAfterDiffView({ diffs }: { diffs: BeforeAfterDiff[] }) {
  if (!diffs || diffs.length === 0) return null;

  return (
    <Card className="border-slate-200" data-testid="before-after-diff-view">
      <CardHeader className="pb-3">
        <CardTitle className="text-base text-navy-900">
          What Gemini Changed (Before &amp; After Highlights)
        </CardTitle>
        <CardDescription>
          <span className="inline-block rounded bg-rose-100 px-1.5 py-0.5 text-[11px] font-medium text-rose-800 mr-2">
            Removed / Weak text
          </span>
          <span className="inline-block rounded bg-emerald-100 px-1.5 py-0.5 text-[11px] font-medium text-emerald-800">
            Added / Improved text
          </span>
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {diffs.map((item, idx) => {
          const isPlaceholderBefore = item.before.trim().startsWith("(") && item.before.trim().endsWith(")");
          const { beforeTokens, afterTokens } = isPlaceholderBefore
            ? {
                beforeTokens: [{ text: item.before, kind: "same" as const }],
                afterTokens: [{ text: item.after, kind: "added" as const }],
              }
            : computeWordDiff(item.before, item.after);

          return (
            <div
              key={`${item.section}-${idx}`}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Badge variant="default">{item.section}</Badge>
                <span className="text-xs text-slate-600">{item.reason}</span>
              </div>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-11 items-stretch">
                {/* BEFORE */}
                <div className="md:col-span-5 rounded-lg border border-rose-200 bg-rose-50/70 p-3">
                  <div className="mb-1.5 text-[10px] font-bold uppercase tracking-wider text-rose-700">
                    Before (Original)
                  </div>
                  <p className="text-xs leading-relaxed whitespace-pre-wrap text-slate-700">
                    {beforeTokens.map((tok, tIdx) =>
                      tok.kind === "removed" && tok.text.trim() ? (
                        <mark
                          key={tIdx}
                          className="rounded bg-rose-200/90 px-0.5 text-rose-950 line-through"
                        >
                          {tok.text}
                        </mark>
                      ) : (
                        <span key={tIdx}>{tok.text}</span>
                      )
                    )}
                  </p>
                </div>

                {/* ARROW */}
                <div className="hidden md:flex md:col-span-1 items-center justify-center text-slate-400">
                  <ArrowRight className="h-4 w-4" />
                </div>

                {/* AFTER */}
                <div className="md:col-span-5 rounded-lg border border-emerald-200 bg-emerald-50/70 p-3">
                  <div className="mb-1.5 text-[10px] font-bold uppercase tracking-wider text-emerald-700">
                    After (Gemini Fixed)
                  </div>
                  <p className="text-xs leading-relaxed whitespace-pre-wrap text-slate-800">
                    {afterTokens.map((tok, tIdx) =>
                      tok.kind === "added" && tok.text.trim() ? (
                        <mark
                          key={tIdx}
                          className="rounded bg-emerald-200/90 px-0.5 font-medium text-emerald-950"
                        >
                          {tok.text}
                        </mark>
                      ) : (
                        <span key={tIdx}>{tok.text}</span>
                      )
                    )}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
