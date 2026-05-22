import { request } from "@/api/client";
import type { BlindSpot, WordGraph, WordNode } from "@/api/types";

/** 获取高频词TOP N */
export const getTopWords = (accountId: string, limit = 30) =>
  request<WordNode[]>(`/accounts/${accountId}/knowledge/words?limit=${limit}`);

/** 获取词共现图谱 */
export const getCoOccurrence = (accountId: string, word?: string, limit = 80) => {
  const query = new URLSearchParams({ limit: String(limit) });
  if (word) query.set("word", word);
  return request<WordGraph>(`/accounts/${accountId}/knowledge/co-occurrence?${query}`);
};

/** 获取盲区发现 */
export const getBlindSpots = (accountId: string, limit = 6) =>
  request<BlindSpot[]>(`/accounts/${accountId}/knowledge/blind-spots?limit=${limit}`);

/** 语义搜索碎片 */
export const searchKnowledge = (
  accountId: string,
  query: string,
  topK = 20,
  fragmentType?: string,
  bloggerId?: string,
) =>
  request<unknown[]>(`/accounts/${accountId}/knowledge/search`, {
    method: "POST",
    body: JSON.stringify({ query, top_k: topK, fragment_type: fragmentType, blogger_id: bloggerId }),
  });

/** 重建词共现图谱 */
export const rebuildWordGraph = (accountId: string) =>
  request<{ success: boolean; word_count: number }>(
    `/accounts/${accountId}/knowledge/analyze`,
    { method: "POST" },
  );
