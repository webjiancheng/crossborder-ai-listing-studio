from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypeVar

from app.adapters.base import ExportTemplateAdapter, ModelProviderAdapter, PlatformAdapter, PromptAdapter
from app.adapters.platform import MockPlatformAdapter, SheinAdapter, TemuAdapter


class PluginNotFoundError(KeyError):
    pass


TPlatform = TypeVar("TPlatform", bound=PlatformAdapter)
TExport = TypeVar("TExport", bound=ExportTemplateAdapter)
TModel = TypeVar("TModel", bound=ModelProviderAdapter)
TPrompt = TypeVar("TPrompt", bound=PromptAdapter)


@dataclass
class PluginRegistry:
    platforms: dict[str, PlatformAdapter] = field(default_factory=dict)
    export_templates: dict[str, ExportTemplateAdapter] = field(default_factory=dict)
    model_providers: dict[str, ModelProviderAdapter] = field(default_factory=dict)
    prompts: dict[str, PromptAdapter] = field(default_factory=dict)

    def register_platform(self, adapter: PlatformAdapter) -> None:
        self.platforms[adapter.adapter_key] = adapter

    def get_platform(self, adapter_key: str) -> PlatformAdapter:
        adapter = self.platforms.get(adapter_key)
        if adapter is None:
            raise PluginNotFoundError(f"platform adapter not found: {adapter_key}")
        return adapter

    def register_export_template(self, adapter: ExportTemplateAdapter) -> None:
        self.export_templates[adapter.adapter_key] = adapter

    def get_export_template(self, adapter_key: str) -> ExportTemplateAdapter:
        adapter = self.export_templates.get(adapter_key)
        if adapter is None:
            raise PluginNotFoundError(f"export template adapter not found: {adapter_key}")
        return adapter

    def register_model_provider(self, adapter: ModelProviderAdapter) -> None:
        self.model_providers[adapter.adapter_key] = adapter

    def get_model_provider(self, adapter_key: str) -> ModelProviderAdapter:
        adapter = self.model_providers.get(adapter_key)
        if adapter is None:
            raise PluginNotFoundError(f"model provider adapter not found: {adapter_key}")
        return adapter

    def register_prompt(self, adapter: PromptAdapter) -> None:
        self.prompts[adapter.adapter_key] = adapter

    def get_prompt(self, adapter_key: str) -> PromptAdapter:
        adapter = self.prompts.get(adapter_key)
        if adapter is None:
            raise PluginNotFoundError(f"prompt adapter not found: {adapter_key}")
        return adapter


def create_default_registry() -> PluginRegistry:
    registry = PluginRegistry()
    registry.register_platform(TemuAdapter())
    registry.register_platform(SheinAdapter())
    registry.register_platform(MockPlatformAdapter())
    return registry

