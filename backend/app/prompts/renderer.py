from __future__ import annotations

import json
from pathlib import Path
from string import Formatter
from typing import Any

from sqlalchemy.orm import Session

from app.models.database import PromptTemplate


class PromptRenderer:
    def __init__(self, prompts_root: Path | None = None) -> None:
        self.task_file_map = {
            "product_dna": "product_dna.md",
            "category_match": "category_match.md",
            "fine_operation": "fine_operation.md",
            "title_cn": "title_cn.md",
            "title_en": "title_en.md",
            "title_refine": "title_refine.md",
            "light_mutation_title": "light_mutation_title.md",
            "light_mutation_candidates": "light_mutation_candidates.md",
            "light_mutation_generate": "light_mutation_generate.md",
            "image_strategy": "image_strategy.md",
            "four_grid_prompt": "four_grid_prompt.md",
            "image_main": "image_main.md",
            "image_four_grid_carousel": "image_four_grid_carousel.md",
            "image_four_grid_mutation": "image_four_grid_mutation.md",
            "image_carousel": "image_carousel.md",
            "image_sku": "image_sku.md",
            "image_size": "image_size.md",
            "image_detail_sku": "image_detail_sku.md",
            "image_package": "image_package.md",
            "sku_normalize": "sku_normalize.md",
            "description_package": "description_package.md",
            "export_validation": "export_validation.md",
        }
        self.prompts_root = self._resolve_prompts_root(prompts_root)

    def get_template(self, task_type: str) -> str:
        file_name = self.task_file_map.get(task_type)
        if file_name is None:
            raise ValueError(f"prompt template for task_type {task_type} not found")
        path = self.prompts_root / file_name
        if not path.exists():
            raise ValueError(f"prompt file {file_name} not found")
        return path.read_text(encoding="utf-8")

    def render(self, task_type: str, variables: dict[str, Any]) -> str:
        template = self.get_template(task_type)
        normalized = {key: self._stringify(value) for key, value in variables.items()}
        required_fields = {
            field_name
            for _, field_name, _, _ in Formatter().parse(template)
            if field_name
        }
        missing = sorted(field for field in required_fields if field not in normalized)
        if missing:
            raise ValueError(f"missing prompt variables: {', '.join(missing)}")
        return template.format(**normalized)

    def sync_defaults_to_db(self, db: Session) -> list[PromptTemplate]:
        synced: list[PromptTemplate] = []
        for task_type, file_name in self.task_file_map.items():
            content = (self.prompts_root / file_name).read_text(encoding="utf-8")
            variables = [
                field_name
                for _, field_name, _, _ in Formatter().parse(content)
                if field_name
            ]
            template = (
                db.query(PromptTemplate)
                .filter(PromptTemplate.template_key == task_type)
                .order_by(PromptTemplate.id.desc())
                .first()
            )
            if template is None:
                template = PromptTemplate(
                    template_key=task_type,
                    template_name=task_type.replace("_", " "),
                    scene=task_type,
                    content=content,
                    variables_json=json.dumps(variables),
                    is_active=True,
                )
                db.add(template)
            else:
                template.content = content
                template.variables_json = json.dumps(variables)
                template.is_active = True
            synced.append(template)
        db.commit()
        for template in synced:
            db.refresh(template)
        return synced

    def _stringify(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False)

    def _resolve_prompts_root(self, prompts_root: Path | None) -> Path:
        candidates: list[Path] = []
        if prompts_root is not None:
            candidates.append(prompts_root)

        module_path = Path(__file__).resolve()
        candidates.append(module_path.parents[3] / "prompts")
        candidates.append(module_path.parents[2] / "prompts")

        for candidate in candidates:
            if candidate.exists():
                return candidate

        return candidates[0]
