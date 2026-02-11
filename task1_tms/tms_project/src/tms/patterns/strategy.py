from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable, List, Protocol
from uuid import UUID
from ..domain.enums import TaskStatus
from ..domain.task import ITask

class SortStrategy(Protocol):
    def sort(self, tasks: Iterable[ITask]) -> List[ITask]: ...

class FilterStrategy(Protocol):
    def apply(self, tasks: Iterable[ITask]) -> List[ITask]: ...

@dataclass
class SortByDueDate:
    def sort(self, tasks: Iterable[ITask]) -> List[ITask]:
        return sorted(tasks, key=lambda t: (t.get_meta().get("priority") != "high", getattr(t, "due_at", None) is None, getattr(t, "due_at", None)))

@dataclass
class SortByStatus:
    def sort(self, tasks: Iterable[ITask]) -> List[ITask]:
        order = {TaskStatus.CREATED: 0, TaskStatus.IN_PROGRESS: 1, TaskStatus.IN_REVIEW: 2, TaskStatus.DONE: 3}
        return sorted(tasks, key=lambda t: order.get(t.get_status(), 999))

@dataclass
class FilterByAssignee:
    assignee_id: UUID
    def apply(self, tasks: Iterable[ITask]) -> List[ITask]:
        return [t for t in tasks if t.get_assignee() == self.assignee_id]

@dataclass
class FilterByStatus:
    status: TaskStatus
    def apply(self, tasks: Iterable[ITask]) -> List[ITask]:
        return [t for t in tasks if t.get_status() == self.status]

@dataclass
class FilterByTag:
    tag: str
    def apply(self, tasks: Iterable[ITask]) -> List[ITask]:
        return [t for t in tasks if self.tag in (t.get_meta().get("tags") or [])]
