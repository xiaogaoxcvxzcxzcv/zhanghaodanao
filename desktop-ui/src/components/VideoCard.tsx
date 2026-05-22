/**
 * 视频卡片组件
 *
 * 显示视频标题、互动数据、状态标签（已拆解/被过滤/爆款）
 * 被过滤的视频：opacity-50 line-through
 */
import { CheckCircle2, Flame, MessageSquare, ThumbsUp } from "lucide-react";
import type { Article } from "@/api/types";
import { VideoProcessingBadges } from "@/components/VideoProcessingBadges";

interface VideoCardProps {
  article: Article;
  onToggleFilter?: () => void;
}

export function VideoCard({ article, onToggleFilter }: VideoCardProps) {
  const isFiltered = article.is_filtered;
  const isBurst = article.is_burst;
  const isExtracted = article.is_extracted;

  return (
    <article
      className={`rounded-lg border p-4 transition ${
        isFiltered ? "border-gray-200 bg-gray-50 opacity-50" : "border-gray-200 bg-white hover:shadow-sm"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h3 className={`font-semibold text-gray-900 ${isFiltered ? "line-through" : ""}`}>
            {article.title}
          </h3>
          <p className="mt-2 line-clamp-2 text-sm leading-6 text-gray-500">{article.content}</p>
        </div>
        {onToggleFilter && (
          <button
            type="button"
            onClick={onToggleFilter}
            className="shrink-0 rounded-md border border-gray-200 px-2.5 py-1.5 text-xs font-medium text-gray-700 transition hover:bg-gray-50"
          >
            {isFiltered ? "恢复" : "筛除"}
          </button>
        )}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
        {/* 互动数据 */}
        <span className="inline-flex items-center gap-1 rounded bg-gray-100 px-2 py-0.5 font-medium text-gray-600">
          <ThumbsUp size={12} />
          {formatNumber(article.like_count)}
        </span>
        <span className="inline-flex items-center gap-1 rounded bg-gray-100 px-2 py-0.5 font-medium text-gray-600">
          <MessageSquare size={12} />
          {formatNumber(article.comment_count)}
        </span>
        <span className="rounded bg-gray-100 px-2 py-0.5 font-medium text-gray-600">
          藏 {formatNumber(article.favorite_count)}
        </span>

        {/* 状态标签 */}
        {isBurst && (
          <span className="inline-flex items-center gap-1 rounded bg-red-100 px-2 py-0.5 font-medium text-red-700">
            <Flame size={13} />
            爆款
          </span>
        )}
        {isExtracted && (
          <span className="inline-flex items-center gap-1 rounded bg-green-100 px-2 py-0.5 font-medium text-green-700">
            <CheckCircle2 size={13} />
            已拆解
          </span>
        )}
        {isFiltered && !isBurst && (
          <span className="rounded bg-gray-200 px-2 py-0.5 font-medium text-gray-500 line-through">
            已筛除
          </span>
        )}
        {article.filter_reason && (
          <span className="text-amber-600">{article.filter_reason}</span>
        )}
      </div>
      <div className="mt-3">
        <VideoProcessingBadges article={article} />
      </div>
    </article>
  );
}

function formatNumber(value: number) {
  if (value >= 10000) return `${(value / 10000).toFixed(1)}万`;
  if (value >= 1000) return `${(value / 1000).toFixed(1)}k`;
  return String(value);
}
