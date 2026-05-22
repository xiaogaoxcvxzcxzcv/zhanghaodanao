/**
 * 碎片卡片组件
 *
 * 碎片类型标签按配色方案着色 + 内容 + 来源 + 标签
 */
import type { Fragment } from "@/api/types";

/** 碎片类型颜色映射 */
const FRAGMENT_COLORS: Record<string, string> = {
  hook: "bg-purple-100 text-purple-700",
  golden_quote: "bg-blue-100 text-blue-700",
  pain_point: "bg-red-100 text-red-700",
  associated_word: "bg-indigo-100 text-indigo-700",
  high_freq_word: "bg-green-100 text-green-700",
  emotion_trigger: "bg-amber-100 text-amber-700",
  closing_hook: "bg-pink-100 text-pink-700",
  conflict_pattern: "bg-orange-100 text-orange-700",
  viewpoint: "bg-cyan-100 text-cyan-700",
  essence_summary: "bg-yellow-100 text-yellow-700",
};

/** 碎片类型图标 */
const FRAGMENT_ICONS: Record<string, string> = {
  hook: "🎣",
  golden_quote: "💎",
  pain_point: "😣",
  associated_word: "🔗",
  high_freq_word: "📊",
  emotion_trigger: "💛",
  closing_hook: "🎯",
  conflict_pattern: "⚡",
  viewpoint: "💡",
  essence_summary: "🌟",
};

interface FragmentCardProps {
  fragment: Fragment;
  compact?: boolean;
  onClick?: () => void;
}

export function FragmentCard({ fragment, compact = false, onClick }: FragmentCardProps) {
  const colorClass = FRAGMENT_COLORS[fragment.fragment_type] ?? "bg-gray-100 text-gray-700";
  const icon = FRAGMENT_ICONS[fragment.fragment_type] ?? "";

  return (
    <article
      onClick={onClick}
      className={`rounded-lg border border-gray-200 bg-white p-3 transition ${
        onClick ? "cursor-pointer hover:shadow-sm hover:border-purple-200" : ""
      }`}
    >
      <div className="flex items-center gap-2">
        <span
          className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium ${colorClass}`}
        >
          {icon} {fragment.type_label || fragment.fragment_type}
        </span>
        {fragment.score != null && fragment.score > 0 && (
          <span className="text-xs text-gray-400">
            相关度 {(fragment.score * 100).toFixed(0)}%
          </span>
        )}
      </div>
      <p className={`mt-2 text-sm leading-6 text-gray-700 ${compact ? "line-clamp-3" : ""}`}>
        {fragment.content}
      </p>
      {!compact && fragment.source_title && (
        <p className="mt-2 truncate text-xs text-gray-400">来源：{fragment.source_title}</p>
      )}
      {fragment.tags && fragment.tags.length > 0 && !compact && (
        <div className="mt-2 flex flex-wrap gap-1">
          {fragment.tags.slice(0, 4).map((tag) => (
            <span key={tag} className="rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-500">
              {tag}
            </span>
          ))}
        </div>
      )}
    </article>
  );
}
