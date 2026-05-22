/**
 * 会员权限检查（简化版）
 *
 * 基于新的精简 IPC 层（auth_verify / check_membership / get_membership_status）
 * 不再依赖旧的 MembershipLimits / MembershipStatus 复杂类型
 */

import { checkMembership, getMembershipStatus } from "@/lib/tauri-ipc";
import type { AuthStatus } from "@/lib/tauri-ipc";

type LimitedKind = "accounts" | "bloggers" | "skills" | "collect" | "write" | "deflavor";

const FEATURE_MAP: Record<LimitedKind, string> = {
  accounts: "collect",
  bloggers: "collect",
  skills: "write",
  collect: "collect",
  write: "write",
  deflavor: "deflavor",
};

const KIND_LABELS: Record<LimitedKind, { name: string; action: string }> = {
  accounts: { name: "账号", action: "创建" },
  bloggers: { name: "博主", action: "添加" },
  skills: { name: "技能包", action: "生成" },
  collect: { name: "采集", action: "执行" },
  write: { name: "写作", action: "执行" },
  deflavor: { name: "去AI味", action: "执行" },
};

/**
 * 获取当前会员等级名称
 */
export function getMembershipTierName(authStatus: AuthStatus | null): string {
  if (!authStatus?.authorized) return "未授权";
  const plan = authStatus.plan || "";
  if (/enterprise|专业|企业/i.test(plan)) return "专业版";
  if (/pro|进阶|高级/i.test(plan)) return "进阶版";
  if (/basic|基础|标准/i.test(plan)) return "基础版";
  return plan || "已授权";
}

/**
 * 描述当前功能限制
 */
export function describeLimitedFeature(
  authStatus: AuthStatus | null,
  kind: LimitedKind,
  _currentCount: number = 0,
): string {
  const tier = getMembershipTierName(authStatus);
  const label = KIND_LABELS[kind];
  const feature = FEATURE_MAP[kind];
  const hasFeature = authStatus?.features?.includes(feature);
  if (hasFeature) {
    return `当前为${tier}，可${label.action}${label.name}。`;
  }
  return `当前为${tier}，无${label.name}${label.action}权限。`;
}

/**
 * 断言功能权限 — 返回是否可用
 */
export function assertLimitedFeature(
  authStatus: AuthStatus | null,
  kind: LimitedKind,
  _currentCount: number = 0,
): { ok: boolean; message: string } {
  const feature = FEATURE_MAP[kind];
  const hasFeature = authStatus?.features?.includes(feature);
  if (hasFeature) {
    return { ok: true, message: "" };
  }
  const tier = getMembershipTierName(authStatus);
  const label = KIND_LABELS[kind];
  return {
    ok: false,
    message: `当前为${tier}，无${label.name}${label.action}权限，请升级套餐。`,
  };
}

/**
 * 异步检查功能权限（调用 Tauri IPC）
 */
export async function checkFeaturePermission(kind: LimitedKind): Promise<boolean> {
  try {
    const feature = FEATURE_MAP[kind];
    return await checkMembership(feature);
  } catch {
    return false;
  }
}
