import { FormEvent, useState } from "react";
import { Loader2 } from "lucide-react";

interface RealCollectDialogProps {
  open: boolean;
  submitting: boolean;
  onClose: () => void;
  onSubmit: (payload: { url: string; max_items?: number; auto_skillpack: boolean }) => Promise<void>;
}

export function RealCollectDialog({ open, submitting, onClose, onSubmit }: RealCollectDialogProps) {
  const [url, setUrl] = useState("");
  const [maxItems, setMaxItems] = useState("");
  const [autoSkillpack, setAutoSkillpack] = useState(true);

  if (!open) return null;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    await onSubmit({
      url: url.trim(),
      max_items: maxItems ? Number(maxItems) : undefined,
      auto_skillpack: autoSkillpack,
    });
    setUrl("");
    setMaxItems("");
  }

  return (
    <div className="fixed inset-0 z-20 flex items-center justify-center bg-gray-900/35 px-4">
      <form onSubmit={handleSubmit} className="w-full max-w-lg rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">真实采集对标博主</h2>
        <label className="mt-5 block text-sm font-medium text-gray-700">
          抖音主页链接
          <input
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            placeholder="https://www.douyin.com/user/..."
          />
        </label>
        <label className="mt-4 block text-sm font-medium text-gray-700">
          最大作品数
          <input
            value={maxItems}
            onChange={(event) => setMaxItems(event.target.value)}
            className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            placeholder="留空表示尽量全量采集"
          />
        </label>
        <label className="mt-4 flex items-center gap-2 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={autoSkillpack}
            onChange={(event) => setAutoSkillpack(event.target.checked)}
          />
          采集后自动生成默认技能包
        </label>
        <div className="mt-6 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-md border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
          >
            取消
          </button>
          <button
            type="submit"
            disabled={submitting || !url.trim()}
            className="inline-flex min-w-28 items-center justify-center rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-green-700 disabled:opacity-60"
          >
            {submitting ? <Loader2 className="animate-spin" size={16} /> : "开始真实采集"}
          </button>
        </div>
      </form>
    </div>
  );
}
