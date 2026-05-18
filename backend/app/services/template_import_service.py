from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.database import Category, PackageItem


class TemplateImportService:
    CATEGORY_SHEET_NAME = "类目ID"
    PACKAGE_SHEET_NAME = "包装清单"

    def import_template(
        self,
        db: Session,
        file_path: str | Path,
        platform: str = "temu",
        template_code: str = "non_apparel",
    ) -> dict[str, int]:
        workbook = load_workbook(Path(file_path), read_only=True, data_only=True)
        try:
            self._replace_template_data(db, platform=platform, template_code=template_code)
            category_count = self._import_categories(
                db,
                workbook[self.CATEGORY_SHEET_NAME],
                platform=platform,
                template_code=template_code,
            )
            package_item_count = self._import_package_items(
                db,
                workbook[self.PACKAGE_SHEET_NAME],
                platform=platform,
                template_code=template_code,
            )
            db.commit()
            return {"categories": category_count, "package_items": package_item_count}
        finally:
            workbook.close()

    def list_categories(
        self,
        db: Session,
        platform: str = "temu",
        template_code: str = "non_apparel",
        limit: int = 100,
    ) -> list[Category]:
        return (
            db.query(Category)
            .filter(
                Category.platform == platform,
                Category.template_code == template_code,
                Category.enabled.is_(True),
            )
            .order_by(Category.category_path.asc())
            .limit(limit)
            .all()
        )

    def search_package_items(
        self,
        db: Session,
        query: str,
        platform: str = "temu",
        template_code: str = "non_apparel",
        limit: int = 10,
    ) -> list[PackageItem]:
        candidates = (
            db.query(PackageItem)
            .filter(
                PackageItem.platform == platform,
                PackageItem.template_code == template_code,
                PackageItem.enabled.is_(True),
            )
            .all()
        )
        normalized_query = query.strip().lower()
        query_terms = set(self._split_terms([normalized_query]))
        scored: list[tuple[int, PackageItem]] = []
        for item in candidates:
            haystack = " ".join([item.name, item.unit or "", item.keywords_json or ""]).lower()
            item_terms = set(self._split_terms([item.name, item.unit or "", *(json.loads(item.keywords_json or "[]"))]))
            score = 0
            if normalized_query and normalized_query in haystack:
                score += 10
            score += len(query_terms & item_terms) * 3
            if score > 0 or not normalized_query:
                scored.append((score, item))
        scored.sort(key=lambda row: (-row[0], row[1].name))
        return [item for _, item in scored[:limit]]

    def _replace_template_data(self, db: Session, platform: str, template_code: str) -> None:
        db.execute(delete(Category).where(Category.platform == platform, Category.template_code == template_code))
        db.execute(delete(PackageItem).where(PackageItem.platform == platform, PackageItem.template_code == template_code))

    def _import_categories(self, db: Session, sheet, platform: str, template_code: str) -> int:
        header = [self._cell_text(value) for value in next(sheet.iter_rows(min_row=1, max_row=1, values_only=True))]
        if header[:2] != ["类目ID", "类目树"]:
            raise ValueError(f"invalid category sheet header: {header[:2]}")

        count = 0
        for row in sheet.iter_rows(min_row=2, values_only=True):
            category_id = self._cell_text(row[0])
            category_path = self._cell_text(row[1])
            if not category_id or not category_path:
                continue
            levels = self._split_levels(category_path)
            keywords = self._build_keywords(levels)
            db.add(
                Category(
                    platform=platform,
                    template_code=template_code,
                    category_id=category_id,
                    category_name=levels[-1],
                    category_path=category_path,
                    level_1=levels[0] if len(levels) > 0 else None,
                    level_2=levels[1] if len(levels) > 1 else None,
                    level_3=levels[2] if len(levels) > 2 else None,
                    level_4=levels[3] if len(levels) > 3 else None,
                    level_5=levels[4] if len(levels) > 4 else None,
                    keywords_json=json.dumps(keywords, ensure_ascii=False),
                    enabled=True,
                    is_leaf=True,
                )
            )
            count += 1
        return count

    def _import_package_items(self, db: Session, sheet, platform: str, template_code: str) -> int:
        header = [self._cell_text(value) for value in next(sheet.iter_rows(min_row=1, max_row=1, values_only=True))]
        if header[:3] != ["Vid", "单位", "名称"]:
            raise ValueError(f"invalid package item sheet header: {header[:3]}")

        count = 0
        for row in sheet.iter_rows(min_row=2, values_only=True):
            vid = self._cell_text(row[0])
            unit = self._cell_text(row[1])
            name = self._cell_text(row[2])
            if not vid or not name:
                continue
            keywords = self._build_keywords([name, unit] if unit else [name])
            db.add(
                PackageItem(
                    platform=platform,
                    template_code=template_code,
                    vid=vid,
                    unit=unit or None,
                    name=name,
                    keywords_json=json.dumps(keywords, ensure_ascii=False),
                    enabled=True,
                )
            )
            count += 1
        return count

    def _split_levels(self, category_path: str) -> list[str]:
        return [part.strip() for part in category_path.split(">") if part and part.strip()]

    def _build_keywords(self, values: Iterable[str]) -> list[str]:
        seen: set[str] = set()
        keywords: list[str] = []
        for item in values:
            for token in self._split_terms([item]):
                if token not in seen:
                    seen.add(token)
                    keywords.append(token)
        return keywords

    def _split_terms(self, values: Iterable[str]) -> list[str]:
        tokens: list[str] = []
        for value in values:
            for chunk in str(value).replace(">", " ").replace("/", " ").replace("|", " ").split():
                token = chunk.strip(",.:;()[]{}\"'")
                if token:
                    tokens.append(token.lower())
        return tokens

    def _cell_text(self, value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()
