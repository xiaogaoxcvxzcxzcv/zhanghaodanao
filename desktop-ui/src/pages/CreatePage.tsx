/**
 * 创作台页面
 *
 * 左侧：AI员工选择 + 文案模板 + 主题输入 + 生成按钮
 * 中间：文案编辑区 + 字数统计 + AI评分
 * 右侧：碎片注入面板
 */
import { useCallback, useEffect, useState } from "react";
import { Copy, Loader2, Sparkles, WandSparkles } from "lucide-react";
import { toast } from "sonner";
import { getInjectFragments, getGenerateContentUrl, deflavorContent, scoreContent } from "@/api/creation";
import { listSkillPacks } from "@/api/skillpacks";
import type { Fragment, InjectedFragments, SkillPack, ContentScore } from "@/api/types";

const CONTENT_TYPES = [
  { value: "随笔", label: "随笔" },
  { value: "故事", label: "故事" },
  { value: "教程", label: "教程" },
];

const FRAGMENT_GROUP_CONFIG = [
  { key: "hooks" as const, label: "钩子", emoji: "🪝", color: "bg-purple-50 border-purple-200" },
  { key: "quotes" as const, label: "金句", emoji: "⭐", color: "bg-blue-50 border-blue-200" },
  { key: "pain_points" as const, label: "痛点", emoji: "🎯", color: "bg-red-50 border-red-200" },
];

const MOCK_HOTSPOTS = [
  { id: "h1", title: "3块钱的路边摊，吃出了米其林的感觉", blogger: "美食探店老王", likes: "2.3万" },
  { id: "h2", title: "这家店我吃了10年，老板终于告诉我秘方", blogger: "街边摊大搜罗陈哥", likes: "1.8万" },
  { id: "h3", title: "凌晨3点的早餐铺，排队的人比白天还多", blogger: "美食探店老王", likes: "9600" },
];

