/**
 * 智慧大脑页面
 *
 * 包含：搜索栏、词共现图谱、高频词列表、盲区发现、碎片搜索结果
 */
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { BrainCircuit, Loader2, Search, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { listFragments, searchFragments } from "@/api/fragments";
import { getBlindSpots, getCoOccurrence, getTopWords } from "@/api/knowledge";
import type { BlindSpot, Fragment, WordGraph, WordNode } from "@/api/types";
import { WordGraph as WordGraphComponent } from "@/components/WordGraph";

const QUICK_TAGS = ["焦虑", "成长", "赚钱", "自律"];

export function BrainPage({ accountId }: { accountId: string }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Fragment[]>([]);
  const [words, setWords] = useState<WordNode[]>([]);
  const [graph, setGraph] = useState<WordGraph>({ nodes: [], edges: [] });
  const [blindSpots, setBlindSpots] = useState<BlindSpot[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedWord, setSelectedWord] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [wordData, graphData, blindData, fragmentData] = await Promise.all([
        getTopWords(accountId, 50),
        getCoOccurrence(accountId),
        getBlindSpots(accountId),
        listFragments(accountId),
      ]);
      setWords(wordData);
      setGraph(graphData);
      setBlindSpots(blindData);
      setResults(fragmentData.slice(0, 20));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "智慧大脑加载失败");
    } finally {
      setLoading(false);
    }
  }, [accountId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSearch = useCallback(
    async (event?: FormEvent) => {
      event?.preventDefault();
      try {
        const [fragmentData, graphData] = await Promise.all([
          searchFragments(accountId, query, 30),
          getCoOccurrence(accountId, query || undefined),
        ]);
        setResults(fragmentData);
        setGraph(graphData);
      } catch (error) {
        toast.error(error instanceof Error ? error.message : "搜索失败");
      }
    },
    [accountId, query],
  );

  const handleWordClick = useCallback(
    (word: string) => {
      setQuery(word);
      setSelectedWord(word);
      Promise.all([
        searchFragments(accountId, word, 20),
        getCoOccurrence(accountId, word),
      ]).then(([fragmentData, graphData]) => {
        setResults(fragmentData);
        setGraph(graphData);
      });
    },
    [accountId],
  );

  const handleQuickTag = useCallback(
    (tag: string) => {
      setQuery(tag);
      handleSearch();
    },
    [query, handleSearch],
  );

  // 高频词TOP10（用于右侧条形图）
  const top10Words = useMemo(() => words.slice(0, 10), [words]);
  const maxFreq = useMemo(() => Math.max(...top10Words.map((w) => w.frequency), 1), [top10Words]);

  if (loading) {
    return (
      <div className="flex min-h-[680px] items-center justify-center">
        <Loader2 className="mr-2 animate-spin text-gray-400" size={20} />
        <span className="text-gray-500">加载智慧大脑</span>
      </div>
    );
  }

  return (
    <div className="min-h-[680px]">
      {/* 搜索栏 + 快捷标签 */}
      <div className="border-b border-gray-200 px-5 py-4">
        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="flex flex-1 items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-2 shadow-sm">
            <Search size={18} className="text-gray-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full border-0 text-sm outline-none"
              placeholder="搜索碎片、关键词、痛点..."
            />
          </div>
          <button
            type="submit"
            className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-gray-800"
          >
            搜索
          </button>
        </form>
        <div className="mt-2 flex gap-2">
          {QUICK_TAGS.map((tag) => (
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
      </div>

      <div className="grid xl:grid-cols-[3fr_2fr]">
        {/* 左侧：词共现图谱 */}
        <div className="border-b border-gray-200 p-5 xl:border-b-0 xl:border-r">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-gray-900">词共现图谱</h2>
            <span className="rounded bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-600">
              {graph.nodes.length} 个词 · {graph.edges.length} 条关系
            </span>
          </div>
          <div className="rounded-lg border border-gray-200 bg-white">
            {graph.nodes.length === 0 ? (
              <div className="flex h-[420px] items-center justify-center text-sm text-gray-500">
                <div className="text-center">
                  <BrainCircuit className="mx-auto text-gray-300" size={40} />
                  <p className="mt-3">暂无词图谱数据</p>
                  <p className="mt-1 text-xs text-gray-400">采集博主后自动生成</p>
                </div>
              </div>
            ) : (
              <WordGraphComponent
                nodes={graph.nodes}
                edges={graph.edges}
                selectedWord={selectedWord}
                onWordClick={handleWordClick}
              />
            )}
          </div>
        </div>

        {/* 右侧：高频词 + 盲区 + 搜索结果 */}
        <div className="space-y-5 p-5">
          {/* 高频词TOP10 条形图 */}
          <div>
            <h3 className="mb-3 text-base font-semibold text-gray-900">高频词 TOP10</h3>
            <div className="space-y-2">
              {top10Words.map((word, index) => (
                <div key={word.word} className="flex items-center gap-2">
                  <span className="w-5 text-right text-xs font-medium text-gray-400">{index + 1}</span>
                  <button
                    type="button"
                    onClick={() => handleWordClick(word.word)}
                    className="min-w-[56px] text-left text-sm font-medium text-gray-700 hover:text-purple-600"
                  >
                    {word.word}
                  </button>
                  <div className="flex-1">
                    <div
                      className="h-6 rounded bg-purple-100 transition-all"
                      style={{ width: `${(word.frequency / maxFreq) * 100}%` }}
                    />
                  </div>
                  <span className="w-8 text-right text-xs font-medium text-gray-500">{word.frequency}</span>
                </div>
              ))}
            </div>
          </div>

          {/* 盲区发现 */}
          <div>
            <h3 className="mb-3 text-base font-semibold text-gray-900">盲区发现</h3>
            {blindSpots.length === 0 ? (
              <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-500">暂无盲区数据</p>
            ) : (
              <div className="space-y-3">
                {blindSpots.map((spot) => (
                  <div
                    key={`${spot.word_a}-${spot.word_b}`}
                    className="rounded-lg border-2 border-amber-400 bg-amber-50 p-3"
                  >
                    <div className="flex items-center gap-2">
                      <Sparkles size={14} className="text-amber-600" />
                      <span className="text-sm font-semibold text-amber-900">
                        {spot.word_a} × {spot.word_b}
                      </span>
                      <span className="ml-auto rounded bg-amber-200 px-2 py-0.5 text-xs font-medium text-amber-800">
                        gap: {spot.gap_score.toFixed(1)}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs leading-5 text-amber-700">{spot.suggestion}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* 碎片搜索结果 */}
          <div>
            <h3 className="mb-3 text-base font-semibold text-gray-900">
              搜索结果
              <span className="ml-2 rounded bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-600">
                {results.length}
              </span>
            </h3>
            <div className="max-h-[400px] space-y-3 overflow-auto pr-1">
              {results.map((fragment) => (
                <FragmentResultCard key={fragment.id} fragment={fragment} />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

const fragmentTone: Record<string, string> = {
  hook: "bg-purple-100 text-purple-700",
  golden_quote: "bg-blue-100 text-blue-700",
  pain_point: "bg-red-100 text-red-700",
  associated_word: "bg-indigo-100 text-indigo-700",
  high_freq_word: "bg-green-100 text-green-700",
  emotion_trigger: "bg-amber-100 text-amber-700",
  closing_hook: "bg-pink-100 text-pink-700",
  conflict_pattern: "bg-orange-100 text-orange-700",
  viewpoint: "bg-cyan-100 text-cyan-700",
  essence_summary: "bg-yellow-100 text-yellow-700",
};

function FragmentResultCard({ fragment }: { fragment: Fragment }) {
  return (
    <article className="rounded-lg border border-gray-200 bg-white p-3 shadow-sm">
      <span
        className={`inline-flex rounded px-2 py-0.5 text-xs font-medium ${
          fragmentTone[fragment.fragment_type] ?? "bg-gray-100 text-gray-700"
        }`}
      >
        {fragment.type_label || fragment.fragment_type}
      </span>
      <p className="mt-2 text-sm leading-6 text-gray-700">{fragment.content}</p>
      {fragment.source_title ? (
        <p className="mt-2 truncate text-xs text-gray-400">来源：{fragment.source_title}</p>
      ) : null}
    </article>
  );
}
