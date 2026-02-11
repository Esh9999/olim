from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Set
from .enums import TaskStatus

@dataclass(frozen=True, slots=True)
class TaskState:
    status: TaskStatus

class StateMachine:
    """GoF State: rules of allowed transitions."""

    _transitions: Dict[TaskStatus, Set[TaskStatus]] = {
        TaskStatus.CREATED: {TaskStatus.IN_PROGRESS},
        TaskStatus.IN_PROGRESS: {TaskStatus.IN_REVIEW},
        TaskStatus.IN_REVIEW: {TaskStatus.DONE, TaskStatus.IN_PROGRESS},
        TaskStatus.DONE: set(),
    }

    def can_transition(self, from_status: TaskStatus, to_status: TaskStatus) -> bool:
        return to_status in self._transitions.get(from_status, set())
