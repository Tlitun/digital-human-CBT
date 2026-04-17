from __future__ import annotations

import json

from app.agents.base import ModelAdapterError
from app.integrations.deepseek_client import DeepSeekClient


class DeepSeekModelAdapter:
    def __init__(self, client: DeepSeekClient, model_name: str) -> None:
        self.client = client
        self.model_name = model_name

    async def generate_json(self, *, agent_name: str, prompt: str, payload: dict) -> dict:
        system_prompt = (
            f"{prompt}\n"
            "Return only a valid JSON object. Do not wrap it in Markdown. "
            "Use keys that match the task and keep values concise."
        )
        user_payload = json.dumps(
            {
                "agent_name": agent_name,
                "model_hint": self.model_name,
                "payload": payload,
            },
            ensure_ascii=False,
        )
        data = await self.client.create_chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_payload},
            ],
            response_format={"type": "json_object"},
        )
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ModelAdapterError("DeepSeek did not return any completion choices.")
        message = choices[0].get("message", {})
        candidate = message.get("content")
        if isinstance(candidate, dict):
            return candidate
        if isinstance(candidate, str):
            try:
                candidate = json.loads(candidate)
            except json.JSONDecodeError as exc:
                raise ModelAdapterError("Model did not return structured JSON.") from exc
        if not isinstance(candidate, dict):
            raise ModelAdapterError("Model response is not a JSON object.")
        return candidate
