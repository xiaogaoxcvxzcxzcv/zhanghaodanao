/**
 * 博主详情页
 *
 * 路由：/account/:aid/blogger/:bid
 * 面包屑导航：返回 > AI员工 > 博主名
 * 顶部信息卡：头像(渐变圆+首字)+名称+粉丝/视频/碎片/技能包4列统计+博主描述+AI员工开关(toggle)
 * 操作按钮：重新采集(green-600) + 生成技能包(purple-600)
 * Tab筛选栏：全部按钮用bg-blue-600实心，其他用bg-gray-100
 */
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  Loader2,
  Sparkles,
  Trash2,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { getBlogger, deleteBlogger, recollectBlogger, updateBlogger } from "@/api/bloggers";
import { listBloggerCommentTerms } from "@/api/collectionRuns";
import { listArticles, updateArticleFilter } from "@/api/articles";
import { listFragments } from "@/api/fragments";
import { generateSkillPack, listBloggerSkillPacks } from "@/api/skillpacks";
import { getTask } from "@/api/tasks";
import { FilterBar } from "@/components/FilterBar";
import { CommentInsights } from "@/components/CommentInsights";
import { FragmentCard } from "@/components/FragmentCard";
import { ProgressDialog } from "@/components/ProgressDialog";
import { VideoCard } from "@/components/VideoCard";
import type {
  Article,
  Blogger,
  CommentTerm,
  Fragment,
  SkillPack,
  TaskProgress,
} from "@/api/types";

/** Tab 类型 */
type TabKey = "videos" | "skillpacks" | "fragments";

/** Tab 配置 */
const TABS: Array<{ key: TabKey; label: string }> = [
  { key: "videos", label: "视频列表" },
  { key: "skillpacks", label: "技能包" },
  { key: "fragments", label: "碎片库" },
];

/** 碎片类型筛选选项 */
const FRAGMENT_TYPE_OPTIONS: Array<{ value: string; label: string }> = [
  { value: "", label: "全部类型" },
  { value: "hook", label: "钩子" },
  { value: "golden_quote", label: "金句" },
  { value: "pain_point", label: "痛点" },
  { value: "associated_word", label: "关联词" },
  { value: "high_freq_word", label: "高频词" },
  { value: "emotion_trigger", label: "情绪触发" },
  { value: "closing_hook", label: "结尾钩子" },
  { value: "conflict_pattern", label: "冲突模式" },
  { value: "viewpoint", label: "观点" },
  { value: "essence_summary", label: "精华摘要" },
];

