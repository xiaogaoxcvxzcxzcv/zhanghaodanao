/**
 * 技能包编辑器
 *
 * 从右侧滑出的面板
 * - 文风7维度编辑区
 * - 故事核13字段编辑区
 * - 爆款标题套路列表
 * - 底部：保存+取消
 */
import { useCallback, useEffect, useState } from "react";
import { X } from "lucide-react";
import { toast } from "sonner";
import { updateSkillPack } from "@/api/skillpacks";
import type { SkillPack } from "@/api/types";

interface SkillPackEditorProps {
  accountId: string;
  skillpack: SkillPack | null;
  open: boolean;
  onClose: () => void;
  onSaved?: (skillpack: SkillPack) => void;
}

const STYLE_DIMENSIONS_KEYS = [
  { key: "language_dna", label: "语言DNA" },
  { key: "sentence_fingerprint", label: "句式指纹" },
  { key: "paragraph_skeleton", label: "段落骨架" },
  { key: "emotion_engine", label: "情感引擎" },
  { key: "opening_code", label: "开篇密码" },
  { key: "closing_signature", label: "收尾签名" },
  { key: "argument_arsenal", label: "论证武器库" },
];

const STORY_CORE_KEYS = [
  { key: "core_conflict", label: "核心冲突" },
  { key: "character_archetype", label: "人物原型" },
  { key: "emotion_arc", label: "情感弧线" },
  { key: "key_turning_point", label: "关键转折" },
  { key: "value_output", label: "价值观输出" },
  { key: "resonance_anchor", label: "共鸣锚点" },
  { key: "tension_design", label: "紧张感设计" },
  { key: "emotion_escalation", label: "情感递进" },
  { key: "resolution", label: "解决方案" },
  { key: "ritual_element", label: "仪式感元素" },
  { key: "worldview", label: "世界观设定" },
  { key: "character_relation", label: "角色关系" },
  { key: "theme_extension", label: "主题延伸" },
];

