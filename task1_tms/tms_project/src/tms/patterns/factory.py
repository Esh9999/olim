from __future__ import annotations
from datetime import timedelta, datetime
from typing import Optional
from uuid import UUID
from ..domain.task import Task
from ..domain.enums import TaskType

class TaskFactory:
    """Factory Method / Simple Factory for task variants."""

    def create(
        self,
        task_type: TaskType,
        title: str,
        description: str = "",
        due_at: Optional[datetime] = None,
        assignee_id: Optional[UUID] = None,
        recurrence_days: Optional[int] = None,
    ) -> Task:
        task = Task.new(title=title, description=description, task_type=task_type)
        task.due_at = due_at
        task.assignee_id = assignee_id

        # Defaults per type
        if task_type == TaskType.URGENT:
            task.set_meta("priority", "high")
            if task.due_at is None:
                task.due_at = datetime.utcnow() + timedelta(days=1)
        if task_type == TaskType.RECURRING:
            task.set_meta("recurrence_days", recurrence_days or 7)
        return task
