/**
 * 搜索栏组件
 *
 * 输入框 + 搜索按钮 + 快捷标签
 */
import { FormEvent, useState } from "react";
import { Search } from "lucide-react";

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  onSearch: (query: string) => void;
  placeholder?: string;
  quickTags?: string[];
}

export function SearchBar({
  value,
  onChange,
  onSearch,
  placeholder = "搜索碎片、关键词、痛点...",
  quickTags = [],
}: SearchBarProps) {
  const [internalValue, setInternalValue] = useState(value);

  const handleChange = (newValue: string) => {
    setInternalValue(newValue);
    onChange(newValue);
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onSearch(internalValue);
  };

  const handleQuickTag = (tag: string) => {
    setInternalValue(tag);
    onChange(tag);
    onSearch(tag);
  };

  return (
    <div>
      <form onSubmit={handleSubmit} className="flex gap-2">
        <div className="flex flex-1 items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-2 shadow-sm">
          <Search size={18} className="text-gray-400" />
          <input
            value={internalValue}
            onChange={(e) => handleChange(e.target.value)}
            className="w-full border-0 text-sm outline-none"
            placeholder={placeholder}
          />
        </div>
        <button
          type="submit"
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700"
        >
          搜索
        </button>
      </form>
      {quickTags.length > 0 && (
        <div className="mt-2 flex gap-2">
          {quickTags.map((tag) => (
            <button
              key={tag}
              type="button"
              onClick={() => handleQuickTag(tag)}
              className="rounded-full bg-gray-100 px-3 py-1 text-xs font-medium text-gray-600 transition hover:bg-blue-50 hover:text-blue-600"
            >
              {tag}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
