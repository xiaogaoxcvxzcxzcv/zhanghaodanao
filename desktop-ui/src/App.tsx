import { HashRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster } from "sonner";
import { lazy, Suspense } from "react";
import { Loader2 } from "lucide-react";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { AccountPage } from "@/pages/AccountPage";
import { HomePage } from "@/pages/HomePage";
import { SettingsPage } from "@/pages/SettingsPage";

const BloggerDetailPage = lazy(() =>
  import("@/pages/BloggerDetailPage").then((m) => ({ default: m.BloggerDetailPage })),
);

/** 全局 Suspense fallback */
function PageFallback() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-gray-50 text-gray-500">
      <Loader2 className="mr-2 animate-spin" size={18} />
      加载中
    </main>
  );
}

/** 404 页面 */
function NotFoundPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-gray-50">
      <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-gray-100 text-gray-400">
        <span className="text-3xl font-bold">404</span>
      </div>
      <h1 className="text-xl font-semibold text-gray-900">页面不存在</h1>
      <p className="mt-2 text-sm text-gray-500">你访问的页面可能已被移除或暂时不可用。</p>
      <a
        href="/"
        className="mt-6 rounded-md bg-blue-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700"
      >
        返回首页
      </a>
    </main>
  );
}

export default function App() {
  return (
    <HashRouter>
      <ErrorBoundary>
        <Suspense fallback={<PageFallback />}>
          <Routes>
          <Route path="/login" element={<Navigate to="/" replace />} />
          <Route path="/" element={<HomePage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/account/:accountId" element={<AccountPage />} />
          <Route path="/account/:accountId/bloggers" element={<AccountPage />} />
          <Route path="/account/:accountId/brain" element={<AccountPage />} />
          <Route path="/account/:accountId/create" element={<AccountPage />} />
          <Route path="/account/:aid/blogger/:bid" element={<BloggerDetailPage />} />

          {/* 404 兜底 */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </Suspense>
      <Toaster position="top-center" richColors closeButton />
      </ErrorBoundary>
    </HashRouter>
  );
}
