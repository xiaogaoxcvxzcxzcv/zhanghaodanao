import { request } from "@/api/client";

export interface TaskInfo {
  task_id: string;
  kind: string;
  status: "pending" | "running" | "done" | "failed";
  stage: string;
  progress: number;
  message: string;
  result: unknown;
  error: string;
  created_at: string;
  updated_at: string;
}

/**
 * 获取任务详情
 *
 * @param accountIdOrTaskId - 账号ID（兼容双参数调用）或任务ID
 * @param taskId - 任务ID（当第一个参数是accountId时使用）
 */
export const getTask = (accountIdOrTaskId: string, taskId?: string) =>
  request<TaskInfo>(`/tasks/${taskId ?? accountIdOrTaskId}`);
