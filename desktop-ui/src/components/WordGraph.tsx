/**
 * 词共现图谱组件
 *
 * 节点 = 高频词（大小 = 频率），连线 = 共现（粗细 = 强度）
 * 当前使用简化渲染，后续可升级为 D3 力导向图
 */
import type { CoOccurrence, WordNode } from "@/api/types";

interface WordGraphProps {
  nodes: WordNode[];
  edges: CoOccurrence[];
  selectedWord: string | null;
  onWordClick: (word: string) => void;
}

export function WordGraph({ nodes, edges, selectedWord, onWordClick }: WordGraphProps) {
  if (nodes.length === 0) {
    return (
      <div className="flex h-[420px] items-center justify-center text-sm text-gray-500">
        <div className="text-center">
          <p>暂无词图谱数据</p>
          <p className="mt-1 text-xs text-gray-400">采集博主后自动生成</p>
        </div>
      </div>
    );
  }

  const maxFreq = Math.max(...nodes.map((n) => n.frequency), 1);

  return (
    <div className="relative h-[420px] overflow-hidden rounded-lg border border-gray-200 bg-white">
      {/* 简化版：绝对定位的词节点 */}
      {nodes.slice(0, 24).map((node, index) => {
        const ratio = node.frequency / maxFreq;
        const isSelected = selectedWord === node.word;
        // 查找与该词关联的边
        const relatedEdges = edges.filter(
          (e) => e.word_a === node.word || e.word_b === node.word,
        );

        return (
          <button
            key={node.word}
            type="button"
            onClick={() => onWordClick(node.word)}
            className={`absolute rounded-full border px-3 py-1 text-xs font-medium shadow-sm transition ${
              isSelected
                ? "border-purple-400 bg-purple-100 text-purple-700 ring-2 ring-purple-300"
                : ratio > 0.7
                  ? "border-purple-200 bg-purple-50 text-purple-700"
                  : ratio > 0.4
                    ? "border-blue-200 bg-blue-50 text-blue-700"
                    : "border-gray-200 bg-gray-50 text-gray-600"
            }`}
            style={{
              left: `${8 + ((index * 29) % 74)}%`,
              top: `${10 + ((index * 41) % 72)}%`,
              transform: "translate(-50%, -50%)",
              fontSize: `${Math.max(10, Math.min(14, ratio * 14))}px`,
            }}
            title={`${node.word}: 频率${node.frequency}, 关联${relatedEdges.length}个词`}
          >
            {node.word} · {node.frequency}
          </button>
        );
      })}
    </div>
  );
}
