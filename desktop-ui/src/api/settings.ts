import { get, post, put } from "@/api/client";
import type { AppSettings } from "@/api/types";

export const getSettings = () => get<AppSettings>("/settings");

export const updateSettings = (payload: Partial<AppSettings> & { deepseek_api_key?: string }) =>
  put<AppSettings>("/settings", payload);

export const testAiConnection = () => post<{ ok: boolean; sample: string }>("/settings/test-ai");
export const testAsrConnection = () => post<{ success: boolean; provider: string; model: string }>("/settings/test-asr");
