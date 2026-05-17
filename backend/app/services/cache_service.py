from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.models.database import CacheEntry


class CacheService:
    def get(self, db: Session, cache_type: str, cache_key: str) -> Any | None:
        entry = self._get_entry(db, cache_type=cache_type, cache_key=cache_key)
        if entry is None or entry.value_json is None:
            return None
        return json.loads(entry.value_json)

    def set(self, db: Session, cache_type: str, cache_key: str, value: Any) -> CacheEntry:
        entry = self._get_entry(db, cache_type=cache_type, cache_key=cache_key)
        if entry is None:
            entry = CacheEntry(cache_type=cache_type, cache_key=cache_key)
            db.add(entry)

        entry.value_json = json.dumps(value, ensure_ascii=False)
        db.commit()
        db.refresh(entry)
        return entry

    def get_or_set(
        self,
        db: Session,
        cache_type: str,
        cache_key: str,
        producer: Callable[[], Any],
    ) -> tuple[Any, bool]:
        existing = self.get(db, cache_type=cache_type, cache_key=cache_key)
        if existing is not None:
            return existing, True

        value = producer()
        self.set(db, cache_type=cache_type, cache_key=cache_key, value=value)
        return value, False

    def _get_entry(self, db: Session, cache_type: str, cache_key: str) -> CacheEntry | None:
        return (
            db.query(CacheEntry)
            .filter(CacheEntry.cache_type == cache_type, CacheEntry.cache_key == cache_key)
            .first()
        )
