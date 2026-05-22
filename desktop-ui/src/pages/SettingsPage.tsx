import {
  ArrowLeft,
  Database,
  FolderOpen,
  Info,
  KeyRound,
  Loader2,
  Save,
  SlidersHorizontal,
  Trash2,
  CheckCircle2,
  XCircle,
  Download,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { getSettings, testAiConnection, testAsrConnection, updateSettings } from "@/api/settings";
import type { AppSettings } from "@/api/types";

const APP_VERSION = "0.1.0";

export function SettingsPage() {
  const navigate = useNavigate();
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("https://api.deepseek.com");
  const [model, setModel] = useState("deepseek-v4-pro");
  const [asrApiKey, setAsrApiKey] = useState("");
  const [asrBaseUrl, setAsrBaseUrl] = useState("https://api.openai.com/v1");
  const [asrModel, setAsrModel] = useState("whisper-1");
  const [asrLanguage, setAsrLanguage] = useState("zh");
  const [asrMaxFileMb, setAsrMaxFileMb] = useState(24);
  const [commentLimitDefault, setCommentLimitDefault] = useState(100);
  const [commentLimitBurst, setCommentLimitBurst] = useState(300);
  const [commentLimitLowEngagement, setCommentLimitLowEngagement] = useState(30);
  const [minLikes, setMinLikes] = useState(1000);
  const [burstLikes, setBurstLikes] = useState(10000);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testingAsr, setTestingAsr] = useState(false);
  const [testResult, setTestResult] = useState<"ok" | "fail" | null>(null);
  const [asrTestResult, setAsrTestResult] = useState<"ok" | "fail" | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getSettings()
      .then((s) => {
        setSettings(s);
        setBaseUrl(s.deepseek_base_url);
        setModel(s.default_model);
        setAsrBaseUrl(s.asr_base_url);
        setAsrModel(s.asr_model);
        setAsrLanguage(s.asr_language);
        setAsrMaxFileMb(s.asr_max_file_mb);
        setCommentLimitDefault(s.comment_limit_default);
        setCommentLimitBurst(s.comment_limit_burst);
        setCommentLimitLowEngagement(s.comment_limit_low_engagement);
        setMinLikes(s.collect_min_likes);
        setBurstLikes(s.collect_burst_likes);
      })
      .catch((error) => toast.error(error instanceof Error ? error.message : "设置加载失败"))
      .finally(() => setLoading(false));
  }, []);

  async function handleSave() {
    setSaving(true);
    try {
      const updated = await updateSettings({
        deepseek_api_key: apiKey.trim() || undefined,
        deepseek_base_url: baseUrl.trim() || undefined,
        default_model: model,
        asr_provider: "openai_compatible",
        asr_api_key: asrApiKey.trim() || undefined,
        asr_base_url: asrBaseUrl.trim() || undefined,
        asr_model: asrModel.trim() || undefined,
        asr_language: asrLanguage.trim() || "zh",
        asr_max_file_mb: asrMaxFileMb,
        comment_limit_default: commentLimitDefault,
        comment_limit_burst: commentLimitBurst,
        comment_limit_low_engagement: commentLimitLowEngagement,
        collect_min_likes: minLikes,
        collect_burst_likes: burstLikes,
      });
      setSettings(updated);
      setApiKey("");
      setAsrApiKey("");
      setTestResult(null);
      setAsrTestResult(null);
      toast.success("设置已保存");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "保存失败");
    } finally {
      setSaving(false);
    }
  }

  async function handleTestAi() {
    setTesting(true);
    setTestResult(null);
    try {
      await testAiConnection();
      setTestResult("ok");
      toast.success("DeepSeek 连接成功");
    } catch (error) {
      setTestResult("fail");
      toast.error(error instanceof Error ? error.message : "DeepSeek 连接失败");
    } finally {
      setTesting(false);
    }
  }

  async function handleTestAsr() {
    setTestingAsr(true);
    setAsrTestResult(null);
    try {
      await testAsrConnection();
      setAsrTestResult("ok");
      toast.success("ASR 连接成功");
    } catch (error) {
      setAsrTestResult("fail");
      toast.error(error instanceof Error ? error.message : "ASR 连接失败");
    } finally {
      setTestingAsr(false);
    }
  }

  function handleClearCache() {
    const confirmed = window.confirm("确定清理缓存数据吗？此操作不可恢复。");
    if (!confirmed) return;
    toast.info("缓存清理功能将在后续版本提供");
  }

  function handleExportData() {
    toast.info("数据导出功能将在后续版本提供");
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-gray-50">
        <header className="border-b border-gray-200 bg-white">
          <div className="mx-auto flex h-16 max-w-5xl items-center px-5">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="返回"
                title="返回"
                onClick={() => navigate(-1)}
                className="flex h-9 w-9 items-center justify-center rounded-md text-gray-500 transition hover:bg-gray-100 hover:text-gray-900"
              >
                <ArrowLeft size={18} />
              </button>
              <h1 className="text-base font-semibold text-gray-900">设置</h1>
            </div>
          </div>
        </header>
        <div className="flex h-[480px] items-center justify-center text-gray-500">
          <Loader2 className="mr-2 animate-spin" size={18} />
          加载设置
        </div>
      </main>
    );
  }

  const hasApiKey = settings?.has_deepseek_api_key ?? false;
  const hasAsrApiKey = settings?.has_asr_api_key ?? false;

  return (
    <main className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-5">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="返回"
              title="返回"
              onClick={() => navigate(-1)}
              className="flex h-9 w-9 items-center justify-center rounded-md text-gray-500 transition hover:bg-gray-100 hover:text-gray-900"
            >
              <ArrowLeft size={18} />
            </button>
            <h1 className="text-base font-semibold text-gray-900">设置</h1>
          </div>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Save size={16} />
            {saving ? "保存中..." : "保存"}
          </button>
        </div>
      </header>

      <section className="mx-auto max-w-5xl space-y-5 px-5 py-6">
        {/* ===== AI 配置区 ===== */}
        <SettingsSection icon={KeyRound} title="AI 配置" description="配置 DeepSeek AI 引擎的访问参数" iconClass="bg-purple-50 text-purple-600">
          <label className="block text-sm font-medium text-gray-700">
            DeepSeek API Key
            <div className="mt-2 flex gap-2">
              <input
                type="password"
                value={apiKey}
                onChange={(event) => setApiKey(event.target.value)}
                className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder={hasApiKey ? "已设置，留空表示不修改" : "输入你的 DeepSeek API Key"}
              />
            </div>
          </label>
          {hasApiKey && !apiKey && (
            <p className="mt-2 flex items-center gap-1.5 text-xs text-green-600">
              <CheckCircle2 size={13} />
              API Key 已配置
            </p>
          )}
          <label className="mt-4 block text-sm font-medium text-gray-700">
            API Base URL
            <input
              value={baseUrl}
              onChange={(event) => setBaseUrl(event.target.value)}
              className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              placeholder="https://api.deepseek.com"
            />
          </label>
          <label className="mt-4 block text-sm font-medium text-gray-700">
            默认模型
            <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
              {[
                { value: "deepseek-v4-pro", label: "V4-Pro", desc: "深度分析" },
                { value: "deepseek-v4-flash", label: "V4-Flash", desc: "快速生成" },
                { value: "deepseek-chat", label: "Chat", desc: "通用对话" },
                { value: "deepseek-reasoner", label: "Reasoner", desc: "深度推理" },
              ].map((item) => (
                <button
                  key={item.value}
                  type="button"
                  onClick={() => setModel(item.value)}
                  className={`rounded-md border px-3 py-2 text-left transition ${
                    model === item.value
                      ? "border-purple-600 bg-purple-50 text-purple-700"
                      : "border-gray-200 text-gray-600 hover:bg-gray-50"
                  }`}
                >
                  <span className="text-sm font-medium">{item.label}</span>
                  <span className="mt-0.5 block text-xs opacity-70">{item.desc}</span>
                </button>
              ))}
            </div>
          </label>
          <div className="mt-4 flex items-center gap-3">
            <button
              type="button"
              onClick={handleTestAi}
              disabled={testing}
              className="inline-flex items-center gap-2 rounded-md border border-gray-200 px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {testing ? <Loader2 className="animate-spin" size={14} /> : null}
              {testing ? "测试中..." : "测试连接"}
            </button>
            {testResult === "ok" && (
              <span className="flex items-center gap-1 text-sm text-green-600">
                <CheckCircle2 size={15} /> 连接成功
              </span>
            )}
            {testResult === "fail" && (
              <span className="flex items-center gap-1 text-sm text-red-600">
                <XCircle size={15} /> 连接失败，请检查 API Key 和 Base URL
              </span>
            )}
          </div>
        </SettingsSection>

        {/* ===== 语音转文字配置区 ===== */}
        <SettingsSection
          icon={KeyRound}
          title="语音转文字"
          description="配置视频下载后的云端 ASR 转写服务"
          iconClass="bg-blue-50 text-blue-600"
        >
          <label className="block text-sm font-medium text-gray-700">
            ASR API Key
            <input
              type="password"
              value={asrApiKey}
              onChange={(event) => setAsrApiKey(event.target.value)}
              className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              placeholder={hasAsrApiKey ? "已设置，留空表示不修改" : "输入云端 ASR API Key"}
            />
          </label>
          {hasAsrApiKey && !asrApiKey && (
            <p className="mt-2 flex items-center gap-1.5 text-xs text-green-600">
              <CheckCircle2 size={13} />
              ASR API Key 已配置
            </p>
          )}
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <label className="block text-sm font-medium text-gray-700">
              API Base URL
              <input
                value={asrBaseUrl}
                onChange={(event) => setAsrBaseUrl(event.target.value)}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder="https://api.openai.com/v1"
              />
            </label>
            <label className="block text-sm font-medium text-gray-700">
              模型
              <input
                value={asrModel}
                onChange={(event) => setAsrModel(event.target.value)}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder="whisper-1"
              />
            </label>
            <label className="block text-sm font-medium text-gray-700">
              语言
              <input
                value={asrLanguage}
                onChange={(event) => setAsrLanguage(event.target.value)}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                placeholder="zh"
              />
            </label>
            <label className="block text-sm font-medium text-gray-700">
              单文件上限 MB
              <input
                type="number"
                value={asrMaxFileMb}
                min={1}
                max={100}
                onChange={(event) => setAsrMaxFileMb(Math.max(1, Number(event.target.value) || 1))}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </label>
          </div>
          <div className="mt-4 flex items-center gap-3">
            <button
              type="button"
              onClick={handleTestAsr}
              disabled={testingAsr}
              className="inline-flex items-center gap-2 rounded-md border border-gray-200 px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {testingAsr ? <Loader2 className="animate-spin" size={14} /> : null}
              {testingAsr ? "测试中..." : "测试 ASR"}
            </button>
            {asrTestResult === "ok" && (
              <span className="flex items-center gap-1 text-sm text-green-600">
                <CheckCircle2 size={15} /> 连接成功
              </span>
            )}
            {asrTestResult === "fail" && (
              <span className="flex items-center gap-1 text-sm text-red-600">
                <XCircle size={15} /> 连接失败，请检查 API Key 和 Base URL
              </span>
            )}
          </div>
        </SettingsSection>

        {/* ===== 采集配置区 ===== */}
        <SettingsSection icon={SlidersHorizontal} title="采集配置" description="设置默认的博主视频筛选规则">
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block text-sm font-medium text-gray-700">
              最低点赞数（低于此值标记筛除）
              <input
                type="number"
                value={minLikes}
                min={0}
                onChange={(event) => setMinLikes(Math.max(0, Number(event.target.value) || 0))}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </label>
            <label className="block text-sm font-medium text-gray-700">
              爆款阈值（高于此值标记爆款）
              <input
                type="number"
                value={burstLikes}
                min={minLikes}
                onChange={(event) => setBurstLikes(Math.max(minLikes, Number(event.target.value) || 0))}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </label>
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <label className="block text-sm font-medium text-gray-700">
              默认评论数
              <input
                type="number"
                value={commentLimitDefault}
                min={1}
                max={1000}
                onChange={(event) => setCommentLimitDefault(Math.max(1, Number(event.target.value) || 1))}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </label>
            <label className="block text-sm font-medium text-gray-700">
              爆款评论数
              <input
                type="number"
                value={commentLimitBurst}
                min={commentLimitDefault}
                max={3000}
                onChange={(event) => setCommentLimitBurst(Math.max(commentLimitDefault, Number(event.target.value) || commentLimitDefault))}
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </label>
            <label className="block text-sm font-medium text-gray-700">
              低互动评论数
              <input
                type="number"
                value={commentLimitLowEngagement}
                min={1}
                max={commentLimitDefault}
                onChange={(event) =>
                  setCommentLimitLowEngagement(Math.max(1, Math.min(commentLimitDefault, Number(event.target.value) || 1)))
                }
                className="mt-2 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </label>
          </div>
          <p className="mt-3 text-xs text-gray-500">
            采集博主视频时，点赞数低于「最低点赞数」的视频将被自动筛除；高于「爆款阈值」的视频将被标记为爆款内容。
          </p>
        </SettingsSection>

        {/* ===== 数据管理区 ===== */}
        <SettingsSection icon={Database} title="数据管理" description="管理本地数据存储和缓存">
          <label className="block text-sm font-medium text-gray-700">
            数据目录
            <div className="mt-2 flex items-center gap-2">
              <input
                readOnly
                value="data/accounts/{account_id}/brain.db"
                className="flex-1 rounded-md border border-gray-300 bg-gray-50 px-3 py-2 text-sm text-gray-500"
              />
              <button
                type="button"
                className="inline-flex items-center gap-1.5 rounded-md border border-gray-200 px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
                title="打开数据目录（开发模式）"
                onClick={() => toast.info("请在文件管理器中手动打开 data/ 目录")}
              >
                <FolderOpen size={14} />
                打开
              </button>
            </div>
          </label>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleClearCache}
              className="inline-flex items-center gap-1.5 rounded-md border border-red-200 px-3 py-2 text-sm font-medium text-red-600 transition hover:bg-red-50"
            >
              <Trash2 size={14} />
              清理缓存
            </button>
            <button
              type="button"
              onClick={handleExportData}
              className="inline-flex items-center gap-1.5 rounded-md border border-gray-200 px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
            >
              <Download size={14} />
              导出数据
            </button>
          </div>
        </SettingsSection>

        {/* ===== 关于区 ===== */}
        <SettingsSection icon={Info} title="关于" description="版本信息和更新">
          <div className="space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">应用版本</span>
              <span className="font-medium text-gray-900">v{APP_VERSION}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">后端 API</span>
              <span className="font-medium text-gray-900">http://localhost:18082</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">技术栈</span>
              <span className="font-medium text-gray-900">Tauri 2 + React 19 + FastAPI</span>
            </div>
            <button
              type="button"
              onClick={() => toast.info("当前已是最新版本")}
              className="mt-2 rounded-md border border-gray-200 px-3 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
            >
              检查更新
            </button>
          </div>
        </SettingsSection>
      </section>
    </main>
  );
}

function SettingsSection({
  icon: Icon,
  title,
  description,
  children,
  iconClass = "bg-gray-100 text-gray-700",
}: {
  icon: LucideIcon;
  title: string;
  description?: string;
  children: ReactNode;
  iconClass?: string;
}) {
  return (
    <section className="rounded-lg border border-gray-200 bg-white p-5">
      <div className="mb-4 flex items-center gap-3">
        <div className={`flex h-9 w-9 items-center justify-center rounded-lg ${iconClass}`}>
          <Icon size={18} />
        </div>
        <div>
          <h2 className="text-base font-semibold text-gray-900">{title}</h2>
          {description ? <p className="mt-0.5 text-xs text-gray-500">{description}</p> : null}
        </div>
      </div>
      {children}
    </section>
  );
}
