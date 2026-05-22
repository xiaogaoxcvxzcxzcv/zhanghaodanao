/**
 * 全局错误边界组件
 *
 * 捕获子组件渲染期间的 JavaScript 错误，显示友好的错误页面，
 * 避免整个应用白屏崩溃。
 */
import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";

interface ErrorBoundaryProps {
  children: ReactNode;
  fallback?: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("[ErrorBoundary] Uncaught error:", error, info.componentStack);
  }

  handleReload = () => {
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <main className="flex min-h-screen flex-col items-center justify-center bg-gray-50 px-4">
          <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-red-50 text-red-400">
            <span className="text-2xl font-bold">!</span>
          </div>
          <h1 className="text-xl font-semibold text-gray-900">页面出错了</h1>
          <p className="mt-2 max-w-md text-center text-sm text-gray-500">
            应用遇到了一个未预期的错误，请尝试刷新页面。如果问题持续出现，请联系开发者。
          </p>
          <pre className="mt-4 max-w-lg overflow-auto rounded-lg bg-gray-100 p-3 text-xs text-gray-600">
            {this.state.error?.message || "未知错误"}
          </pre>
          <button
            type="button"
            onClick={this.handleReload}
            className="mt-6 rounded-md bg-blue-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700"
          >
            刷新页面
          </button>
        </main>
      );
    }

    return this.props.children;
  }
}
