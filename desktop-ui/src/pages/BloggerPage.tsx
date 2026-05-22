import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bot, Loader2, Plus } from "lucide-react";
import { toast } from "sonner";
import { collectRealBlogger, deleteBlogger, listBloggers } from "@/api/bloggers";
import { getCollectionRun } from "@/api/collectionRuns";
import { BloggerCard } from "@/components/BloggerCard";
import { ProgressDialog } from "@/components/ProgressDialog";
import { RealCollectDialog } from "@/components/RealCollectDialog";
import type { Blogger, CollectionRun } from "@/api/types";

interface BloggerPageProps {
  accountId: string;
  onChanged?: () => Promise<void>;
}

export function BloggerPage({ accountId, onChanged }: BloggerPageProps) {
  const navigate = useNavigate();
  const [bloggers, setBloggers] = useState<Blogger[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState("");
  const [dialogOpen, setDialogOpen] = useState(false);
  const [collecting, setCollecting] = useState(false);
  const [progressRun, setProgressRun] = useState<CollectionRun | null>(null);
  const [progressOpen, setProgressOpen] = useState(false);

  async function loadBloggers() {
    try {
      setBloggers(await listBloggers(accountId));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "AI 员工加载失败");
    }
  }

  useEffect(() => {
    let mounted = true;
    async function load() {
      setLoading(true);
      await loadBloggers();
      if (mounted) setLoading(false);
    }
    load();
    return () => {
      mounted = false;
    };
  }, [accountId]);

  useEffect(() => {
    if (!progressRun?.id || !progressOpen) return;
    const interval = setInterval(async () => {
      try {
        const run = await getCollectionRun(accountId, progressRun.id);
        setProgressRun(run);
        if (run.status === "done" || run.status === "failed") {
          clearInterval(interval);
          if (run.status === "done") {
            await loadBloggers();
            await onChanged?.();
          }
        }
      } catch {
        clearInterval(interval);
      }
    }, 1500);
    return () => clearInterval(interval);
  }, [progressRun?.id, progressOpen, accountId]);

  async function handleRealCollect(payload: { url: string; max_items?: number; auto_skillpack: boolean }) {
    setCollecting(true);
    try {
      const run = await collectRealBlogger(accountId, payload);
      setProgressRun(run);
      setProgressOpen(true);
      setDialogOpen(false);
      toast.success("真实采集任务已创建");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "真实采集失败");
    } finally {
      setCollecting(false);
    }
  }

  async function handleDeleteBlogger(blogger: Blogger) {
    if (!window.confirm(`确定删除「${blogger.name}」和它的素材吗？`)) return;
    try {
      await deleteBlogger(accountId, blogger.id);
      await loadBloggers();
      await onChanged?.();
      toast.success("AI 员工已删除");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "删除失败");
    }
  }

  return (
    <div className="p-5">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">AI 员工</h2>
          <p className="mt-1 text-sm text-gray-500">
            输入抖音主页链接，采集视频、转写语音、提取评论洞察并沉淀技能包。
          </p>
        </div>
        <button
          type="button"
          onClick={() => setDialogOpen(true)}
          className="inline-flex items-center gap-2 rounded-md bg-purple-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-purple-700"
        >
          <Plus size={16} />
          真实采集博主
        </button>
      </div>

      {loading ? (
        <div className="flex min-h-[360px] items-center justify-center text-sm text-gray-500">
          <Loader2 className="mr-2 animate-spin" size={16} />
          加载 AI 员工
        </div>
      ) : bloggers.length === 0 ? (
        <div className="flex min-h-[400px] flex-col items-center justify-center rounded-lg border border-dashed border-gray-300 bg-white px-6 text-center">
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-lg bg-purple-50 text-purple-600">
            <Bot size={28} />
          </div>
          <h3 className="text-lg font-semibold text-gray-900">添加第一个对标博主</h3>
          <p className="mt-2 max-w-sm text-sm leading-6 text-gray-500">
            先用真实采集跑通视频、转写、评论和碎片，再让技能包从真实内容里长出来。
          </p>
          <button
            type="button"
            onClick={() => setDialogOpen(true)}
            className="mt-6 inline-flex items-center gap-2 rounded-md bg-purple-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-purple-700"
          >
            <Plus size={16} />
            真实采集博主
          </button>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {bloggers.map((blogger) => (
            <BloggerCard
              key={blogger.id}
              blogger={blogger}
              selected={selectedId === blogger.id}
              onClick={() => {
                setSelectedId(blogger.id);
                navigate(`/account/${accountId}/blogger/${blogger.id}`);
              }}
              onDelete={() => handleDeleteBlogger(blogger)}
            />
          ))}
        </div>
      )}

      <RealCollectDialog
        open={dialogOpen}
        submitting={collecting}
        onClose={() => setDialogOpen(false)}
        onSubmit={handleRealCollect}
      />

      <ProgressDialog
        task={progressRun}
        open={progressOpen}
        onClose={() => {
          setProgressOpen(false);
          setProgressRun(null);
        }}
        onRetry={() => {
          setProgressOpen(false);
          setDialogOpen(true);
        }}
      />
    </div>
  );
}
