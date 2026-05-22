import { ArrowRight, MoreHorizontal, Trash2 } from "lucide-react";
import type { UserAccount } from "@/api/types";

interface AccountCardProps {
  account: UserAccount;
  onEnter: (account: UserAccount) => void;
  onDelete: (account: UserAccount) => void;
}

/** 平台图标：彩色渐变方块 + 平台首字，对齐设计稿 */
const platformMeta: Record<string, { label: string; gradient: string; char: string }> = {
  douyin: {
    label: "抖音",
    gradient: "bg-gradient-to-br from-pink-500 to-red-500",
    char: "抖",
  },
  wechat: {
    label: "公众号",
    gradient: "bg-gradient-to-br from-green-500 to-teal-500",
    char: "公",
  },
};

export function AccountCard({ account, onEnter, onDelete }: AccountCardProps) {
  const meta = platformMeta[account.platform] ?? platformMeta.douyin;

  return (
    <article className="group relative rounded-xl border border-gray-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      {/* 右上角操作按钮：hover 时显示 */}
      <div className="absolute right-4 top-4">
        <button
          type="button"
          aria-label="删除账号"
          title="删除账号"
          onClick={() => onDelete(account)}
          className="flex h-8 w-8 items-center justify-center rounded p-1 text-gray-400 opacity-0 transition hover:bg-red-50 hover:text-red-600 group-hover:opacity-100"
        >
          <Trash2 size={16} />
        </button>
        <button
          type="button"
          aria-label="更多操作"
          title="更多操作"
          className="flex h-8 w-8 items-center justify-center rounded p-1 text-gray-400 opacity-0 transition hover:bg-gray-100 hover:text-gray-700 group-hover:opacity-100"
        >
          <MoreHorizontal size={16} />
        </button>
      </div>

      {/* 第一行：平台图标 + 名称 */}
      <div className="mb-4 flex items-center gap-3">
        <div
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-lg font-bold text-white ${meta.gradient}`}
        >
          {meta.char}
        </div>
        <div className="min-w-0">
          <h3 className="truncate text-base font-semibold text-gray-900">{account.name}</h3>
          {/* 第二行：平台标签 pill */}
          <span className="mt-0.5 inline-block rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-600">
            {meta.label}
          </span>
        </div>
      </div>

      {/* 第三行：账号描述 */}
      <p className="mb-4 line-clamp-2 min-h-10 text-sm leading-5 text-gray-500">
        {account.description || "这个账号还没有备注。"}
      </p>

      {/* 第四行：统计数据（emoji + 行内，对齐设计稿） */}
      <div className="mb-4 flex items-center gap-4 text-sm text-gray-500">
        <span className="flex items-center gap-1">
          <span className="font-medium text-purple-600">🤖 AI员工</span>
          <span className="font-semibold text-gray-900">{account.ai_worker_count}</span>个
        </span>
        <span className="flex items-center gap-1">
          <span className="font-medium text-amber-500">🧩 碎片</span>
          <span className="font-semibold text-gray-900">{account.fragment_count}</span>条
        </span>
      </div>

      {/* 第五行：进入按钮（深色，非蓝色） */}
      <button
        type="button"
        onClick={() => onEnter(account)}
        className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-gray-900 py-2 text-sm font-medium text-white transition hover:bg-gray-800"
      >
        进入
        <ArrowRight size={16} />
      </button>
    </article>
  );
}
