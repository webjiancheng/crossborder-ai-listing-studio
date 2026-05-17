from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import Task

TaskHandler = Callable[[dict[str, Any]], Any]
AsyncTaskHandler = Callable[[dict[str, Any]], Awaitable[Any]]


class TaskService:
    VALID_TASK_TYPES = {
        "product_analyze",
        "category_match",
        "fine_operation",
        "light_mutation_candidates",
        "light_mutation_generate",
        "four_grid_generate",
        "four_grid_split",
        "export_excel",
    }
    VALID_STATUSES = {"pending", "running", "success", "failed", "cancelled", "retrying"}

    def create_task(
        self,
        db: Session,
        task_type: str,
        payload: dict[str, Any] | None = None,
        *,
        dedupe_key: str | None = None,
    ) -> Task:
        self._validate_task_type(task_type)
        task = Task(
            task_type=task_type,
            status="pending",
            dedupe_key=dedupe_key,
            payload_json=json.dumps(payload or {}, ensure_ascii=False),
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    def execute_task(self, db: Session, task_id: int, handler: TaskHandler) -> Task:
        task = self._require_task(db, task_id)
        self._transition(db, task, "running")

        try:
            payload = json.loads(task.payload_json or "{}")
            result = handler(payload)
        except Exception as exc:
            task.error_message = exc.message if isinstance(exc, AppError) else str(exc)
            task.result_json = None
            self._transition(db, task, "failed")
            return task

        task.result_json = json.dumps(result, ensure_ascii=False)
        task.error_message = None
        self._transition(db, task, "success")
        return task

    def retry_task(self, db: Session, task_id: int, handler: TaskHandler) -> Task:
        task = self._require_task(db, task_id)
        task.retry_count += 1
        self._transition(db, task, "retrying")
        return self.execute_task(db, task_id, handler)

    def cancel_task(self, db: Session, task_id: int) -> Task:
        task = self._require_task(db, task_id)
        self._transition(db, task, "cancelled")
        return task

    async def create_task_async(
        self,
        db: Session,
        task_type: str,
        payload: dict[str, Any] | None = None,
        *,
        dedupe_key: str | None = None,
    ) -> Task:
        return self.create_task(db, task_type, payload, dedupe_key=dedupe_key)

    async def execute_task_async(
        self,
        db: Session,
        task_id: int,
        handler: AsyncTaskHandler,
    ) -> Task:
        task = self._require_task(db, task_id)
        self._transition(db, task, "running")

        try:
            payload = json.loads(task.payload_json or "{}")
            result = await handler(payload)
        except Exception as exc:
            task.error_message = exc.message if isinstance(exc, AppError) else str(exc)
            task.result_json = None
            self._transition(db, task, "failed")
            return task

        task.result_json = json.dumps(result, ensure_ascii=False)
        task.error_message = None
        self._transition(db, task, "success")
        return task

    def get_task(self, db: Session, task_id: int) -> Task | None:
        return db.get(Task, task_id)

    def _require_task(self, db: Session, task_id: int) -> Task:
        task = db.get(Task, task_id)
        if task is None:
            raise ValueError(f"task {task_id} not found")
        return task

    def _transition(self, db: Session, task: Task, status: str) -> None:
        if status not in self.VALID_STATUSES:
            raise ValueError(f"unsupported task status: {status}")
        task.status = status
        db.add(task)
        db.commit()
        db.refresh(task)

    def _validate_task_type(self, task_type: str) -> None:
        if task_type not in self.VALID_TASK_TYPES:
            raise ValueError(f"unsupported task type: {task_type}")
