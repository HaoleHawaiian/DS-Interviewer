from typing import Any, AsyncIterator

import httpx

from app.config import settings


class LLMClient:
    async def embed(self, text: str) -> list[float]:
        raise NotImplementedError

    async def chat_stream(
        self, messages: list[dict[str, str]], system: str | None = None
    ) -> AsyncIterator[str]:
        raise NotImplementedError

    async def chat(self, messages: list[dict[str, str]], system: str | None = None) -> str:
        parts: list[str] = []
        async for chunk in self.chat_stream(messages, system):
            parts.append(chunk)
        return "".join(parts)


class OllamaClient(LLMClient):
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.chat_model = settings.ollama_chat_model
        self.embed_model = settings.ollama_embed_model

    async def embed(self, text: str) -> list[float]:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.embed_model, "prompt": text},
            )
            response.raise_for_status()
            return response.json()["embedding"]

    async def chat_stream(
        self, messages: list[dict[str, str]], system: str | None = None
    ) -> AsyncIterator[str]:
        payload: dict[str, Any] = {
            "model": self.chat_model,
            "messages": messages,
            "stream": True,
        }
        if system:
            payload["system"] = system

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    import json

                    data = json.loads(line)
                    if content := data.get("message", {}).get("content"):
                        yield content


class GroqClient(LLMClient):
    def __init__(self) -> None:
        self.api_key = settings.groq_api_key
        self.chat_model = settings.groq_chat_model

    async def embed(self, text: str) -> list[float]:
        # Groq doesn't provide embeddings; fall back to Ollama for embeddings
        return await OllamaClient().embed(text)

    async def chat_stream(
        self, messages: list[dict[str, str]], system: str | None = None
    ) -> AsyncIterator[str]:
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.chat_model, "messages": full_messages, "stream": True},
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    payload = line[6:]
                    if payload.strip() == "[DONE]":
                        break
                    import json

                    data = json.loads(payload)
                    delta = data.get("choices", [{}])[0].get("delta", {})
                    if content := delta.get("content"):
                        yield content


def get_llm_client() -> LLMClient:
    if settings.llm_provider == "groq" and settings.groq_api_key:
        return GroqClient()
    return OllamaClient()
