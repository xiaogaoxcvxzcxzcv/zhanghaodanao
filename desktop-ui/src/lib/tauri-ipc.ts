/**
 * Tauri IPC 调用层（精简版）
 *
 * 桌面端前端通过此模块调用Rust后端命令，不走HTTP
 * 仅保留4个核心IPC：auth_verify / heartbeat / check_membership / get_membership_status
 *
 * ⚠️ 参数命名规则：
 * - Tauri 2 的 invoke 会把结构体字段名按 snake_case 传递
 * - 前端 JS 用 camelCase，Tauri 自动转换 camelCase ↔ snake_case
 * - 所以前端传 camelCase，Rust 接收 snake_case，自动映射
 */

// ====== 类型定义 ======

export interface AuthStatus {
  authorized: boolean;
  reason?: string;
  features?: string[];
  expiresAt?: string;
  plan?: string;
  planName?: string;
  email?: string;
  deviceBound?: boolean;
  maxDevices?: number;
  boundDevices?: number;
}

export interface HeartbeatResponse {
  valid: boolean;
  frozen: boolean;
  expired: boolean;
  features?: string[];
}

export interface DeviceFingerprint {
  machineId: string;
  cpuId: string;
  diskSerial: string;
  macAddress: string;
  hostname: string;
  osVersion: string;
}

// ====== IPC 调用封装 ======

let _invoke: <T>(cmd: string, args?: Record<string, unknown>) => Promise<T>;

async function ensureInvoke() {
  if (!_invoke) {
    const mod = await import("@tauri-apps/api/core");
    _invoke = mod.invoke;
  }
  return _invoke;
}

async function invoke<T>(command: string, args?: Record<string, unknown>): Promise<T> {
  const fn = await ensureInvoke();
  return fn<T>(command, args);
}

// ====== 核心 IPC（仅4个） ======

/** 启动时授权验证 */
export const authVerify = async (token: string): Promise<AuthStatus> => {
  const status = await invoke<AuthStatus>("auth_verify", { token });
  return status;
};

/** 运行时心跳校验 */
export const authHeartbeat = (): Promise<HeartbeatResponse> =>
  invoke<HeartbeatResponse>("heartbeat");

/** 检查功能权限 */
export const checkMembership = (feature: string): Promise<boolean> =>
  invoke<boolean>("check_membership", { feature });

/** 获取当前授权状态 */
export const getMembershipStatus = (): Promise<AuthStatus | null> =>
  invoke<AuthStatus | null>("get_membership_status");

// ====== 通知 ======

export const sendNotification = (title: string, body: string): Promise<void> =>
  invoke<void>("send_notification", { title, body });
