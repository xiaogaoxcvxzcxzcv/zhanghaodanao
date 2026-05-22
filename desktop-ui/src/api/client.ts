/**
 * API 请求客户端
 *
 * 基于 axios 封装，所有请求走 /api/v1 前缀
 * 通过 Vite 代理转发到 FastAPI 后端（localhost:18082）
 */
import axios from "axios";
import type { ApiResponse } from "@/api/types";

export const API_BASE_URL = "http://localhost:18082/api/v1";

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

/** 请求拦截器：附加 Authorization 头 */
client.interceptors.request.use(
  (config: import("axios").InternalAxiosRequestConfig) => {
    const token = localStorage.getItem("gangge_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error: unknown) => Promise.reject(error),
);

/** 响应拦截器：统一解包 ApiResponse<T> */
client.interceptors.response.use(
  (response: import("axios").AxiosResponse) => {
    const payload = response.data as ApiResponse<unknown>;
    if (payload && typeof payload === "object" && "code" in payload) {
      if (payload.code !== 0) {
        return Promise.reject(new Error(payload.message || "请求失败"));
      }
      // 解包：调用方直接拿到 data 字段
      response.data = payload.data;
    }
    return response;
  },
  (error: unknown) => {
    const axiosError = error as { response?: { data?: { detail?: string; message?: string } }; message?: string };
    const message =
      axiosError.response?.data?.detail ||
      axiosError.response?.data?.message ||
      axiosError.message ||
      "网络请求失败";
    return Promise.reject(new Error(message));
  },
);

/**
 * 类型安全的 GET 请求
 *
 * 自动解包 ApiResponse<T>，直接返回 data 字段
 */
export async function get<T>(url: string, params?: Record<string, unknown>): Promise<T> {
  const response = await client.get<T>(url, { params });
  return response.data;
}

/**
 * 类型安全的 POST 请求
 */
export async function post<T>(url: string, data?: unknown): Promise<T> {
  const response = await client.post<T>(url, data);
  return response.data;
}

/**
 * 类型安全的 PUT 请求
 */
export async function put<T>(url: string, data?: unknown): Promise<T> {
  const response = await client.put<T>(url, data);
  return response.data;
}

/**
 * 类型安全的 DELETE 请求
 */
export async function del<T>(url: string): Promise<T> {
  const response = await client.delete<T>(url);
  return response.data;
}

/**
 * 兼容旧版 request<T> 调用
 *
 * 推荐使用 get/post/put/del 替代
 */
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const method = (init?.method || "GET").toUpperCase();

  if (method === "GET") {
    return get<T>(path);
  }

  const body = init?.body ? JSON.parse(init.body as string) : undefined;

  if (method === "POST") {
    return post<T>(path, body);
  }
  if (method === "PUT") {
    return put<T>(path, body);
  }
  if (method === "DELETE") {
    return del<T>(path);
  }

  // fallback
  const response = await client.request<T>({ url: path, method, data: body });
  return response.data;
}

export { client };
