import { AlertCircle, CheckCircle2, Loader2, RefreshCw, X } from "lucide-react";
import type { CollectionRun, TaskProgress } from "@/api/types";

type ProgressLike = TaskProgress | CollectionRun;

interface ProgressDialogProps {
  task?: ProgressLike | null;
  open: boolean;
  onClose?: () => void;
  onCancel?: () => void;
  onRetry?: () => void;
}

const LEGACY_COLLECT_STAGES = [
  { key: "collecting", label: "采集博主信息" },
  { key: "filtering", label: "筛选视频" },
  { key: "extracting", label: "拆解碎片" },
  { key: "analyzing", label: "分析词图" },
  { key: "done", label: "完成" },
];

const REAL_COLLECT_STAGES = [
  { key: "pending", label: "创建任务" },
  { key: "profile", label: "采集博主资料" },
  { key: "videos", label: "采集作品列表" },
  { key: "download", label: "下载视频" },
  { key: "transcribe", label: "语音转文字" },
  { key: "comments", label: "采集评论区" },
  { key: "fragments", label: "拆解碎片" },
  { key: "done", label: "完成" },
];

const GENERATE_STAGES = [
  { key: "preparing", label: "准备文章数据" },
  { key: "generating", label: "生成技能包" },
  { key: "done", label: "完成" },
];

function isCollectionRun(task?: ProgressLike | null): task is CollectionRun {
  return Boolean(task && "input_url" in task);
}

function statusOf(task?: ProgressLike | null) {
  return task?.status || "pending";
}

export function ProgressDialog({ task, open, onClose, onCancel, onRetry }: ProgressDialogProps) {
  if (!open) return null;

  const status = statusOf(task);
  const isDone = status === "done";
  const isFailed = status === "failed";
  const isRunning = !isDone && !isFailed;
  const isRealCollect = isCollectionRun(task);
  const isLegacyCollect = task?.kind === "collect_blogger" || task?.kind === "recollect_blogger";
  const stages = isRealCollect ? REAL_COLLECT_STAGES : isLegacyCollect ? LEGACY_COLLECT_STAGES : GENERATE_STAGES;
  const currentStageIndex = Math.max(0, stages.findIndex((stage) => stage.key === task?.stage));
  const title = isFailed ? "任务失败" : isDone ? "任务完成" : isRealCollect || isLegacyCollect ? "采集进度" : "生成进度";
  const stats = isRealCollect ? task.stats : undefined;

  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center bg-gray-900/35 px-4">
      <div className="w-full max-w-md rounded-lg bg-white p-5 shadow-xl">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
          {(isDone || isFailed) && onClose ? (
            <button
              type="button"
              aria-label="关闭"
              title="关闭"
              onClick={onClose}
              className="flex h-8 w-8 items-center justify-center rounded-md text-gray-400 transition hover:bg-gray-100 hover:text-gray-700"
            >
              <X size={18} />
            </button>
          ) : null}
        </div>

        <div className="mt-5">
          <div className="mb-2 flex items-center justify-between gap-3 text-sm">
            <span className={`min-w-0 flex-1 truncate text-gray-600 ${isFailed ? "text-red-600" : ""}`}>
              {isFailed ? (
                <span className="inline-flex items-center gap-1">
                  <AlertCircle size={14} />
                  {task?.error || task?.message || "处理失败"}
                </span>
              ) : (
                task?.message || "处理中..."
              )}
            </span>
            <span className="font-medium text-gray-900">{task?.progress ?? 0}%</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-gray-100">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                isFailed ? "bg-red-500" : isDone ? "bg-green-500" : "bg-purple-600"
              }`}
              style={{ width: `${task?.progress ?? 0}%` }}
            />
          </div>
        </div>

        {stats ? (
          <div className="mt-4 grid grid-cols-3 gap-2 rounded-md bg-gray-50 p-3 text-xs text-gray-600">
            <span>作品 {stats.videos ?? 0}</span>
            <span>下载 {stats.downloaded ?? 0}</span>
            <span>转写 {stats.transcribed ?? 0}</span>
            <span>评论 {stats.comments ?? 0}</span>
            <span>碎片 {stats.fragments ?? 0}</span>
            <span>失败 {stats.failed_items ?? 0}</span>
          </div>
        ) : null}

        <div className="mt-5 space-y-3">
          {stages.map((stage, index) => {
            const isActive = stage.key === task?.stage;
            const isCompleted = index < currentStageIndex || isDone;
            const isPending = index > currentStageIndex && !isDone;
            return (
              <div
                key={stage.key}
                className={`flex items-center gap-3 text-sm ${
                  isPending
                    ? "text-gray-300"
                    : isFailed && isActive
                      ? "text-red-700"
                      : isActive
                        ? "text-purple-700"
                        : "text-gray-700"
                }`}
              >
                <div className="flex h-7 w-7 shrink-0 items-center justify-center">
                  {isCompleted ? (
                    <CheckCircle2 size={18} className="text-green-600" />
                  ) : isFailed && isActive ? (
                    <AlertCircle size={18} className="text-red-500" />
                  ) : isActive ? (
                    <Loader2 size={18} className="animate-spin text-purple-600" />
                  ) : (
                    <span className="h-2 w-2 rounded-full bg-gray-300" />
                  )}
                </div>
                <span className={isCompleted || isActive ? "font-medium" : ""}>{stage.label}</span>
              </div>
            );
          })}
        </div>

        <div className="mt-5 flex justify-end gap-2">
          {isRunning && onCancel ? (
            <button
              type="button"
              onClick={onCancel}
              className="rounded-md border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
            >
              取消任务
            </button>
          ) : null}
          {isFailed && onRetry ? (
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center gap-2 rounded-md bg-purple-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-purple-700"
            >
              <RefreshCw size={15} />
              重试
            </button>
          ) : null}
          {(isDone || isFailed) && onClose ? (
            <button
              type="button"
              onClick={onClose}
              className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-gray-800"
            >
              {isDone ? "完成" : "关闭"}
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