export function SkillPackEditor({ accountId, skillpack, open, onClose, onSaved }: SkillPackEditorProps) {
  const [name, setName] = useState("");
  const [summary, setSummary] = useState("");
  const [styleDimensions, setStyleDimensions] = useState<Record<string, string>>({});
  const [storyCore, setStoryCore] = useState<Record<string, string>>({});
  const [titlePatterns, setTitlePatterns] = useState<string[]>([]);
  const [writingRules, setWritingRules] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  // 当skillpack变化时，填充编辑器
  useEffect(() => {
    if (!skillpack) return;
    setName(skillpack.name || "");
    setSummary(skillpack.summary || "");
    setStyleDimensions(
      (skillpack.style_dimensions as Record<string, string>) || {},
    );
    setStoryCore(
      (skillpack.story_core as Record<string, string>) || {},
    );
    setTitlePatterns(skillpack.title_patterns || []);
    setWritingRules(skillpack.writing_rules || []);
  }, [skillpack]);

  const handleSave = useCallback(async () => {
    if (!skillpack) return;
    setSaving(true);
    try {
      const updated = await updateSkillPack(accountId, skillpack.id, {
        name,
        summary,
        style_dimensions: styleDimensions,
        story_core: storyCore,
        title_patterns: titlePatterns,
        writing_rules: writingRules,
      });
      onSaved?.(updated);
      toast.success("技能包已保存");
      onClose();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "保存失败");
    } finally {
      setSaving(false);
    }
  }, [accountId, skillpack, name, summary, styleDimensions, storyCore, titlePatterns, writingRules, onSaved, onClose]);

  if (!open || !skillpack) return null;

  return (
    <div className="fixed inset-0 z-30 flex justify-end">
      {/* 遮罩 */}
      <div className="flex-1 bg-gray-900/30" onClick={onClose} />

      {/* 侧抽屉面板 */}
      <div className="w-1/2 min-w-[400px] max-w-[640px] overflow-y-auto bg-white shadow-xl">
        {/* 头部 */}
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-gray-200 bg-white px-5 py-4">
          <h2 className="text-lg font-semibold text-gray-900">编辑技能包</h2>
          <button
            type="button"
            onClick={onClose}
            className="flex h-8 w-8 items-center justify-center rounded-md text-gray-500 transition hover:bg-gray-100"
          >
            <X size={18} />
          </button>
        </div>

        <div className="p-5">
          {/* 基本信息 */}
          <label className="block text-sm font-medium text-gray-700">
            名称
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1.5 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-100"
            />
          </label>

          <label className="mt-4 block text-sm font-medium text-gray-700">
            摘要
            <textarea
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              rows={2}
              className="mt-1.5 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-100"
            />
          </label>

          {/* 文风7维度 */}
          <div className="mt-6">
            <h3 className="mb-3 text-sm font-semibold text-purple-700">文风7维度</h3>
            <div className="space-y-3">
              {STYLE_DIMENSIONS_KEYS.map(({ key, label }) => (
                <label key={key} className="block text-sm text-gray-700">
                  {label}
                  <textarea
                    value={styleDimensions[key] || ""}
                    onChange={(e) =>
                      setStyleDimensions((prev) => ({ ...prev, [key]: e.target.value }))
                    }
                    rows={2}
                    className="mt-1 w-full rounded-md border border-gray-200 px-3 py-2 text-sm outline-none focus:border-purple-400 focus:ring-1 focus:ring-purple-100"
                  />
                </label>
              ))}
            </div>
          </div>

          {/* 故事核13字段 */}
          <div className="mt-6">
            <h3 className="mb-3 text-sm font-semibold text-blue-700">故事核13字段</h3>
            <div className="space-y-3">
              {STORY_CORE_KEYS.map(({ key, label }) => (
                <label key={key} className="block text-sm text-gray-700">
                  {label}
                  <textarea
                    value={storyCore[key] || ""}
                    onChange={(e) =>
                      setStoryCore((prev) => ({ ...prev, [key]: e.target.value }))
                    }
                    rows={2}
                    className="mt-1 w-full rounded-md border border-gray-200 px-3 py-2 text-sm outline-none focus:border-blue-400 focus:ring-1 focus:ring-blue-100"
                  />
                </label>
              ))}
            </div>
          </div>

          {/* 爆款标题套路 */}
          <div className="mt-6">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-amber-700">爆款标题套路</h3>
              <button
                type="button"
                onClick={() => setTitlePatterns((prev) => [...prev, ""])}
                className="text-xs font-medium text-blue-600 hover:text-blue-700"
              >
                + 添加
              </button>
            </div>
            <div className="space-y-2">
              {titlePatterns.map((pattern, index) => (
                <div key={index} className="flex gap-2">
                  <input
                    value={pattern}
                    onChange={(e) => {
                      const newPatterns = [...titlePatterns];
                      newPatterns[index] = e.target.value;
                      setTitlePatterns(newPatterns);
                    }}
                    className="flex-1 rounded-md border border-gray-200 px-3 py-1.5 text-sm outline-none focus:border-amber-400 focus:ring-1 focus:ring-amber-100"
                    placeholder="标题模板..."
                  />
                  <button
                    type="button"
                    onClick={() => {
                      setTitlePatterns((prev) => prev.filter((_, i) => i !== index));
                    }}
                    className="text-xs text-red-500 hover:text-red-700"
                  >
                    删除
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* 创作规则 */}
          <div className="mt-6">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-green-700">创作规则</h3>
              <button
                type="button"
                onClick={() => setWritingRules((prev) => [...prev, ""])}
                className="text-xs font-medium text-blue-600 hover:text-blue-700"
              >
                + 添加
              </button>
            </div>
            <div className="space-y-2">
              {writingRules.map((rule, index) => (
                <div key={index} className="flex gap-2">
                  <input
                    value={rule}
                    onChange={(e) => {
                      const newRules = [...writingRules];
                      newRules[index] = e.target.value;
                      setWritingRules(newRules);
                    }}
                    className="flex-1 rounded-md border border-gray-200 px-3 py-1.5 text-sm outline-none focus:border-green-400 focus:ring-1 focus:ring-green-100"
                    placeholder="创作规则..."
                  />
                  <button
                    type="button"
                    onClick={() => {
                      setWritingRules((prev) => prev.filter((_, i) => i !== index));
                    }}
                    className="text-xs text-red-500 hover:text-red-700"
                  >
                    删除
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* 底部操作 */}
        <div className="sticky bottom-0 flex justify-end gap-2 border-t border-gray-200 bg-white px-5 py-4">
          <button
            type="button"
            onClick={onClose}
            className="rounded-md border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
          >
            取消
          </button>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:opacity-60"
          >
            {saving ? "保存中..." : "保存"}
          </button>
        </div>
      </div>
    </div>
  );
}
