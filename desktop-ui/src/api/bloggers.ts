import { request } from "@/api/client";
import type { Blogger, CollectionRun, TaskProgress } from "@/api/types";

export interface CollectBloggerInput {
  url: string;
  name?: string;
  min_likes?: number;
  burst_likes?: number;
}

export interface CollectRealBloggerInput {
  url: string;
  max_items?: number;
  auto_skillpack?: boolean;
}

/** 开始采集博主：异步执行采集→筛选→拆解→词共现分析 */
export const collectBlogger = (accountId: string, payload: CollectBloggerInput) =>
  request<TaskProgress>(`/accounts/${accountId}/bloggers/collect`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const collectRealBlogger = (accountId: string, payload: CollectRealBloggerInput) =>
  request<CollectionRun>(`/accounts/${accountId}/bloggers/collect-real`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

/** 列出所有博主 */
export const listBloggers = (accountId: string) =>
  request<Blogger[]>(`/accounts/${accountId}/bloggers`);

/** 获取博主详情 */
export const getBlogger = (accountId: string, bloggerId: string) =>
  request<Blogger>(`/accounts/${accountId}/bloggers/${bloggerId}`);

/** 更新博主信息 */
export const updateBlogger = (accountId: string, bloggerId: string, payload: Partial<Blogger>) =>
  request<Blogger>(`/accounts/${accountId}/bloggers/${bloggerId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });

/** 删除博主及其关联数据 */
export const deleteBlogger = (accountId: string, bloggerId: string) =>
  request<{ success: boolean }>(`/accounts/${accountId}/bloggers/${bloggerId}`, {
    method: "DELETE",
  });

/** 重新采集博主：基于已有博主信息重新采集 */
export const recollectBlogger = (accountId: string, bloggerId: string) =>
  request<TaskProgress>(`/accounts/${accountId}/bloggers/${bloggerId}/recollect`, {
    method: "POST",
  });
