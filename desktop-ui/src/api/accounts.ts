/**
 * 账号 CRUD API
 */
import { request } from "@/api/client";
import type { AccountStats, CreateAccountInput, UpdateAccountInput, UserAccount } from "@/api/types";

/** 列出所有账号 */
export const listAccounts = () => request<UserAccount[]>("/accounts");

/** 获取账号详情 */
export const getAccount = (accountId: string) =>
  request<UserAccount>(`/accounts/${accountId}`);

/** 创建新账号 */
export const createAccount = (payload: CreateAccountInput) =>
  request<UserAccount>("/accounts", {
    method: "POST",
    body: JSON.stringify(payload),
  });

/** 更新账号 */
export const updateAccount = (accountId: string, payload: UpdateAccountInput) =>
  request<UserAccount>(`/accounts/${accountId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });

/** 删除账号 */
export const deleteAccount = (accountId: string) =>
  request<{ success: boolean }>(`/accounts/${accountId}`, {
    method: "DELETE",
  });

/** 获取账号统计 */
export const getAccountStats = (accountId: string) =>
  request<AccountStats>(`/accounts/${accountId}/stats`);
