/**
 * AI 员工卡片组件
 *
 * 左侧紫色边框标识，显示博主头像(渐变圆+首字)、名称、粉丝数、视频数、技能包状态、碎片数
 * 底部emoji统计行 + 蓝色描边"进入"按钮
 */
import type { Blogger } from "@/api/types";

interface BloggerCardProps {
  blogger: Blogger;
  selected?: boolean;
  onClick?: () => void;
  onDelete?: () => void;
  onGenerateSkillPack?: () => void;
}

/** 根据名字生成固定的渐变色系 */
function getAvatarGradient(name: string): string {
  const gradients = [
    "from-orange-400 to-red-500",
    "from-blue-400 to-indigo-500",
    "from-yellow-400 to-orange-500",
    "from-green-400 to-emerald-500",
    "from-pink-400 to-rose-500",
    "from-cyan-400 to-teal-500",
    "from-violet-400 to-purple-500",
  ];
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  const index = Math.abs(hash) % gradients.length;
  return gradients[index];
}

/** 取名字首字 */
function getInitial(name: string): string {
  return name.charAt(0) || "?";
}

export function BloggerCard({ blogger, onClick, onDelete, onGenerateSkillPack }: BloggerCardProps) {
  const hasSkillPack = blogger.skillpack_count > 0;
  const gradient = getAvatarGradient(blogger.name);
  const initial = getInitial(blogger.name);

  return (
    <div
      onClick={onClick}
      className={`w-full cursor-pointer rounded-xl border border-gray-200 bg-white p-5 shadow-sm transition hover:shadow-md border-l-4 ${
        hasSkillPack ? "border-l-purple-600" : "border-l-amber-400"
      }`}
    >
      <div className="flex items-center gap-3 mb-3">
        {/* 头像：渐变圆 + 首字 */}
        {blogger.avatar_url ? (
          <img
            src={blogger.avatar_url}
            alt={blogger.name}
            className="h-12 w-12 shrink-0 rounded-full object-cover"
          />
        ) : (
          <div
            className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-gradient-to-br ${gradient} text-base font-bold text-white`}
          >
            {initial}
          </div>
        )}

        {/* 名称 + 粉丝/视频 */}
        <div className="flex-1 min-w-0">
          <h3 className="truncate text-base font-semibold text-gray-900">{blogger.name}</h3>
          <div className="flex items-center gap-2 mt-1">
            <span className="text-sm text-gray-500">粉丝 {formatNumber(blogger.follower_count)}</span>
            <span className="text-gray-300">·</span>
            <span className="text-sm text-gray-500">视频 {blogger.video_count}</span>
          </div>
        </div>

        {/* 右上角状态pill */}
        {hasSkillPack ? (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-green-50 text-green-600 text-xs font-medium rounded-full">
            ✅ 已上岗
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-amber-50 text-amber-600 text-xs font-medium rounded-full">
            ⏳ 待培训
          </span>
        )}
      </div>

      {/* 底部统计行 + 进入/生成技能包按钮 */}
      <div className="flex items-center justify-between mt-4 pt-3 border-t border-gray-100">
        <div className="flex items-center gap-4">
          <span className="text-sm text-gray-500">
            🧩 碎片 <span className="font-semibold text-gray-700">{blogger.fragment_count}</span>
          </span>
          <span className="text-sm text-gray-500">
            📦 技能包 <span className="font-semibold text-gray-700">{blogger.skillpack_count}</span>
          </span>
        </div>
        {hasSkillPack ? (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onClick?.();
            }}
            className="px-4 py-1.5 text-sm font-medium text-blue-600 border border-blue-600 rounded-lg hover:bg-blue-50 transition-colors"
          >
            进入
          </button>
        ) : (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onGenerateSkillPack?.();
            }}
            className="px-4 py-1.5 text-sm font-medium text-purple-600 border border-purple-600 rounded-lg hover:bg-purple-50 transition-colors"
          >
            生成技能包
          </button>
        )}
      </div>

      {/* 删除按钮（如果有） */}
      {onDelete && (
        <div className="mt-2 flex justify-end">
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
            className="text-xs text-gray-400 hover:text-red-600 transition-colors"
          >
            删除
          </button>
        </div>
      )}
    </div>
  );
}

function formatNumber(value: number) {
  if (value >= 10000) return `${(value / 10000).toFixed(1)}万`;
  if (value >= 1000) return `${(value / 1000).toFixed(1)}k`;
  return String(value);
}
