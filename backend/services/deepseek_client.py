"""
DeepSeek API 客户端

支持同步调用和流式调用
"""
import json
import urllib.error
import urllib.request
from collections.abc import Generator
from typing import Any

from services.settings_store import settings_store


class DeepSeekError(RuntimeError):
    """DeepSeek API 调用异常"""
    pass


class DeepSeekClient:
    """DeepSeek API 客户端，支持同步和流式调用"""

    def __init__(self) -> None:
        self.settings = settings_store

    def _headers(self) -> dict[str, str]:
        """获取请求头，包含API Key"""
        settings = self.settings.get()
        api_key = settings.deepseek_api_key.strip()
        if not api_key:
            raise DeepSeekError("DeepSeek API Key 未配置，请先到设置页保存真实 API Key。")
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _endpoint(self) -> str:
        """获取API端点URL"""
        base_url = self.settings.get().deepseek_base_url.rstrip("/")
        return f"{base_url}/chat/completions"

    def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        response_format: dict[str, str] | None = None,
        timeout: int = 90,
    ) -> str:
        """
        同步调用DeepSeek API

        Args:
            messages: 消息列表
            model: 模型名称，默认使用配置中的默认模型
            temperature: 温度参数
            response_format: 响应格式，如 {"type": "json_object"}
            timeout: 超时时间（秒）

        Returns:
            模型返回的文本内容
        """
        settings = self.settings.get()
        payload: dict[str, Any] = {
            "model": model or settings.default_model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if response_format:
            payload["response_format"] = response_format
        data = self._post_json(payload, timeout=timeout)
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise DeepSeekError(f"DeepSeek 响应格式异常：{data}") from exc

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        timeout: int = 180,
    ) -> Generator[str, None, None]:
        """
        流式调用DeepSeek API

        每次yield一个chunk（几个token），适合SSE流式生成

        Args:
            messages: 消息列表
            model: 模型名称，默认使用配置中的默认模型
            temperature: 温度参数
            timeout: 超时时间（秒）

        Yields:
            模型返回的文本片段
        """
        settings = self.settings.get()
        payload = {
            "model": model or settings.default_model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        req = urllib.request.Request(
            self._endpoint(),
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={**self._headers(), "Accept": "text/event-stream"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                for raw_line in response:
                    line = raw_line.decode("utf-8", errors="ignore").strip()
                    if not line or not line.startswith("data:"):
                        continue
                    payload_text = line.removeprefix("data:").strip()
                    if payload_text == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload_text)
                    except json.JSONDecodeError:
                        continue
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    text = delta.get("content")
                    if text:
                        yield text
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise DeepSeekError(f"DeepSeek 请求失败：HTTP {exc.code} {body}") from exc
        except urllib.error.URLError as exc:
            raise DeepSeekError(f"DeepSeek 网络连接失败：{exc.reason}") from exc

    async def async_stream_chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        timeout: int = 180,
    ):
        """
        异步流式调用DeepSeek API（使用httpx）

        适用于FastAPI的异步路由中调用

        Args:
            messages: 消息列表
            model: 模型名称
            temperature: 温度参数
            timeout: 超时时间（秒）

        Yields:
            模型返回的文本片段
        """
        import httpx

        settings = self.settings.get()
        api_key = settings.deepseek_api_key.strip()
        if not api_key:
            raise DeepSeekError("DeepSeek API Key 未配置")

        base_url = settings.deepseek_base_url.rstrip("/")
        url = f"{base_url}/chat/completions"

        payload = {
            "model": model or settings.default_model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }

        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, json=payload, headers=headers) as response:
                if response.status_code != 200:
                    body = await response.aread()
                    raise DeepSeekError(f"DeepSeek 请求失败：HTTP {response.status_code} {body.decode('utf-8', errors='ignore')}")
                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line or not line.startswith("data:"):
                        continue
                    payload_text = line.removeprefix("data:").strip()
                    if payload_text == "[DONE]":
                        break
                    try:
                        chunk = json.loads(payload_text)
                    except json.JSONDecodeError:
                        continue
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    text = delta.get("content")
                    if text:
                        yield text

    def test_connection(self) -> dict[str, Any]:
        """测试API连接是否正常"""
        content = self.chat(
            [
                {"role": "system", "content": "你只返回 JSON。"},
                {"role": "user", "content": '{"ok": true}'},
            ],
            temperature=0,
            timeout=30,
        )
        return {"ok": True, "sample": content[:120]}

    def _post_json(self, payload: dict[str, Any], timeout: int) -> dict[str, Any]:
        """发送POST请求并返回JSON响应"""
        req = urllib.request.Request(
            self._endpoint(),
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=self._headers(),
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise DeepSeekError(f"DeepSeek 请求失败：HTTP {exc.code} {body}") from exc
        except urllib.error.URLError as exc:
            raise DeepSeekError(f"DeepSeek 网络连接失败：{exc.reason}") from exc
        except json.JSONDecodeError as exc:
            raise DeepSeekError("DeepSeek 返回了无法解析的 JSON。") from exc


deepseek_client = DeepSeekClient()
