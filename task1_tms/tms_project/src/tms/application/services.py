from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List
from uuid import UUID

from ..domain.enums import TaskStatus
from ..domain.state import StateMachine
from ..domain.task import ITask
from .repositories import ITaskRepository
from ..patterns.observer import NotificationService
from ..patterns.strategy import SortStrategy, FilterStrategy

@dataclass
class TaskLifecycleService:
    """State: validates transitions using StateMachine."""
    sm: StateMachine

    def change_status(self, task: ITask, new_status: TaskStatus) -> TaskStatus:
        old = task.get_status()
        if old == new_status:
            return old
        if not self.sm.can_transition(old, new_status):
            raise ValueError(f"Invalid transition: {old.name} -> {new_status.name}")
        task.change_status(new_status)
        return old

@dataclass
class TaskQueryService:
    repo: ITaskRepository

    def query(self, sort: Optional[SortStrategy] = None, filter_: Optional[FilterStrategy] = None) -> List[ITask]:
        tasks = self.repo.list_all()
        if filter_:
            tasks = filter_.apply(tasks)
        if sort:
            tasks = sort.sort(tasks)
        return tasks