export function CreatePage({ accountId }: { accountId: string }) {
  // 技能包列表
  const [skillpacks, setSkillpacks] = useState<SkillPack[]>([]);
  const [selectedSkillpackId, setSelectedSkillpackId] = useState("");
  const [contentType, setContentType] = useState("随笔");
  const [topic, setTopic] = useState("");
  const [length, setLength] = useState("500");

  // 生成状态
  const [content, setContent] = useState("");
  const [generating, setGenerating] = useState(false);
  const [score, setScore] = useState<ContentScore | null>(null);

  // 碎片注入
  const [injectedFragments, setInjectedFragments] = useState<InjectedFragments | null>(null);
  const [loadingSkillpacks, setLoadingSkillpacks] = useState(true);

  // 热点灵感
  const [selectedHotspots, setSelectedHotspots] = useState<string[]>([]);

  // 加载技能包列表
  useEffect(() => {
    async function load() {
      setLoadingSkillpacks(true);
      try {
        const data = await listSkillPacks(accountId);
        setSkillpacks(data);
        if (data[0]) setSelectedSkillpackId(data[0].id);
      } catch (error) {
        toast.error(error instanceof Error ? error.message : "技能包加载失败");
      } finally {
        setLoadingSkillpacks(false);
      }
    }
    load();
  }, [accountId]);

  // SSE流式生成文案
  const handleGenerate = useCallback(async () => {
    if (!selectedSkillpackId) {
      toast.error("请先生成至少一个技能包");
      return;
    }
    if (!topic.trim()) {
      toast.error("请输入创作主题");
      return;
    }

    setGenerating(true);
    setContent("");
    setScore(null);
    setInjectedFragments(null);

    try {
      const response = await fetch(getGenerateContentUrl(accountId), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          skillpack_id: selectedSkillpackId,
          topic: topic.trim(),
          content_type: contentType,
          length,
        }),
      });

      if (!response.ok || !response.body) {
        throw new Error("生成请求失败");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let fullContent = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const jsonStr = line.slice(6);
          try {
            const event = JSON.parse(jsonStr);
            if (event.type === "content") {
              fullContent += event.chunk;
              setContent(fullContent);
            } else if (event.type === "fragment_search") {
              setInjectedFragments(event.injected_fragments);
            } else if (event.type === "error") {
              toast.error(event.message);
            }
          } catch {
            // 忽略解析错误
          }
        }
      }

      toast.success("文案已生成");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "生成失败");
    } finally {
      setGenerating(false);
    }
  }, [accountId, selectedSkillpackId, topic, contentType, length]);

  // 除AI味
  const handleDeflavor = useCallback(async () => {
    if (!content.trim()) return;
    try {
      const data = await deflavorContent(accountId, content);
      setContent(data.processed);
      toast.success(data.diff);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "除AI味失败");
    }
  }, [accountId, content]);

  // AI评分
  const handleScore = useCallback(async () => {
    if (!content.trim()) return;
    try {
      const data = await scoreContent(accountId, content, selectedSkillpackId || undefined);
      setScore(data);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "评分失败");
    }
  }, [accountId, content, selectedSkillpackId]);

  // 复制全文
  const handleCopy = useCallback(async () => {
    await navigator.clipboard.writeText(content);
    toast.success("已复制全文");
  }, [content]);

  // 加载碎片
  const loadFragments = useCallback(async () => {
    if (!topic.trim()) return;
    try {
      const data = await getInjectFragments(accountId, topic);
      setInjectedFragments(data);
    } catch {
      // 静默失败
    }
  }, [accountId, topic]);

  // 字数统计
  const charCount = content.length;

  if (loadingSkillpacks) {
    return (
      <div className="flex min-h-[680px] items-center justify-center">
        <Loader2 className="mr-2 animate-spin text-gray-400" size={20} />
        <span className="text-gray-500">加载创作台</span>
      </div>
    );
  }

  return (
    <div className="grid min-h-[680px] xl:grid-cols-[280px_1fr_280px]">
      {/* 左侧配置栏 */}
      <div className="border-b border-gray-200 p-5 xl:border-b-0 xl:border-r">
        <h2 className="mb-5 text-base font-semibold text-gray-900">创作配置</h2>

        {/* AI员工（技能包）下拉 */}
        <label className="block text-sm font-medium text-gray-700">
          AI 员工
          <select
            value={selectedSkillpackId}
            onChange={(e) => setSelectedSkillpackId(e.target.value)}
            className="mt-1.5 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-100"
          >
            <option value="">选择技能包</option>
            {skillpacks.map((sp) => (
              <option key={sp.id} value={sp.id}>
                {sp.name}
              </option>
            ))}
          </select>
        </label>

        {/* 文案模板 */}
        <label className="mt-4 block text-sm font-medium text-gray-700">
          文案模板
          <div className="mt-1.5 grid grid-cols-3 gap-2">
            {CONTENT_TYPES.map((ct) => (
              <button
                key={ct.value}
                type="button"
                onClick={() => setContentType(ct.value)}
                className={`rounded-md border px-2 py-1.5 text-sm font-medium transition ${
                  contentType === ct.value
                    ? "border-purple-300 bg-purple-50 text-purple-700"
                    : "border-gray-200 text-gray-600 hover:bg-gray-50"
                }`}
              >
                {ct.label}
              </button>
            ))}
          </div>
        </label>

        {/* 热点灵感 */}
        <div className="mt-4">
          <label className="block text-xs font-medium text-gray-500 mb-1.5">
            🔥 热点灵感 ({selectedHotspots.length}/2)
          </label>
          <p className="text-xs text-gray-400 mb-2">选择1-2个对标当天热点，AI分析爆点后融合生成</p>
          <div className="space-y-2">
            {MOCK_HOTSPOTS.map((hotspot) => {
              const isSelected = selectedHotspots.includes(hotspot.id);
              return (
                <div
                  key={hotspot.id}
                  onClick={() => {
                    if (isSelected) {
                      setSelectedHotspots((prev) => prev.filter((id) => id !== hotspot.id));
                    } else {
                      if (selectedHotspots.length >= 2) {
                        toast.error("最多选择2个热点");
                        return;
                      }
                      setSelectedHotspots((prev) => [...prev, hotspot.id]);
                    }
                  }}
                  className={`p-2.5 border rounded-lg cursor-pointer transition hover:shadow-sm ${
                    isSelected ? "border-purple-400 bg-purple-50" : "border-gray-200 bg-white"
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <input
                      type="checkbox"
                      readOnly
                      checked={isSelected}
                      className="mt-0.5 accent-purple-600"
                    />
                    <div className="flex-1">
                      <p className="text-xs font-medium text-gray-800 line-clamp-2">{hotspot.title}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-gray-400">来自：{hotspot.blogger}</span>
                        <span className="text-xs text-red-500">🔥 {hotspot.likes}赞</span>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* 主题输入 */}
        <label className="mt-4 block text-sm font-medium text-gray-700">
          主题
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            className="mt-1.5 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-100"
            placeholder={
              selectedHotspots.length > 0
                ? `已选择${selectedHotspots.length}个热点灵感，AI将分析爆点并融合主题`
                : "例如：普通人如何对抗内容焦虑"
            }
          />
        </label>

        {/* 字数 */}
        <label className="mt-4 block text-sm font-medium text-gray-700">
          目标字数
          <input
            value={length}
            onChange={(e) => setLength(e.target.value)}
            className="mt-1.5 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-purple-500 focus:ring-2 focus:ring-purple-100"
            placeholder="500"
          />
        </label>

        {/* 生成按钮 */}
        <button
          type="button"
          onClick={handleGenerate}
          disabled={generating}
          className="mt-5 flex w-full items-center justify-center gap-2 rounded-md bg-gradient-to-r from-purple-600 to-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:from-purple-700 hover:to-blue-700 disabled:opacity-60"
        >
          {generating ? <Loader2 className="animate-spin" size={16} /> : <WandSparkles size={16} />}
          {generating ? "生成中..." : "AI 生成文案"}
        </button>

        {/* 操作按钮 */}
        <div className="mt-4 space-y-2">
          <button
            type="button"
            onClick={handleDeflavor}
            disabled={!content.trim()}
            className="flex w-full items-center justify-center gap-2 rounded-md border border-gray-200 px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:opacity-40"
          >
            <Sparkles size={15} />
            除 AI 味
          </button>
          <button
            type="button"
            onClick={handleCopy}
            disabled={!content.trim()}
            className="flex w-full items-center justify-center gap-2 rounded-md bg-gray-900 px-3 py-2 text-sm font-medium text-white transition hover:bg-blue-600 disabled:opacity-40"
          >
            <Copy size={15} />
            复制全文
          </button>
        </div>
      </div>

      {/* 中间编辑区 */}
      <div className="border-b border-gray-200 p-5 xl:border-b-0 xl:border-r">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-semibold text-gray-900">文案编辑</h2>
          <button
            type="button"
            onClick={handleScore}
            disabled={!content.trim()}
            className="rounded-md border border-gray-200 px-3 py-1.5 text-xs font-medium text-gray-700 transition hover:bg-gray-50 disabled:opacity-40"
          >
            AI 评分
          </button>
        </div>

        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          className="min-h-[500px] w-full resize-none rounded-lg border border-gray-200 p-4 text-sm leading-7 outline-none focus:border-purple-300 focus:ring-2 focus:ring-purple-100"
          placeholder="AI 生成内容会显示在这里...&#10;&#10;选择技能包 → 输入主题 → 点击「AI 生成文案」"
        />

        {/* 底部：字数统计 + AI评分 */}
        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-gray-500">{charCount} 字</span>
          {score ? (
            <div className="flex items-center gap-3">
              <span className="text-sm font-semibold text-green-600">评分 {score.score}/100</span>
              {score.dimensions && (
                <div className="flex gap-2">
                  {Object.entries(score.dimensions).map(([key, val]) => (
                    <span key={key} className="text-xs text-gray-500">
                      {key}: {val as number}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ) : null}
        </div>
      </div>

      {/* 右侧碎片注入面板 */}
      <div className="p-5">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold text-gray-900">注入碎片</h2>
          <button
            type="button"
            onClick={loadFragments}
            disabled={!topic.trim()}
            className="rounded-md bg-gray-100 px-2 py-1 text-xs font-medium text-gray-600 transition hover:bg-gray-200 disabled:opacity-40"
          >
            刷新
          </button>
        </div>

        {!injectedFragments ? (
          <div className="rounded-lg bg-gray-50 p-6 text-center">
            <p className="text-sm text-gray-500">生成文案后，这里会显示自动注入的碎片</p>
            <p className="mt-1 text-xs text-gray-400">也可以输入主题后点击「刷新」手动加载</p>
          </div>
        ) : (
          <div className="space-y-4">
            {FRAGMENT_GROUP_CONFIG.map((group) => {
              const fragments = injectedFragments[group.key] || [];
              return (
                <div key={group.key}>
                  <h3 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-gray-800">
                    <span>{group.emoji}</span>
                    {group.label}
                    <span className="ml-auto rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-500">
                      {fragments.length}
                    </span>
                  </h3>
                  {fragments.length === 0 ? (
                    <p className="rounded-md bg-gray-50 p-2.5 text-xs text-gray-400">暂无匹配</p>
                  ) : (
                    <div className="space-y-2">
                      {fragments.map((frag: Fragment) => (
                        <button
                          key={frag.id}
                          type="button"
                          onClick={() => {
                            setContent((prev) => prev + "\n" + frag.content);
                            toast.success("已注入碎片");
                          }}
                          className={`w-full rounded-md border p-2.5 text-left text-xs leading-5 transition hover:shadow-sm ${group.color}`}
                        >
                          {frag.content}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
