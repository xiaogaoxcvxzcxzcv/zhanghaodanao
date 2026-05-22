/**
 * 登录页
 *
 * 简化版：使用 authVerify IPC 验证 token
 * 开发模式下输入 "dev" 即可登录
 */
import { FormEvent, useState } from "react";
import { BrainCircuit, Loader2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { authVerify } from "@/lib/tauri-ipc";

export function LoginPage() {
  const navigate = useNavigate();
  const [token, setToken] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    const trimmed = token.trim();
    if (!trimmed) {
      setError("请输入授权码");
      return;
    }

    setLoading(true);
    try {
      const status = await authVerify(trimmed);
      if (status.authorized) {
        localStorage.setItem("gangge_token", trimmed);
        toast.success("授权验证成功");
        navigate("/");
      } else {
        setError(status.reason || "授权验证失败");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "验证失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-gray-50">
      <div className="w-full max-w-sm">
        {/* Logo */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-gray-900 text-white">
            <BrainCircuit size={32} />
          </div>
          <h1 className="text-2xl font-bold text-gray-900">账号智慧大脑</h1>
          <p className="mt-2 text-sm text-gray-500">把对标博主变成可调用的 AI 员工</p>
        </div>

        {/* 表单卡片 */}
        <form onSubmit={handleSubmit} className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">授权登录</h2>
          <p className="mt-1 text-sm text-gray-500">输入授权码激活软件（开发模式输入 dev）</p>

          <label className="mt-5 block text-sm font-medium text-gray-700">
            授权码
            <input
              type="password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              placeholder="输入授权码..."
              autoComplete="off"
            />
          </label>

          {error ? (
            <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-600">{error}</p>
          ) : null}

          <button
            type="submit"
            disabled={loading}
            className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-md bg-gray-900 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? <Loader2 className="animate-spin" size={16} /> : null}
            {loading ? "验证中..." : "验证并登录"}
          </button>
        </form>
      </div>
    </main>
  );
}
