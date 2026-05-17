from __future__ import annotations

import re
from typing import Any

from app.providers.adapters import ModelProviderAdapter


class MockAIProvider(ModelProviderAdapter):
    def generate_text(self, prompt: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        context = context or {}
        title = str(context.get("raw_title") or "").strip()
        description = str(context.get("raw_description") or "").strip()
        sku_blob = " ".join(
            [
                str(context.get("raw_skus_json") or ""),
                str(context.get("raw_attributes_json") or ""),
            ]
        )
        combined = " ".join(part for part in [title, description, sku_blob] if part)
        keywords = self._extract_keywords(combined)
        colors = self._extract_word_matches(
            combined.lower(),
            ["black", "white", "blue", "red", "green", "pink", "gold", "silver"],
        )
        sizes = self._extract_size_matches(combined.lower())

        product_name = title or "Unknown Product"
        product_type = keywords[0] if keywords else "general"
        main_usage = keywords[1] if len(keywords) > 1 else product_type

        return {
            "product_identity": {
                "product_name": product_name,
                "product_type": product_type,
                "main_usage": main_usage,
            },
            "visual_attributes": {
                "shape": "unknown",
                "colors": colors,
                "material_guess": [],
                "visible_quantity": "",
                "scene": [],
            },
            "text_attributes": {
                "raw_keywords": keywords,
                "function_words": keywords[:3],
                "scene_words": [],
                "material_words": [],
            },
            "sku_attributes": {
                "colors": colors,
                "sizes": sizes,
                "quantity_options": self._extract_quantities(combined),
                "style_options": [],
            },
            "category_keywords": keywords[:5],
            "title_facts": [title] if title else [],
            "image_prompt_facts": colors,
            "sku_facts": [sku_blob] if sku_blob.strip() else [],
            "risk_flags": [],
            "confidence_scores": {
                "title": 0.8 if title else 0.2,
                "sku": 0.7 if sku_blob.strip() else 0.2,
            },
            "evidence_sources": {
                "title": title,
                "description": description,
                "sku_blob": sku_blob,
                "prompt": prompt,
            },
        }

    def _extract_keywords(self, text: str) -> list[str]:
        words = re.findall(r"[A-Za-z0-9]+", text.lower())
        seen: list[str] = []
        for word in words:
            if len(word) < 3:
                continue
            if word not in seen:
                seen.append(word)
            if len(seen) >= 10:
                break
        return seen

    def _extract_word_matches(self, text: str, candidates: list[str]) -> list[str]:
        tokens = set(re.findall(r"\b[a-z0-9]+\b", text))
        return [candidate for candidate in candidates if candidate in tokens]

    def _extract_size_matches(self, text: str) -> list[str]:
        tokens = re.findall(r"\b(?:xs|s|m|l|xl|xxl)\b", text)
        return list(dict.fromkeys(tokens))

    def _extract_quantities(self, text: str) -> list[str]:
        quantities = re.findall(r"\b\d+\s?(?:pc|pcs|pack|set)\b", text.lower())
        return list(dict.fromkeys(quantities))
