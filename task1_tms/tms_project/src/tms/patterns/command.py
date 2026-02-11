from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol, List, Optional
from uuid import UUID

from ..domain.enums import TaskStatus
from ..domain.task import ITask
from ..application.repositories import ITaskRepository
from ..application.services import TaskLifecycleService

class Command(Protocol):
    def execute(self) -> None: ...
    def undo(self) -> None: ...

class CommandHistory:
    """Command: supports Undo/Redo."""
    def __init__(self) -> None:
        self._undo_stack: List[Command] = []
        self._redo_stack: List[Command] = []

    def do(self, cmd: Command) -> None:
        cmd.execute()
        self._undo_stack.append(cmd)
        self._redo_stack.clear()

    def undo(self) -> None:
        if not self._undo_stack:
            return
        cmd = self._undo_stack.pop()
        cmd.undo()
        self._redo_stack.append(cmd)

    def redo(self) -> None:
        if not self._redo_stack:
            return
        cmd = self._redo_stack.pop()
        cmd.execute()
        self._undo_stack.append(cmd)

@dataclass
class CreateTaskCommand:
    repo: ITaskRepository
    task: ITask

    def execute(self) -> None:
        self.repo.add(self.task)

    def undo(self) -> None:
        self.repo.remove(self.task.id)

@dataclass
class AssignTaskCommand:
    repo: ITaskRepository
    task_id: UUID
    new_assignee: Optional[UUID]
    old_assignee: Optional[UUID] = None

    def execute(self) -> None:
        task = self.repo.get(self.task_id)
        self.old_assignee = task.get_assignee()
        task.assign_to(self.new_assignee)
        self.repo.update(task)

    def undo(self) -> None:
        task = self.repo.get(self.task_id)
        task.assign_to(self.old_assignee)
        self.repo.update(task)

@dataclass
class ChangeStatusCommand:
    repo: ITaskRepository
    lifecycle: TaskLifecycleService
    task_id: UUID
    new_status: TaskStatus
    old_status: Optional[TaskStatus] = None

    def execute(self) -> None:
        task = self.repo.get(self.task_id)
        # validate + mutate через State-service
        self.old_status = self.lifecycle.change_status(task, self.new_status)
        self.repo.update(task)

    def undo(self) -> None:
        task = self.repo.get(self.task_id)
        if self.old_status is not None:
            task.change_status(self.old_status)  # undo ignores transition rules intentionally
        self.repo.update(task)

@dataclass
class DecorateTaskCommand:
    repo: ITaskRepository
    task_id: UUID
    decorated_task: ITask
    previous_task: Optional[ITask] = None

    def execute(self) -> None:
        self.previous_task = self.repo.get(self.task_id)
        self.repo.update(self.decorated_task)

    def undo(self) -> None:
        if self.previous_task is not None:
            self.repo.update(self.previous_task)
