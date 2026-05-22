import { API_BASE_URL } from "@/api/client";
import type { ContentScore, DeflavorResult, InjectedFragments } from "@/api/types";
import { request } from "@/api/client";

/** SSE流式生成文案的请求参数 */
export interface GenerateContentParams {
  skillpack_id: string;
  topic: string;
  content_type?: string;
  length?: string;
  model?: string;
  fragment_types?: string[];
}

/** 构建SSE流式生成文案的URL */
export const getGenerateContentUrl = (accountId: string) =>
  `${API_BASE_URL}/accounts/${accountId}/creation/generate`;

/** 除AI味 */
export const deflavorContent = (accountId: string, content: string, model?: string) =>
  request<DeflavorResult>(`/accounts/${accountId}/creation/deflavor`, {
    method: "POST",
    body: JSON.stringify({ content, model }),
  });

/** AI评分 */
export const scoreContent = (accountId: string, content: string, skillpackId?: string, model?: string) =>
  request<ContentScore>(`/accounts/${accountId}/creation/score`, {
    method: "POST",
    body: JSON.stringify({ content, skillpack_id: skillpackId, model }),
  });

/** 获取可注入碎片 */
export const getInjectFragments = (
  accountId: string,
  topic: string,
  types?: string[],
  bloggerId?: string,
) => {
  const params = new URLSearchParams();
  if (topic) params.set("topic", topic);
  if (types?.length) params.set("types", types.join(","));
  if (bloggerId) params.set("blogger_id", bloggerId);
  return request<InjectedFragments>(
    `/accounts/${accountId}/creation/inject-fragments?${params}`,
  );
};

/** 兼容旧版：简单生成文案（非流式） */
export const generateContent = (accountId: string, skillpackId: string, topic: string) =>
  request<unknown>(`/accounts/${accountId}/creation/generate`, {
    method: "POST",
    body: JSON.stringify({ skillpack_id: skillpackId, topic }),
  });
