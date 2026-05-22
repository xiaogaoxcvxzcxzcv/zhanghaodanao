/**
 * 筛选栏组件
 *
 * 全部按钮选中态用 bg-blue-600 text-white（设计稿如此）
 * 其他筛选按钮用 bg-gray-100 text-gray-600
 */
interface FilterBarProps {
  value: string;
  onChange: (value: string) => void;
}

const STATUS_OPTIONS = [
  { value: "all", label: "全部" },
  { value: "qualified", label: "合格" },
  { value: "filtered", label: "已筛除" },
  { value: "burst", label: "🔥 爆款" },
  { value: "extracted", label: "✅ 已拆解" },
];

export function FilterBar({ value, onChange }: FilterBarProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {STATUS_OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          onClick={() => onChange(option.value)}
          className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
            value === option.value
              ? "bg-blue-600 text-white"
              : "bg-gray-100 text-gray-600 hover:bg-gray-200"
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
