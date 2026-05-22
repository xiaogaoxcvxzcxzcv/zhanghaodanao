import { request } from "@/api/client";
import type { Fragment, PagedResponse } from "@/api/types";

export const listFragments = (accountId: string, params?: { blogger_id?: string; fragment_type?: string }) => {
  const query = new URLSearchParams();
  if (params?.blogger_id) query.set("blogger_id", params.blogger_id);
  if (params?.fragment_type) query.set("fragment_type", params.fragment_type);
  query.set("size", "100");
  return request<PagedResponse<Fragment>>(`/accounts/${accountId}/fragments?${query}`).then((page) => page.items);
};

export const searchFragments = (accountId: string, query: string, topK = 20, fragmentType?: string) =>
  request<Fragment[]>(`/accounts/${accountId}/fragments/search`, {
    method: "POST",
    body: JSON.stringify({ query, top_k: topK, fragment_type: fragmentType }),
  });

export const getArticleFragments = (accountId: string, articleId: string) =>
  request<Fragment[]>(`/accounts/${accountId}/articles/${articleId}/fragments`);

export const hybridSearchFragments = (accountId: string, query: string, topK = 20, fragmentType?: string, bloggerId?: string) =>
  request<Fragment[]>(`/accounts/${accountId}/fragments/hybrid-search`, {
    method: "POST",
    body: JSON.stringify({ query, top_k: topK, fragment_type: fragmentType, blogger_id: bloggerId }),
  });
