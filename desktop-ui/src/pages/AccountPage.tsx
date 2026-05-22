import { FormEvent, useEffect, useMemo, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Copy,
  Flame,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
  WandSparkles,
} from "lucide-react";
import { toast } from "sonner";
import { getAccount, getAccountStats } from "@/api/accounts";
import { listArticles, updateArticleFilter } from "@/api/articles";
import { collectBlogger, deleteBlogger, listBloggers } from "@/api/bloggers";
import { listFragments, searchFragments } from "@/api/fragments";
import { getBlindSpots, getCoOccurrence, getTopWords } from "@/api/knowledge";
import { generateSkillPack, listBloggerSkillPacks, listSkillPacks } from "@/api/skillpacks";
import { getTask } from "@/api/tasks";
import { BrainPage } from "@/pages/BrainPage";
import { BloggerPage } from "@/pages/BloggerPage";
import { CreatePage } from "@/pages/CreatePage";
import { BloggerCard } from "@/components/BloggerCard";
import { SkillPackEditor } from "@/components/SkillPackEditor";
import type {
  AccountStats,
  Article,
  BlindSpot,
  Blogger,
  ContentScore,
  Fragment,
  GeneratedContent,
  SkillPack,
  TaskProgress,
  UserAccount,
  WordGraph,
  WordNode,
} from "@/api/types";

type ViewKey = "bloggers" | "brain" | "create";

const tabs: Array<{ key: ViewKey; label: string; emoji: string; path: string }> = [
  { key: "bloggers", label: "AI员工", emoji: "🤖", path: "bloggers" },
  { key: "brain", label: "智慧大脑", emoji: "🧠", path: "brain" },
  { key: "create", label: "创作台", emoji: "✍️", path: "create" },
];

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

export function AccountPage() {
  const { accountId = "" } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const [account, setAccount] = useState<UserAccount | null>(null);
  const [stats, setStats] = useState<AccountStats | null>(null);
  const [loading, setLoading] = useState(true);

  const activeView = useMemo<ViewKey>(() => {
    if (location.pathname.endsWith("/brain")) return "brain";
    if (location.pathname.endsWith("/create")) return "create";
    return "bloggers";
  }, [location.pathname]);

  const refreshStats = async () => {
    setStats(await getAccountStats(accountId));
  };

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [accountData, statData] = await Promise.all([
          getAccount(accountId),
          getAccountStats(accountId),
        ]);
        setAccount(accountData);
        setStats(statData);
      } catch (error) {
        toast.error(error instanceof Error ? error.message : "账号加载失败");
        navigate("/");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [accountId, navigate]);

  if (loading || !account) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-gray-50 text-gray-500">
        <Loader2 className="mr-2 animate-spin" size={18} />
        加载账号中
      </main>
    );
  }

  const basePath = `/account/${account.id}`;

  return (
    <main className="min-h-screen bg-gray-50">
      {/* 面包屑导航 */}
      <header className="flex items-center gap-4 bg-white border-b border-gray-200 px-8 py-4">
        <button
          type="button"
          onClick={() => navigate("/")}
          className="flex items-center gap-1 text-gray-500 hover:text-gray-700 transition-colors"
        >
          <ArrowLeft size={16} />
          <span className="text-sm">返回</span>
        </button>
        <svg className="h-4 w-4 text-gray-300" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
            clipRule="evenodd"
          />
        </svg>
        <span className="font-semibold text-gray-900">{account.name}</span>
        <span className="text-sm text-gray-400 ml-1">
          {account.platform === "douyin" ? "抖音" : "公众号"}
        </span>
      </header>

      {/* 主体：左Tab + 右内容 */}
      <div className="flex" style={{ minHeight: "calc(100vh - 57px)" }}>
        {/* 左侧Tab导航 */}
        <nav className="relative w-52 bg-white border-r border-gray-200 py-6 flex-shrink-0">
          <div className="px-4 space-y-1">
            {tabs.map((tab) => {
              const active = activeView === tab.key;
              return (
                <Link
                  key={tab.key}
                  to={`${basePath}/${tab.path}`}
                  className={`flex items-center gap-3 px-4 py-3 text-sm font-medium rounded-r-lg transition-colors ${
                    active
                      ? "border-l-4 border-purple-600 text-purple-600 bg-purple-50"
                      : "border-l-4 border-transparent text-gray-600 hover:bg-gray-50"
                  }`}
                >
                  <span className="text-lg">{tab.emoji}</span>
                  {tab.label}
                </Link>
              );
            })}
          </div>

          {/* 底部统计 */}
          <div className="absolute bottom-8 left-0 w-52 px-6">
            <div className="text-xs text-gray-400 space-y-1">
              <p>AI员工: <span className="text-gray-600 font-medium">{stats?.ai_worker_count ?? 0}</span></p>
              <p>碎片总数: <span className="text-gray-600 font-medium">{stats?.fragment_count ?? 0}</span></p>
              <p>技能包: <span className="text-gray-600 font-medium">{stats?.skillpack_count ?? 0}</span></p>
            </div>
          </div>
        </nav>

        {/* 右侧内容区 */}
        <main className="flex-1">
          {activeView === "bloggers" ? (
            <BloggerPage accountId={account.id} onChanged={refreshStats} />
          ) : null}
          {activeView === "brain" ? <BrainPage accountId={account.id} /> : null}
          {activeView === "create" ? <CreatePage accountId={account.id} /> : null}
        </main>
      </div>
    </main>
  );
}

