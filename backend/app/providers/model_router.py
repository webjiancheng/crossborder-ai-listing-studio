from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.database import AIGenerationLog, ModelProvider
from app.providers.base_model_provider import BaseModelProvider
from app.providers.mock_provider import MockProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.openrouter_provider import OpenRouterProvider
from app.providers.provider_registry import PROVIDER_CAPABILITIES


class ModelRouter:
    def __init__(self, providers: dict[str, BaseModelProvider] | None = None) -> None:
        self.providers = providers or {
            "mock": MockProvider(),
            "ollama": OllamaProvider(),
            "openrouter": OpenRouterProvider(),
        }
        self.task_model_map = {
            "product_dna": "vision_model",
            "category_match": "embedding_model",
            "fine_operation": "text_model",
            "light_mutation_candidates": "text_model",
            "light_mutation_generate": "text_model",
            "image_strategy": "image_model",
            "four_grid_prompt": "image_model",
        }
        self.savings_mode = {
            "enabled": True,
            "prefer_local": True,
            "prefer_free": True,
            "fallback_provider": "mock",
        }

    def resolve_model_type(self, task_type: str) -> str:
        return self.task_model_map.get(task_type, "text_model")

    def get_provider(self, provider_key: str = "mock") -> BaseModelProvider:
        provider = self.providers.get(provider_key)
        if provider is None:
            raise ValueError(f"provider {provider_key} not found")
        return provider

    def choose_provider_key(self, task_type: str, preferred_provider_key: str | None = None) -> str:
        if preferred_provider_key:
            return preferred_provider_key

        model_type = self.resolve_model_type(task_type)
        if not self.savings_mode.get("enabled", False):
            return self.savings_mode["fallback_provider"]

        candidates = []
        for provider_key in self.providers:
            capability = PROVIDER_CAPABILITIES.get(provider_key)
            if capability is None:
                continue
            if not self._supports_model_type(capability, model_type):
                continue
            score = 0
            if self.savings_mode.get("prefer_local") and capability.is_local:
                score += 2
            if self.savings_mode.get("prefer_free") and capability.is_free:
                score += 1
            if provider_key != "mock":
                score += 1
            candidates.append((score, provider_key))

        if not candidates:
            return self.savings_mode["fallback_provider"]

        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates[0][1]

    def run_task(
        self,
        db: Session,
        task_type: str,
        prompt: str,
        context: dict[str, Any] | None = None,
        provider_key: str | None = None,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        model_type = self.resolve_model_type(task_type)
        provider_key = self.choose_provider_key(task_type, preferred_provider_key=provider_key)
        provider = self.get_provider(provider_key)
        result: dict[str, Any] | None = None
        error_message: str | None = None

        provider_record = self._ensure_provider_record(db, provider_key, model_type)
        try:
            result = provider.generate(model_type=model_type, task_type=task_type, prompt=prompt, context=context)
            status = "success"
            return result
        except Exception as exc:
            status = "error"
            error_message = str(exc)
            raise
        finally:
            db.add(
                AIGenerationLog(
                    provider_id=provider_record.id if provider_record else None,
                    user_id=user_id,
                    scene=task_type,
                    request_payload_json=json.dumps(
                        {"model_type": model_type, "prompt": prompt, "context": context or {}},
                        ensure_ascii=False,
                    ),
                    response_payload_json=json.dumps(result, ensure_ascii=False) if result is not None else None,
                    status=status,
                    error_message=error_message,
                )
            )
            db.commit()

    def _ensure_provider_record(self, db: Session, provider_key: str, model_type: str) -> ModelProvider:
        capability = PROVIDER_CAPABILITIES.get(provider_key)
        provider = (
            db.query(ModelProvider)
            .filter(ModelProvider.provider_key == provider_key)
            .order_by(ModelProvider.id.desc())
            .first()
        )
        if provider is None:
            provider = ModelProvider(
                provider_key=provider_key,
                provider_name=capability.provider_name if capability else provider_key,
                provider_type=model_type,
                config_json=json.dumps({"source": "model_router_default"}, ensure_ascii=False),
                is_free=capability.is_free if capability else False,
                is_local=capability.is_local if capability else False,
                supports_vision=capability.supports_vision if capability else False,
                supports_image=capability.supports_image if capability else False,
                supports_embedding=capability.supports_embedding if capability else False,
                is_enabled=True,
            )
            db.add(provider)
            db.commit()
            db.refresh(provider)
        return provider

    def _supports_model_type(self, capability, model_type: str) -> bool:
        if model_type == "text_model":
            return capability.supports_text
        if model_type == "vision_model":
            return capability.supports_vision
        if model_type == "image_model":
            return capability.supports_image
        if model_type == "embedding_model":
            return capability.supports_embedding
        return False
