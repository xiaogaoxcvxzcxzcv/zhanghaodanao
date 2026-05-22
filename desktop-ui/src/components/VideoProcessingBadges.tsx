import { CheckCircle2, Clock, XCircle } from "lucide-react";
import type { Article, ProcessingStatus } from "@/api/types";

const STATUS_LABELS: Record<string, string> = {
  pending: "等待",
  running: "处理中",
  done: "完成",
  failed: "失败",
  skipped: "跳过",
  low_quality: "低质",
};

function tone(status?: ProcessingStatus) {
  if (status === "done") return "bg-green-50 text-green-700";
  if (status === "failed") return "bg-red-50 text-red-700";
  if (status === "running") return "bg-blue-50 text-blue-700";
  if (status === "low_quality") return "bg-amber-50 text-amber-700";
  return "bg-gray-100 text-gray-600";
}

function icon(status?: ProcessingStatus) {
  if (status === "done") return <CheckCircle2 size={12} />;
  if (status === "failed") return <XCircle size={12} />;
  return <Clock size={12} />;
}

export function VideoProcessingBadges({ article }: { article: Article }) {
  const items: Array<[string, ProcessingStatus | undefined]> = [
    ["下载", article.download_status],
    ["转写", article.transcript_status],
    ["评论", article.comment_status],
    ["拆解", article.is_extracted ? "done" : "pending"],
  ];

  return (
    <div className="flex flex-wrap gap-1.5">
      {items.map(([label, status]) => (
        <span key={label} className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs ${tone(status)}`}>
          {icon(status)}
          {label} {STATUS_LABELS[status || "pending"] || status || "等待"}
        </span>
      ))}
    </div>
  );
}
