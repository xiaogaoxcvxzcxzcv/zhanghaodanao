import { request } from "@/api/client";
import type { CollectionRun, CollectionRunItem, CommentTerm } from "@/api/types";

export const getCollectionRun = (accountId: string, runId: string) =>
  request<CollectionRun>(`/accounts/${accountId}/collection-runs/${runId}`);

export const listCollectionRunItems = (accountId: string, runId: string) =>
  request<CollectionRunItem[]>(`/accounts/${accountId}/collection-runs/${runId}/items`);

export const retryFailedCollectionItems = (accountId: string, runId: string) =>
  request<{ run_id: string; status: string }>(`/accounts/${accountId}/collection-runs/${runId}/retry-failed`, {
    method: "POST",
  });

export const listBloggerCommentTerms = (accountId: string, bloggerId: string) =>
  request<CommentTerm[]>(`/accounts/${accountId}/bloggers/${bloggerId}/comment-terms`);

export const listArticleCommentTerms = (accountId: string, articleId: string) =>
  request<CommentTerm[]>(`/accounts/${accountId}/articles/${articleId}/comment-terms`);
