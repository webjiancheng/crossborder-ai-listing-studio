from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class PlatformAdapter(ABC):
    adapter_key: str

    @abstractmethod
    def normalize_product_source(self, source: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


class ExportTemplateAdapter(ABC):
    adapter_key: str

    @abstractmethod
    def supported_platform(self) -> str:
        raise NotImplementedError


class ModelProviderAdapter(ABC):
    adapter_key: str

    @abstractmethod
    def provider_key(self) -> str:
        raise NotImplementedError


class PromptAdapter(ABC):
    adapter_key: str

    @abstractmethod
    def render(self, template_key: str, variables: dict[str, Any]) -> str:
        raise NotImplementedError


class MembershipPolicyAdapter(ABC):
    adapter_key: str

    @abstractmethod
    def map_usage_type(self, usage_type: str) -> str:
        raise NotImplementedError

