from abc import ABC, abstractmethod
from typing import Any


class PlatformAdapter(ABC):
    @abstractmethod
    def collect_product(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Collect raw product data from a platform."""


class ModelProviderAdapter(ABC):
    @abstractmethod
    def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Generate structured text output."""


class ImageProviderAdapter(ABC):
    @abstractmethod
    def generate_image(self, prompt: str, options: dict[str, Any] | None = None) -> dict[str, Any]:
        """Generate image metadata or files."""


class ExportTemplateAdapter(ABC):
    @abstractmethod
    def export(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Export data to a template-specific structure."""


class PromptTemplateAdapter(ABC):
    @abstractmethod
    def render(self, template_key: str, context: dict[str, Any]) -> str:
        """Render a prompt template without hardcoding prompt content."""


class MembershipPolicyAdapter(ABC):
    @abstractmethod
    def evaluate(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Evaluate usage permissions for a request."""
