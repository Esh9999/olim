from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Optional
from uuid import UUID
from ..domain.enums import TaskStatus
from ..domain.task import ITask

@dataclass
class TaskDecorator(ITask):
    """Decorator base: adds metadata without changing Task implementation."""
    wrapped: ITask

    @property
    def id(self):
        return self.wrapped.id

    @property
    def title(self):
        return self.wrapped.title

    @property
    def description(self):
        return self.wrapped.description

    @property
    def task_type(self):
        return self.wrapped.task_type

    def get_status(self) -> TaskStatus:
        return self.wrapped.get_status()

    def change_status(self, new_status: TaskStatus) -> None:
        self.wrapped.change_status(new_status)

    def get_assignee(self) -> Optional[UUID]:
        return self.wrapped.get_assignee()

    def assign_to(self, user_id: Optional[UUID]) -> None:
        self.wrapped.assign_to(user_id)

    def get_meta(self) -> Dict[str, Any]:
        return self.wrapped.get_meta()

    def set_meta(self, key: str, value: Any) -> None:
        self.wrapped.set_meta(key, value)

class PriorityDecorator(TaskDecorator):
    def __init__(self, wrapped: ITask, priority: str):
        super().__init__(wrapped)
        self.set_meta("priority", priority)

class TagDecorator(TaskDecorator):
    def __init__(self, wrapped: ITask, tag: str):
        super().__init__(wrapped)
        tags = set(self.get_meta().get("tags", []))
        tags.add(tag)
        self.set_meta("tags", sorted(tags))

class LabelDecorator(TaskDecorator):
    def __init__(self, wrapped: ITask, label: str):
        super().__init__(wrapped)
        labels = set(self.get_meta().get("labels", []))
        labels.add(label)
        self.set_meta("labels", sorted(labels))