/** 格式化数字 */
function formatNumber(value: number): string {
  if (value >= 10000) return `${(value / 10000).toFixed(1)}万`;
  return String(value);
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

export function BloggerDetailPage() {
  const { aid = "", bid = "" } = useParams();
  const [blogger, setBlogger] = useState<Blogger | null>(null);
  const [articles, setArticles] = useState<Article[]>([]);
  const [fragments, setFragments] = useState<Fragment[]>([]);
  const [skillpacks, setSkillpacks] = useState<SkillPack[]>([]);
  const [commentTerms, setCommentTerms] = useState<CommentTerm[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  // Tab 状态
  const [activeTab, setActiveTab] = useState<TabKey>("videos");
  const [status, setStatus] = useState("all");
  const [fragmentType, setFragmentType] = useState("");

  // 进度对话框状态
  const [progressOpen, setProgressOpen] = useState(false);
  const [progressTask, setProgressTask] = useState<TaskProgress | null>(null);

  /** 加载博主详情 */
  async function loadBlogger() {
    setLoading(true);
    try {
      const [bloggerData, articleData, fragmentData, skillpackData, commentTermData] = await Promise.all([
        getBlogger(aid, bid),
        listArticles(aid, bid, status),
        listFragments(aid, { blogger_id: bid }),
        listBloggerSkillPacks(aid, bid),
        listBloggerCommentTerms(aid, bid),
      ]);
      setBlogger(bloggerData);
      setArticles(articleData);
      setFragments(fragmentData);
      setSkillpacks(skillpackData);
      setCommentTerms(commentTermData);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "博主详情加载失败");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (aid && bid) {
      loadBlogger();
    }
  }, [aid, bid]);

  /** 轮询任务进度 */
  useEffect(() => {
    if (!progressTask?.task_id || !progressOpen) return;
    const interval = setInterval(async () => {
      try {
        const task = await getTask(aid, progressTask.task_id);
        setProgressTask(task);

        if (task.status === "done" || task.status === "failed") {
          clearInterval(interval);
          if (task.status === "done") {
            await loadBlogger();
          }
        }
      } catch {
        clearInterval(interval);
      }
    }, 1500);
    return () => clearInterval(interval);
  }, [progressTask?.task_id, progressOpen, aid]);

  /** 删除博主 */
  async function handleDeleteBlogger() {
    if (!blogger) return;
    const confirmed = window.confirm(`确定删除「${blogger.name}」和它的素材吗？`);
    if (!confirmed) return;
    try {
      await deleteBlogger(aid, bid);
      toast.success("AI 员工已删除");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "删除失败");
    }
  }

  /** 切换文章筛选状态 */
  async function handleFilterArticle(article: Article) {
    try {
      const next = !article.is_filtered;
      await updateArticleFilter(aid, article.id, next, next ? "手动筛除" : "");
      setArticles((items) =>
        items.map((item) =>
          item.id === article.id
            ? { ...item, is_filtered: next, filter_reason: next ? "手动筛除" : "" }
            : item,
        ),
      );
      toast.success(next ? "已筛除" : "已恢复");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "更新筛选失败");
    }
  }

  /** 生成技能包 */
  async function handleGenerateSkillPack(templateType: string) {
    setGenerating(true);
    try {
      const taskResult = await generateSkillPack(aid, bid, templateType);
      toast.success(taskResult.message || "技能包生成任务已创建");

      // 轮询任务进度
      const pollInterval = setInterval(async () => {
        try {
          const updatedTask = await getTask(aid, taskResult.task_id);
          if (updatedTask.status === "done") {
            clearInterval(pollInterval);
            const skillpackData = await listBloggerSkillPacks(aid, bid);
            setSkillpacks(skillpackData);
            toast.success("技能包已生成");
          } else if (updatedTask.status === "failed") {
            clearInterval(pollInterval);
            toast.error(updatedTask.error || "技能包生成失败");
          }
        } catch {
          clearInterval(pollInterval);
        }
      }, 2000);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "技能包生成失败");
    } finally {
      setGenerating(false);
    }
  }

  /** 切换筛选状态 */
  async function handleStatus(nextStatus: string) {
    setStatus(nextStatus);
    try {
      const articleData = await listArticles(aid, bid, nextStatus);
      setArticles(articleData);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "文章加载失败");
    }
  }

  /** 切换碎片类型 */
  async function handleFragmentType(nextType: string) {
    setFragmentType(nextType);
    try {
      const fragmentData = await listFragments(aid, {
        blogger_id: bid,
        fragment_type: nextType || undefined,
      });
      setFragments(fragmentData);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "碎片加载失败");
    }
  }

  /** 重新采集 */
  async function handleRecollect() {
    try {
      const task = await recollectBlogger(aid, bid);
      setProgressTask({
        task_id: task.task_id,
        kind: task.kind,
        status: "pending",
        stage: "pending",
        progress: 0,
        message: "复采任务已创建",
        error: "",
        created_at: "",
        updated_at: "",
      });
      setProgressOpen(true);
      toast.success("复采任务已创建");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "复采失败");
    }
  }

  /** 切换AI员工启用状态 */
  async function handleToggleEnabled() {
    if (!blogger) return;
    try {
      await updateBlogger(aid, bid, { enabled: !blogger.enabled } as Partial<Blogger>);
      setBlogger({ ...blogger, enabled: !blogger.enabled });
      toast.success(blogger.enabled ? "已关闭AI员工" : "已启用AI员工");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "更新失败");
    }
  }

  if (loading || !blogger) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-gray-50 text-gray-500">
        <Loader2 className="mr-2 animate-spin" size={18} />
        加载博主详情
      </main>
    );
  }

  const hasSkillPack = blogger.skillpack_count > 0;
  const gradient = getAvatarGradient(blogger.name);
  const initial = getInitial(blogger.name);

  return (
    <main className="min-h-screen bg-gray-50">
      {/* 面包屑导航 */}
      <header className="flex items-center gap-4 bg-white border-b border-gray-200 px-8 py-4">
        <Link
          to={`/account/${aid}/bloggers`}
          className="flex items-center gap-1 text-gray-500 hover:text-gray-700 transition-colors"
        >
          <ArrowLeft size={16} />
          <span className="text-sm">返回</span>
        </Link>
        <svg className="h-4 w-4 text-gray-300" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
            clipRule="evenodd"
          />
        </svg>
        <span className="text-sm text-gray-500">AI员工</span>
        <svg className="h-4 w-4 text-gray-300" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
            clipRule="evenodd"
          />
        </svg>
        <span className="font-semibold text-gray-900">{blogger.name}</span>
      </header>

      <section className="mx-auto max-w-6xl px-8 py-6">
        {/* 顶部信息卡 */}
        <div className="mb-6 flex items-start gap-5 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          {/* 头像：渐变圆+首字 */}
          {blogger.avatar_url ? (
            <img
              src={blogger.avatar_url}
              alt={blogger.name}
              className="h-16 w-16 shrink-0 rounded-full object-cover"
            />
          ) : (
            <div
              className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-gradient-to-br ${gradient} text-xl font-bold text-white`}
            >
              {initial}
            </div>
          )}

          {/* 信息区 */}
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-3">
              <h2 className="text-xl font-semibold text-gray-900">{blogger.name}</h2>
              <span className="rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600">
                {blogger.platform === "douyin" ? "抖音" : "公众号"}
              </span>
              {/* AI员工状态pill */}
              {hasSkillPack ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-green-50 text-green-600 text-xs font-medium rounded-full">
                  ✅ 已上岗
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-amber-50 text-amber-600 text-xs font-medium rounded-full">
                  ⏳ 待培训
                </span>
              )}
            </div>

            {/* 4列统计：粉丝/视频/碎片/技能包 */}
            <div className="mt-3 grid grid-cols-4 gap-6">
              <div>
                <span className="text-xs text-gray-400">粉丝</span>
                <p className="text-lg font-semibold text-gray-900">{formatNumber(blogger.follower_count)}</p>
              </div>
              <div>
                <span className="text-xs text-gray-400">视频</span>
                <p className="text-lg font-semibold text-gray-900">{blogger.video_count}</p>
              </div>
              <div>
                <span className="text-xs text-gray-400">碎片</span>
                <p className="text-lg font-semibold text-gray-900">{blogger.fragment_count}</p>
              </div>
              <div>
                <span className="text-xs text-gray-400">技能包</span>
                <p className="text-lg font-semibold text-purple-600">{blogger.skillpack_count}</p>
              </div>
            </div>

            {/* AI员工开关 */}
            <div className="mt-4 flex items-center gap-3">
              <span className="text-sm text-gray-600">AI员工</span>
              <button
                type="button"
                onClick={handleToggleEnabled}
                className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full transition-colors ${
                  blogger.enabled ? "bg-purple-600" : "bg-gray-200"
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                    blogger.enabled ? "translate-x-6" : "translate-x-1"
                  }`}
                />
              </button>
            </div>
          </div>

          {/* 操作按钮 */}
          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              onClick={handleRecollect}
              className="inline-flex items-center gap-2 rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-green-700"
            >
              重新采集
            </button>
            <button
              type="button"
              onClick={() => handleGenerateSkillPack("deep")}
              disabled={generating}
              className="inline-flex items-center gap-2 rounded-lg bg-purple-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-purple-700 disabled:opacity-60"
            >
              {generating ? <Loader2 className="animate-spin" size={16} /> : <Sparkles size={16} />}
              生成技能包
            </button>
            <button
              type="button"
              onClick={handleDeleteBlogger}
              className="flex h-9 w-9 items-center justify-center rounded-lg text-gray-400 transition hover:bg-red-50 hover:text-red-600"
            >
              <Trash2 size={16} />
            </button>
          </div>
        </div>

        {/* Tab 导航 */}
        <div className="mb-5">
          <CommentInsights terms={commentTerms} />
        </div>

        <div className="mb-5 flex items-center justify-between border-b border-gray-200">
          <div className="flex gap-1">
            {TABS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setActiveTab(tab.key)}
                className={`relative px-4 py-2.5 text-sm font-medium transition ${
                  activeTab === tab.key
                    ? "text-purple-600"
                    : "text-gray-500 hover:text-gray-700"
                }`}
              >
                {tab.label}
                {activeTab === tab.key && (
                  <span className="absolute bottom-0 left-0 right-0 h-0.5 rounded-full bg-purple-600" />
                )}
              </button>
            ))}
          </div>
        </div>

        {/* 视频列表 Tab */}
        {activeTab === "videos" && (
          <div>
            <div className="mb-4 flex items-center justify-between">
              <FilterBar value={status} onChange={handleStatus} />
              <span className="text-xs text-gray-400">共 {articles.length} 个视频</span>
            </div>
            <div className="space-y-3">
              {articles.length === 0 ? (
                <div className="rounded-xl border border-dashed border-gray-300 bg-white p-8 text-center text-sm text-gray-500">
                  暂无视频数据
                </div>
              ) : (
                articles.map((article) => (
                  <VideoCard
                    key={article.id}
                    article={article}
                    onToggleFilter={() => handleFilterArticle(article)}
                  />
                ))
              )}
            </div>
          </div>
        )}

        {/* 技能包 Tab */}
        {activeTab === "skillpacks" && (
          <div>
            {skillpacks.length === 0 ? (
              <div className="rounded-xl border border-dashed border-gray-300 bg-white p-8 text-center">
                <Sparkles className="mx-auto text-purple-300" size={28} />
                <p className="mt-3 text-sm text-gray-500">
                  还没有技能包，点击上方「生成技能包」按钮创建。
                </p>
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {skillpacks.map((sp) => (
                  <article
                    key={sp.id}
                    className="rounded-xl border border-purple-100 bg-purple-50 p-5"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <h3 className="font-semibold text-purple-950">{sp.name}</h3>
                        <span className="mt-1 inline-flex rounded-full bg-purple-100 px-2 py-0.5 text-xs font-medium text-purple-700">
                          {sp.template_type === "deep" ? "深度技能包" : sp.template_type === "title" ? "标题大师" : sp.template_type}
                        </span>
                      </div>
                      <span className="shrink-0 text-xs text-purple-400">
                        {sp.created_at ? sp.created_at.slice(0, 10) : ""}
                      </span>
                    </div>
                    <p className="mt-3 text-sm leading-6 text-purple-800">{sp.summary}</p>
                    <div className="mt-4 flex gap-2">
                      <button
                        type="button"
                        className="rounded-md bg-purple-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-purple-700"
                      >
                        查看
                      </button>
                      <button
                        type="button"
                        className="rounded-md border border-purple-200 px-3 py-1.5 text-xs font-medium text-purple-600 transition hover:bg-purple-100"
                      >
                        重新生成
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 碎片库 Tab */}
        {activeTab === "fragments" && (
          <div>
            {/* 碎片类型筛选 */}
            <div className="mb-4 flex items-center gap-2">
              <span className="text-sm font-medium text-gray-600">类型筛选：</span>
              <select
                value={fragmentType}
                onChange={(e) => handleFragmentType(e.target.value)}
                className="rounded-md border border-gray-300 px-3 py-1.5 text-sm outline-none focus:border-blue-500"
              >
                {FRAGMENT_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              <span className="ml-2 text-xs text-gray-400">
                共 {fragments.length} 个碎片
              </span>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {fragments.length === 0 ? (
                <div className="col-span-2 rounded-xl border border-dashed border-gray-300 bg-white p-8 text-center text-sm text-gray-500">
                  暂无碎片数据
                </div>
              ) : (
                fragments.map((fragment) => (
                  <FragmentCard key={fragment.id} fragment={fragment} />
                ))
              )}
            </div>
          </div>
        )}
      </section>

      {/* 进度对话框 */}
      <ProgressDialog
        task={progressTask}
        open={progressOpen}
        onClose={() => {
          setProgressOpen(false);
          setProgressTask(null);
        }}
        onRetry={handleRecollect}
      />
    </main>
  );
}
