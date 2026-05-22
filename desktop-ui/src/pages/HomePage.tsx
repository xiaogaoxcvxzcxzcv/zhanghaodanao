import { FormEvent, useEffect, useMemo, useState } from "react";
import { BrainCircuit, Loader2, Plus, Settings } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { AccountCard } from "@/components/AccountCard";
import { EmptyState } from "@/components/EmptyState";
import { createAccount, deleteAccount, listAccounts } from "@/api/accounts";
import type { Platform, UserAccount } from "@/api/types";

export function HomePage() {
  const navigate = useNavigate();
  const [accounts, setAccounts] = useState<UserAccount[]>([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [name, setName] = useState("");
  const [platform, setPlatform] = useState<Platform>("douyin");
  const [description, setDescription] = useState("");

  const platformLabel = useMemo(() => (platform === "douyin" ? "抖音" : "公众号"), [platform]);

  async function loadAccounts() {
    setLoading(true);
    try {
      setAccounts(await listAccounts());
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "账号列表加载失败");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAccounts();
  }, []);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) {
      toast.error("请输入账号名称");
      return;
    }

    setSubmitting(true);
    try {
      const created = await createAccount({
        name: name.trim(),
        platform,
        description: description.trim() || undefined,
      });
      setAccounts((items) => [created, ...items]);
      setDialogOpen(false);
      setName("");
      setDescription("");
      setPlatform("douyin");
      toast.success("账号已创建");
      navigate(`/account/${created.id}`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "创建账号失败");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(account: UserAccount) {
    const confirmed = window.confirm(`确定删除「${account.name}」吗？该账号的数据目录会一并删除。`);
    if (!confirmed) return;

    try {
      await deleteAccount(account.id);
      setAccounts((items) => items.filter((item) => item.id !== account.id));
      toast.success("账号已删除");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "删除账号失败");
    }
  }

  return (
    <main className="min-h-screen bg-gray-50">
      {/* 顶部导航 — 对齐设计稿：紫蓝渐变Logo + 大标题 + 设置齿轮 */}
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex h-16 items-center justify-between px-8 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-r from-purple-600 to-blue-600">
              <svg
                className="h-5 w-5 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                />
              </svg>
            </div>
            <h1 className="text-xl font-bold text-gray-900">账号智慧大脑</h1>
          </div>
          <button
            type="button"
            aria-label="设置"
            title="设置"
            onClick={() => navigate("/settings")}
            className="rounded-lg p-2 text-gray-500 transition-colors hover:bg-gray-100"
          >
            <Settings size={20} />
          </button>
        </div>
      </header>

      {/* 主内容区 */}
      <section className="mx-auto max-w-6xl px-8 py-6">
        {/* "我的账号"标题区域 + 右侧计数 */}
        <div className="mb-6 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">我的账号</h2>
          {!loading && accounts.length > 0 && (
            <span className="text-sm text-gray-500">共 {accounts.length} 个账号</span>
          )}
        </div>

        {/* 账号列表 */}
        {loading ? (
          <div className="flex h-[360px] items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-500">
            <Loader2 className="mr-2 animate-spin" size={18} />
            加载账号中
          </div>
        ) : accounts.length === 0 ? (
          <EmptyState
            icon={BrainCircuit}
            title="先创建第一个账号"
            description="每个账号拥有独立的知识库和创作上下文，适合把不同赛道、不同平台、不同风格的素材分开运营。"
            actionLabel="创建账号"
            onAction={() => setDialogOpen(true)}
          />
        ) : (
          <div className="grid grid-cols-3 gap-5">
            {accounts.map((account) => (
              <AccountCard
                key={account.id}
                account={account}
                onEnter={(item) => navigate(`/account/${item.id}`)}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </section>

      {/* 右下角创建账号浮动按钮 — 对齐设计稿 */}
      <div className="fixed bottom-8 right-8">
        <button
          type="button"
          onClick={() => setDialogOpen(true)}
          className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-3 font-medium text-white shadow-lg transition-colors hover:bg-blue-700"
        >
          <Plus size={20} />
          创建账号
        </button>
      </div>

      {/* 新建账号弹窗 */}
      {dialogOpen ? (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-gray-900/35 px-4">
          <form onSubmit={handleSubmit} className="w-full max-w-md rounded-lg bg-white p-5 shadow-xl">
            <div className="mb-5">
              <h2 className="text-lg font-semibold text-gray-900">新建账号</h2>
              <p className="mt-1 text-sm text-gray-500">当前选择：{platformLabel}</p>
            </div>
            <label className="block text-sm font-medium text-gray-700">
              账号名称
              <input
                value={name}
                onChange={(event) => setName(event.target.value)}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder="例如：老王说吃"
              />
            </label>
            <div className="mt-4">
              <span className="text-sm font-medium text-gray-700">平台</span>
              <div className="mt-2 grid grid-cols-2 gap-2">
                {(["douyin", "wechat"] as Platform[]).map((item) => (
                  <button
                    key={item}
                    type="button"
                    onClick={() => setPlatform(item)}
                    className={`rounded-md border px-3 py-2 text-sm font-medium transition ${
                      platform === item
                        ? "border-blue-600 bg-blue-50 text-blue-700"
                        : "border-gray-200 text-gray-600 hover:bg-gray-50"
                    }`}
                  >
                    {item === "douyin" ? "抖音" : "公众号"}
                  </button>
                ))}
              </div>
            </div>
            <label className="mt-4 block text-sm font-medium text-gray-700">
              备注
              <textarea
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                className="mt-2 min-h-20 w-full resize-none rounded-md border border-gray-300 px-3 py-2 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder="赛道、风格、用途..."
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
                disabled={submitting}
                className="inline-flex min-w-24 items-center justify-center rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? <Loader2 className="animate-spin" size={16} /> : "创建"}
              </button>
            </div>
          </form>
        </div>
      ) : null}
    </main>
  );
}
