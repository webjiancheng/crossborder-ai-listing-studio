from __future__ import annotations

from typing import Any

from app.providers.base_model_provider import BaseModelProvider
from app.providers.mock_ai_provider import MockAIProvider


class MockProvider(BaseModelProvider):
    provider_key = "mock"
    supported_model_types = ("text_model", "vision_model", "image_model", "embedding_model")

    def __init__(self) -> None:
        self.text_provider = MockAIProvider()

    def generate(
        self,
        model_type: str,
        task_type: str,
        prompt: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        context = context or {}
        if model_type in {"text_model", "vision_model"}:
            return self.text_provider.generate_text(prompt=prompt, context=context)
        if model_type == "image_model":
            return {
                "task_type": task_type,
                "prompt": prompt,
                "image_path": None,
                "provider": self.provider_key,
            }
        if model_type == "embedding_model":
            text = str(context.get("text") or prompt)
            return {
                "task_type": task_type,
                "embedding": [float(len(text)), float(len(text.split()))],
                "provider": self.provider_key,
            }
        raise ValueError(f"unsupported model_type {model_type}")

