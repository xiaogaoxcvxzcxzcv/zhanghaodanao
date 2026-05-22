import { request } from "@/api/client";
import type { SkillPack } from "@/api/types";

/** 获取账号下所有技能包 */
export const listSkillPacks = (accountId: string) =>
  request<SkillPack[]>(`/accounts/${accountId}/skillpacks`);

/** 获取博主的技能包列表 */
export const listBloggerSkillPacks = (accountId: string, bloggerId: string) =>
  request<SkillPack[]>(`/accounts/${accountId}/bloggers/${bloggerId}/skillpacks`);

/** 生成技能包（异步后台任务） */
export const generateSkillPack = (
  accountId: string,
  bloggerId: string,
  templateType = "deep",
  model?: string,
) =>
  request<{ task_id: string; kind: string; status: string; message: string }>(
    `/accounts/${accountId}/bloggers/${bloggerId}/skillpacks/generate`,
    {
      method: "POST",
      body: JSON.stringify({ template_type: templateType, model }),
    },
  );

/** 获取单个技能包详情 */
export const getSkillPack = (accountId: string, skillpackId: string) =>
  request<SkillPack>(`/accounts/${accountId}/skillpacks/${skillpackId}`);

/** 更新技能包 */
export const updateSkillPack = (
  accountId: string,
  skillpackId: string,
  payload: Partial<SkillPack> & {
    style_dimensions?: Record<string, unknown>;
    story_core?: Record<string, unknown>;
    writing_rules?: string[];
    title_patterns?: string[];
  },
) =>
  request<SkillPack>(`/accounts/${accountId}/skillpacks/${skillpackId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });

/** 删除技能包 */
export const deleteSkillPack = (accountId: string, skillpackId: string) =>
  request<{ success: boolean }>(`/accounts/${accountId}/skillpacks/${skillpackId}`, {
    method: "DELETE",
  });
