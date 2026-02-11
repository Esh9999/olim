from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Optional, Dict, Any, Protocol, runtime_checkable
from uuid import UUID, uuid4

from .enums import TaskStatus, TaskType

@runtime_checkable
class ITask(Protocol):
    id: UUID
    title: str
    description: str
    task_type: TaskType

    def get_status(self) -> TaskStatus: ...
    def change_status(self, new_status: TaskStatus) -> None: ...
    def get_assignee(self) -> Optional[UUID]: ...
    def assign_to(self, user_id: Optional[UUID]) -> None: ...
    def get_meta(self) -> Dict[str, Any]: ...
    def set_meta(self, key: str, value: Any) -> None: ...

@dataclass
class Task(ITask):
    id: UUID
    title: str
    description: str = ""
    task_type: TaskType = TaskType.NORMAL
    created_at: datetime = field(default_factory=lambda: datetime.utcnow())
    due_at: Optional[datetime] = None
    assignee_id: Optional[UUID] = None
    status: TaskStatus = TaskStatus.CREATED
    meta: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def new(title: str, description: str = "", task_type: TaskType = TaskType.NORMAL) -> "Task":
        return Task(id=uuid4(), title=title, description=description, task_type=task_type)

    def get_status(self) -> TaskStatus:
        return self.status

    def change_status(self, new_status: TaskStatus) -> None:
        self.status = new_status

    def get_assignee(self) -> Optional[UUID]:
        return self.assignee_id

    def assign_to(self, user_id: Optional[UUID]) -> None:
        self.assignee_id = user_id

    def get_meta(self) -> Dict[str, Any]:
        return self.meta

    def set_meta(self, key: str, value: Any) -> None:
        self.meta[key] = value
