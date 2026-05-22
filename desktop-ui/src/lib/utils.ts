/**
 * 共享工具库
 */
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/** 合并 Tailwind 类名 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** 判断是否在Tauri桌面环境中运行 */
export function isTauri(): boolean {
  return !!(window as any).__TAURI_INTERNALS__;
}

/** 从localStorage读取token */
export function getToken(): string | null {
  return localStorage.getItem("gangge_token");
}

/** 保存token到localStorage */
export function setToken(token: string): void {
  localStorage.setItem("gangge_token", token);
}

/** 清除token */
export function clearToken(): void {
  localStorage.removeItem("gangge_token");
}
