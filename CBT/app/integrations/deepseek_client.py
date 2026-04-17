from __future__ import annotations

import httpx

from app.config import Settings


class DeepSeekClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def create_chat_completion(
        self,
        *,
        messages: list[dict],
        response_format: dict | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> dict:
        if not self.settings.deepseek_api_key:
            raise RuntimeError("DeepSeek API key is not configured.")

        url = self.settings.deepseek_api_base_url.rstrip("/") + "/chat/completions"
        payload: dict[str, object] = {
            "model": self.settings.deepseek_model_name,
            "messages": messages,
            "stream": False,
            "temperature": temperature if temperature is not None else self.settings.deepseek_temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.settings.deepseek_max_tokens,
        }
        if response_format is not None:
            payload["response_format"] = response_format

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.settings.deepseek_api_key}",
        }
        timeout = httpx.Timeout(self.settings.request_timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        if not isinstance(data, dict):
            raise RuntimeError("DeepSeek response must be a JSON object.")
        return data
