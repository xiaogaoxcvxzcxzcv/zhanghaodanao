import { request } from "@/api/client";
import type { Article } from "@/api/types";

/** 列出博主的文章/视频列表 */
export const listArticles = (accountId: string, bloggerId: string, status = "all") =>
  request<Article[]>(`/accounts/${accountId}/bloggers/${bloggerId}/articles?status=${encodeURIComponent(status)}`);

/** 获取单篇文章/视频详情 */
export const getArticle = (accountId: string, articleId: string) =>
  request<Article>(`/accounts/${accountId}/articles/${articleId}`);

/** 更新文章筛选状态 */
export const updateArticleFilter = (accountId: string, articleId: string, isFiltered: boolean, reason = "") =>
  request<Article>(`/accounts/${accountId}/articles/${articleId}/filter`, {
    method: "PUT",
    body: JSON.stringify({ is_filtered: isFiltered, reason }),
  });

/** 批量筛选文章：按点赞数等规则筛选 */
export const batchFilterArticles = (
  accountId: string,
  bloggerId: string,
  rules: Array<{ field: string; operator: string; value: number }>,
) =>
  request<{
    filtered_count: number;
    qualified_count: number;
    total: number;
  }>(`/accounts/${accountId}/bloggers/${bloggerId}/articles/filter`, {
    method: "POST",
    body: JSON.stringify({ rules }),
  });
