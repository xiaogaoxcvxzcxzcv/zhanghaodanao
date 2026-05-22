import type { CommentTerm } from "@/api/types";

const GROUPS: Array<{ key: CommentTerm["term_type"]; label: string }> = [
  { key: "high_freq", label: "高频词" },
  { key: "pain_point", label: "痛点词" },
  { key: "question_word", label: "高频问题" },
];

export function CommentInsights({ terms }: { terms: CommentTerm[] }) {
  if (!terms.length) return null;

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-5">
      <h2 className="text-base font-semibold text-gray-900">评论区洞察</h2>
      <div className="mt-4 grid gap-4 md:grid-cols-3">
        {GROUPS.map((group) => {
          const rows = terms.filter((term) => term.term_type === group.key).slice(0, 20);
          return (
            <div key={group.key}>
              <h3 className="text-sm font-semibold text-gray-700">{group.label}</h3>
              <div className="mt-2 flex flex-wrap gap-2">
                {rows.map((term) => (
                  <span
                    key={term.id}
                    className="rounded-md bg-gray-100 px-2 py-1 text-xs text-gray-700"
                    title={(term.examples || []).join("\n")}
                  >
                    {term.term} · {term.frequency}
                  </span>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
