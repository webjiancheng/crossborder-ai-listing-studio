from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseModelProvider(ABC):
    provider_key: str = ""
    supported_model_types: tuple[str, ...] = ()

    @abstractmethod
    def generate(
        self,
        model_type: str,
        task_type: str,
        prompt: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Generate structured output for the given task."""