function BloggersPanel({ accountId, onChanged }: { accountId: string; onChanged: () => Promise<void> }) {
  const [bloggers, setBloggers] = useState<Blogger[]>([]);
  const [articles, setArticles] = useState<Article[]>([]);
  const [fragments, setFragments] = useState<Fragment[]>([]);
  const [skillpacks, setSkillpacks] = useState<SkillPack[]>([]);
  const [loading, setLoading] = useState(true);
  const [collecting, setCollecting] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [profileUrl, setProfileUrl] = useState("");
  const [name, setName] = useState("");
  const [status, setStatus] = useState("all");
  const [editorOpen, setEditorOpen] = useState(false);
  const [editingSkillpack, setEditingSkillpack] = useState<SkillPack | null>(null);
  const [task, setTask] = useState<TaskProgress | null>(null);
  const navigate = useNavigate();

  async function waitForTaskResult<T>(taskId: string): Promise<T> {
    for (;;) {
      const nextTask = await getTask(taskId);
      setTask(nextTask);
      if (nextTask.status === "done") return nextTask.result as T;
      if (nextTask.status === "failed") throw new Error(nextTask.error || nextTask.message || "任务失败");
      await new Promise((resolve) => window.setTimeout(resolve, 1000));
    }
  }

  async function loadBloggers(nextSelectedId?: string) {
    const data = await listBloggers(accountId);
    setBloggers(data);
  }

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        await loadBloggers();
      } catch (error) {
        toast.error(error instanceof Error ? error.message : "AI 员工加载失败");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [accountId]);

  async function handleCollect(event: FormEvent) {
    event.preventDefault();
    if (!profileUrl.trim()) {
      toast.error("请输入对标主页链接");
      return;
    }
    setCollecting(true);
    try {
      const taskResult = await collectBlogger(accountId, {
        url: profileUrl.trim(),
        name: name.trim() || undefined,
        min_likes: 1000,
        burst_likes: 10000,
      });
      setTask(taskResult);
      setProfileUrl("");
      setName("");
      setDialogOpen(false);
      toast.success(taskResult.message || "采集任务已创建，正在后台处理...");

      // 轮询任务进度
      const pollInterval = setInterval(async () => {
        try {
          const updatedTask = await getTask(taskResult.task_id);
          setTask(updatedTask);
          if (updatedTask.status === "done") {
            clearInterval(pollInterval);
            await loadBloggers();
            await onChanged();
            toast.success("采集、筛选、拆解已完成");
          } else if (updatedTask.status === "failed") {
            clearInterval(pollInterval);
            toast.error(updatedTask.error || "采集失败");
          }
        } catch {
          clearInterval(pollInterval);
        }
      }, 2000);

      // 5秒后先刷新一次（博主可能已创建但任务还在运行）
      setTimeout(async () => {
        await loadBloggers();
        await onChanged();
      }, 5000);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "采集失败");
    } finally {
      setCollecting(false);
    }
  }

  async function handleDeleteBlogger(blogger: Blogger) {
    if (!window.confirm(`确定删除「${blogger.name}」和它的素材吗？`)) return;
    try {
      await deleteBlogger(accountId, blogger.id);
      setBloggers((items) => items.filter((item) => item.id !== blogger.id));
      await onChanged();
      toast.success("AI 员工已删除");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "删除失败");
    }
  }

  async function handleGenerateSkillPack(blogger: Blogger, templateType: string) {
    try {
      await generateSkillPack(accountId, blogger.id, templateType);
      toast.success("技能包生成任务已创建，请稍候查看");
      setTimeout(async () => {
        await onChanged();
      }, 3000);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "技能包生成失败");
    }
  }

  return (
    <div className="p-8">
      {/* 标题和操作 */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">AI员工</h2>
          <p className="text-sm text-gray-500 mt-1">对标博主的AI数字分身，学习他们的创作风格</p>
        </div>
        <button
          type="button"
          onClick={() => setDialogOpen(true)}
          className="flex items-center gap-2 px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white text-sm font-medium rounded-lg transition-colors"
        >
          <Plus size={16} />
          添加对标博主
        </button>
      </div>

      {/* 博主卡片网格 */}
      {loading ? (
        <div className="flex min-h-[240px] items-center justify-center text-sm text-gray-500">
          <Loader2 className="mr-2 animate-spin" size={16} />
          加载 AI 员工
        </div>
      ) : bloggers.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white p-8 text-center">
          <div className="mx-auto mb-3 text-3xl">🤖</div>
          <p className="text-sm text-gray-500">添加第一个对标博主，系统会自动生成样本文案、碎片和词图谱。</p>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-5">
          {bloggers.map((blogger) => (
            <BloggerCard
              key={blogger.id}
              blogger={blogger}
              onClick={() => navigate(`/account/${accountId}/blogger/${blogger.id}`)}
              onDelete={() => handleDeleteBlogger(blogger)}
              onGenerateSkillPack={() => handleGenerateSkillPack(blogger, "deep")}
            />
          ))}
        </div>
      )}

      {/* 采集对话框 */}
      {dialogOpen ? (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-gray-900/35 px-4">
          <form onSubmit={handleCollect} className="w-full max-w-lg rounded-lg bg-white p-5 shadow-xl">
            <h2 className="text-lg font-semibold text-gray-900">添加对标博主</h2>
            <p className="mt-1 text-sm text-gray-500">当前版本会生成可用的本地样本数据，完整跑通采集到创作闭环。</p>
            <label className="mt-5 block text-sm font-medium text-gray-700">
              主页链接
              <input
                value={profileUrl}
                onChange={(event) => setProfileUrl(event.target.value)}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder="https://www.douyin.com/user/..."
              />
            </label>
            <label className="mt-4 block text-sm font-medium text-gray-700">
              显示名称
              <input
                value={name}
                onChange={(event) => setName(event.target.value)}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder="例如：老王说吃"
              />
            </label>
            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setDialogOpen(false)}
                className="rounded-md border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
              >
                取消
              </button>
              <button
                type="submit"
                disabled={collecting}
                className="inline-flex min-w-28 items-center justify-center rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-green-700 disabled:opacity-60"
              >
                {collecting ? <Loader2 className="animate-spin" size={16} /> : "开始采集"}
              </button>
            </div>
          </form>
        </div>
      ) : null}

      {/* 任务进度对话框 */}
      {task && task.status !== "done" ? (
        <TaskDialog task={task} onClose={() => setTask(null)} />
      ) : null}

      <SkillPackEditor
        accountId={accountId}
        skillpack={editingSkillpack}
        open={editorOpen}
        onClose={() => {
          setEditorOpen(false);
          setEditingSkillpack(null);
        }}
        onSaved={() => onChanged()}
      />
    </div>
  );
}

function TaskDialog({ task, onClose }: { task: TaskProgress; onClose: () => void }) {
  const failed = task.status === "failed";
  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center bg-gray-900/35 px-4">
      <section className="w-full max-w-md rounded-lg bg-white p-5 shadow-xl">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-gray-900">{failed ? "任务失败" : "任务进行中"}</h2>
          {failed ? (
            <button type="button" onClick={onClose} className="rounded-md border border-gray-200 px-2 py-1 text-xs text-gray-600">
              关闭
            </button>
          ) : null}
        </div>
        <p className={`mt-3 text-sm leading-6 ${failed ? "text-red-600" : "text-gray-600"}`}>
          {task.error || task.message}
        </p>
        <div className="mt-4 h-2 overflow-hidden rounded bg-gray-100">
          <div className={`h-full ${failed ? "bg-red-500" : "bg-green-600"}`} style={{ width: `${task.progress}%` }} />
        </div>
        <p className="mt-2 text-xs text-gray-400">
          {task.stage} · {task.progress}%
        </p>
      </section>
    </div>
  );
}

function formatNumber(value: number) {
  if (value >= 10000) return `${(value / 10000).toFixed(1)}万`;
  return String(value);
}
