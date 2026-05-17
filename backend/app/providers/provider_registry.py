from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderCapability:
    provider_key: str
    provider_name: str
    is_free: bool
    is_local: bool
    supports_text: bool
    supports_vision: bool
    supports_image: bool
    supports_embedding: bool


OPENROUTER_FREE_MODELS = [
    {"model_id": "openrouter/free-model-1", "model_type": "text_model"},
    {"model_id": "openrouter/free-model-vision", "model_type": "vision_model"},
]


PROVIDER_CAPABILITIES: dict[str, ProviderCapability] = {
    "mock": ProviderCapability(
        provider_key="mock",
        provider_name="MockProvider",
        is_free=True,
        is_local=True,
        supports_text=True,
        supports_vision=True,
        supports_image=True,
        supports_embedding=True,
    ),
    "ollama": ProviderCapability(
        provider_key="ollama",
        provider_name="OllamaProvider",
        is_free=True,
        is_local=True,
        supports_text=True,
        supports_vision=True,
        supports_image=False,
        supports_embedding=True,
    ),
    "openrouter": ProviderCapability(
        provider_key="openrouter",
        provider_name="OpenRouterProvider",
        is_free=True,
        is_local=False,
        supports_text=True,
        supports_vision=True,
        supports_image=True,
        supports_embedding=False,
    ),
    "groq": ProviderCapability(
        provider_key="groq",
        provider_name="GroqProvider",
        is_free=True,
        is_local=False,
        supports_text=True,
        supports_vision=False,
        supports_image=False,
        supports_embedding=False,
    ),
    "gemini": ProviderCapability(
        provider_key="gemini",
        provider_name="GeminiProvider",
        is_free=True,
        is_local=False,
        supports_text=True,
        supports_vision=True,
        supports_image=True,
        supports_embedding=True,
    ),
    "doubao": ProviderCapability(
        provider_key="doubao",
        provider_name="DoubaoProvider",
        is_free=False,
        is_local=False,
        supports_text=True,
        supports_vision=True,
        supports_image=True,
        supports_embedding=False,
    ),
    "comfyui": ProviderCapability(
        provider_key="comfyui",
        provider_name="ComfyUIProvider",
        is_free=True,
        is_local=True,
        supports_text=False,
        supports_vision=False,
        supports_image=True,
        supports_embedding=False,
    ),
}
