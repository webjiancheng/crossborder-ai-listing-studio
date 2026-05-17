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
            "image_main": "image_model",
            "image_carousel": "image_model",
        }
        self.savings_mode = {
            "enabled": True,
            "prefer_local": True,
            "prefer_free": True,
            "fallback_provider": "mock",
            "skip_deep_mutation": True,
            "skip_full_auto_image": True,
        }

    def resolve_model_type(self, task_type: str) -> str:
        return self.task_model_map.get(task_type, "text_model")

    def get_provider(self, provider_key: str = "mock") -> BaseModelProvider:
        provider = self.providers.get(provider_key)
        if provider is None:
            raise ValueError(f"provider {provider_key} not found")
        return provider

    def choose_provider_key(self, task_type: str, preferred_provider_key: str | None = None) -> str:
        return self.get_provider_chain(task_type, preferred_provider_key=preferred_provider_key)[0]

    def get_provider_chain(self, task_type: str, preferred_provider_key: str | None = None) -> list[str]:
        model_type = self.resolve_model_type(task_type)
        ordered: list[tuple[int, str]] = []
        savings_enabled = bool(self.savings_mode.get("enabled", True))

        if preferred_provider_key:
            ordered.append((100, preferred_provider_key))

        for provider_key in self.providers:
            capability = PROVIDER_CAPABILITIES.get(provider_key)
            if capability is None:
                continue
            if not self._supports_model_type(capability, model_type):
                continue
            score = 0
            if provider_key == preferred_provider_key:
                score += 100
            if savings_enabled and self.savings_mode.get("prefer_local") and capability.is_local:
                score += 2
            if savings_enabled and self.savings_mode.get("prefer_free") and capability.is_free:
                score += 1
            if provider_key != "mock":
                score += 1
            ordered.append((score, provider_key))

        if not ordered:
            return [self.savings_mode["fallback_provider"]]

        ordered.sort(key=lambda item: item[0], reverse=True)
        seen: list[str] = []
        for _, provider_key in ordered:
            if provider_key not in seen:
                seen.append(provider_key)
        if self.savings_mode["fallback_provider"] not in seen:
            seen.append(self.savings_mode["fallback_provider"])
        return seen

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
        provider_chain = self.get_provider_chain(task_type, preferred_provider_key=provider_key)
        last_error: Exception | None = None

        for attempt_provider_key in provider_chain:
            provider = self.get_provider(attempt_provider_key)
            result: dict[str, Any] | None = None
            error_message: str | None = None
            provider_record = self._ensure_provider_record(db, attempt_provider_key, model_type)
            try:
                result = provider.generate(model_type=model_type, task_type=task_type, prompt=prompt, context=context)
                self._log_generation(
                    db,
                    provider_record=provider_record,
                    user_id=user_id,
                    scene=task_type,
                    model_type=model_type,
                    prompt=prompt,
                    context=context or {},
                    result=result,
                    status="success",
                    error_message=None,
                )
                result.setdefault("provider", attempt_provider_key)
                result["fallback_used"] = attempt_provider_key != provider_chain[0]
                return result
            except Exception as exc:
                last_error = exc
                error_message = str(exc)
                self._log_generation(
                    db,
                    provider_record=provider_record,
                    user_id=user_id,
                    scene=task_type,
                    model_type=model_type,
                    prompt=prompt,
                    context=context or {},
                    result=None,
                    status="error",
                    error_message=error_message,
                )
                continue

        if last_error is not None:
            raise last_error
        raise ValueError("no provider available")

    def test_provider(
        self,
        db: Session,
        *,
        provider_key: str,
        task_type: str,
        prompt: str,
        context: dict[str, Any] | None = None,
        model_type: str | None = None,
        savings_mode: bool = True,
    ) -> dict[str, Any]:
        original_savings_mode = dict(self.savings_mode)
        self.savings_mode["enabled"] = savings_mode
        try:
            resolved_type = model_type or self.resolve_model_type(task_type)
            provider_chain = self.get_provider_chain(task_type, preferred_provider_key=provider_key)
            try:
                result = self.run_task(
                    db=db,
                    task_type=task_type,
                    prompt=prompt,
                    context=context,
                    provider_key=provider_key,
                )
            except Exception as exc:
                return {
                    "provider_key": provider_key,
                    "resolved_provider_key": provider_chain[0],
                    "model_type": resolved_type,
                    "fallback_used": False,
                    "savings_mode": savings_mode,
                    "success": False,
                    "response_preview": {"error": str(exc)},
                }
            return {
                "provider_key": provider_key,
                "resolved_provider_key": result.get("provider", provider_chain[0]),
                "model_type": resolved_type,
                "fallback_used": bool(result.get("fallback_used", False)),
                "savings_mode": savings_mode,
                "success": True,
                "response_preview": self._sanitize_response_preview(result),
            }
        finally:
            self.savings_mode = original_savings_mode

    def _log_generation(
        self,
        db: Session,
        *,
        provider_record: ModelProvider,
        user_id: int | None,
        scene: str,
        model_type: str,
        prompt: str,
        context: dict[str, Any],
        result: dict[str, Any] | None,
        status: str,
        error_message: str | None,
    ) -> None:
        db.add(
            AIGenerationLog(
                provider_id=provider_record.id if provider_record else None,
                user_id=user_id,
                scene=scene,
                request_payload_json=json.dumps(
                    {"model_type": model_type, "prompt": prompt, "context": self._sanitize_context(context)},
                    ensure_ascii=False,
                ),
                response_payload_json=json.dumps(self._sanitize_response_preview(result), ensure_ascii=False)
                if result is not None
                else None,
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
                base_url=None,
                api_key=None,
                model_name=None,
                config_json=json.dumps({"source": "model_router_default"}, ensure_ascii=False),
                is_free=capability.is_free if capability else False,
                is_local=capability.is_local if capability else False,
                supports_text=capability.supports_text if capability else True,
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

    def _sanitize_context(self, context: dict[str, Any]) -> dict[str, Any]:
        return self._sanitize_value(context)

    def _sanitize_response_preview(self, result: dict[str, Any] | None) -> dict[str, Any]:
        if not result:
            return {}
        return self._sanitize_value(result)

    def _sanitize_value(self, value: Any, key_hint: str | None = None) -> Any:
        if key_hint and ("api_key" in key_hint.lower() or key_hint.lower() == "authorization"):
            return "***masked***"
        if isinstance(value, dict):
            return {key: self._sanitize_value(item, key_hint=key) for key, item in value.items()}
        if isinstance(value, list):
            return [self._sanitize_value(item, key_hint=key_hint) for item in value]
        return value
