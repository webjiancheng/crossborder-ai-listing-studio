from __future__ import annotations

from typing import Any

from app.adapters.base import PlatformAdapter


class TemuAdapter(PlatformAdapter):
    adapter_key = "temu"

    def normalize_product_source(self, source: dict[str, Any]) -> dict[str, Any]:
        return dict(source)


class SheinAdapter(PlatformAdapter):
    adapter_key = "shein"

    def normalize_product_source(self, source: dict[str, Any]) -> dict[str, Any]:
        return dict(source)


class MockPlatformAdapter(PlatformAdapter):
    adapter_key = "mock"

    def normalize_product_source(self, source: dict[str, Any]) -> dict[str, Any]:
        return dict(source)

