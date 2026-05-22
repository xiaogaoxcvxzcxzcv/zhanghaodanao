/**
 * 监控任务 API（P1 占位）
 *
 * 未来实现：定时复采博主、定时重新拆解、技能包自动更新等
 */
import { get, post, del } from "@/api/client";

export interface MonitorTask {
  id: string;
  account_id: string;
  blogger_id: string;
  task_type: string;
  cron_expr: string;
  enabled: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
  created_at: string;
  updated_at: string;
}

export const listMonitors = (accountId: string) =>
  get<MonitorTask[]>(`/accounts/${accountId}/monitors`);

export const createMonitor = (accountId: string, data: Record<string, unknown>) =>
  post<MonitorTask>(`/accounts/${accountId}/monitors`, data);

export const deleteMonitor = (accountId: string, monitorId: string) =>
  del<{ deleted: boolean }>(`/accounts/${accountId}/monitors/${monitorId}`);
