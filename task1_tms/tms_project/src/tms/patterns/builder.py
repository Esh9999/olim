from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from uuid import UUID
from ..domain.enums import TaskType
from ..domain.task import Task
from .factory import TaskFactory

@dataclass
class TaskBuilder:
    """Builder for complex task creation with many optional parameters."""
    factory: TaskFactory

    _task_type: TaskType = TaskType.NORMAL
    _title: str = ""
    _description: str = ""
    _due_at: Optional[datetime] = None
    _assignee_id: Optional[UUID] = None
    _recurrence_days: Optional[int] = None

    def task_type(self, t: TaskType) -> "TaskBuilder":
        self._task_type = t
        return self

    def title(self, t: str) -> "TaskBuilder":
        self._title = t
        return self

    def description(self, d: str) -> "TaskBuilder":
        self._description = d
        return self

    def due_at(self, d: Optional[datetime]) -> "TaskBuilder":
        self._due_at = d
        return self

    def assignee(self, u: Optional[UUID]) -> "TaskBuilder":
        self._assignee_id = u
        return self

    def recurrence_days(self, days: Optional[int]) -> "TaskBuilder":
        self._recurrence_days = days
        return self

    def build(self) -> Task:
        if not self._title.strip():
            raise ValueError("title is required")
        return self.factory.create(
            task_type=self._task_type,
            title=self._title,
            description=self._description,
            due_at=self._due_at,
            assignee_id=self._assignee_id,
            recurrence_days=self._recurrence_days,
        )
