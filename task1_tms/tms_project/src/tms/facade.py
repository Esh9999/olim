from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from uuid import UUID
from datetime import datetime

from .domain.enums import TaskType, TaskStatus
from .domain.user import User
from .domain.task import ITask
from .domain.state import StateMachine
from .application.repositories import InMemoryTaskRepository, InMemoryUserRepository
from .application.auth import AuthorizationService
from .application.services import TaskLifecycleService, TaskQueryService
from .patterns.factory import TaskFactory
from .patterns.builder import TaskBuilder
from .patterns.decorator import PriorityDecorator, TagDecorator, LabelDecorator
from .patterns.observer import EventBus, NotificationService
from .patterns.command import (
    CommandHistory,
    CreateTaskCommand,
    AssignTaskCommand,
    ChangeStatusCommand,
    DecorateTaskCommand,
)
from .patterns.memento import SnapshotManager, SystemMemento

@dataclass
class TaskManagementFacade:
    """Facade: single entry point to subsystem."""

    tasks: InMemoryTaskRepository
    users: InMemoryUserRepository
    auth: AuthorizationService
    lifecycle: TaskLifecycleService
    queries: TaskQueryService
    history: CommandHistory
    notifications: NotificationService
    snapshots: SnapshotManager
    factory: TaskFactory

    @staticmethod
    def create_default() -> "TaskManagementFacade":
        tasks = InMemoryTaskRepository()
        users = InMemoryUserRepository()
        auth = AuthorizationService()
        sm = StateMachine()
        lifecycle = TaskLifecycleService(sm=sm)
        queries = TaskQueryService(repo=tasks)
        history = CommandHistory()
        bus = EventBus()
        notifications = NotificationService(bus=bus)
        snapshots = SnapshotManager(tasks_repo=tasks, users_repo=users)
        factory = TaskFactory()
        return TaskManagementFacade(
            tasks=tasks,
            users=users,
            auth=auth,
            lifecycle=lifecycle,
            queries=queries,
            history=history,
            notifications=notifications,
            snapshots=snapshots,
            factory=factory,
        )

    # Users
    def add_user(self, actor: User, user: User) -> None:
        self.auth.require(actor.role, "create")
        self.users.add(user)

    # Tasks
    def create_task(
        self,
        actor: User,
        title: str,
        description: str = "",
        task_type: TaskType = TaskType.NORMAL,
        due_at: Optional[datetime] = None,
        assignee_id: Optional[UUID] = None,
        recurrence_days: Optional[int] = None,
    ) -> ITask:
        self.auth.require(actor.role, "create")
        builder = (
            TaskBuilder(factory=self.factory)
            .task_type(task_type)
            .title(title)
            .description(description)
            .due_at(due_at)
            .assignee(assignee_id)
            .recurrence_days(recurrence_days)
        )
        task = builder.build()
        self.history.do(CreateTaskCommand(repo=self.tasks, task=task))
        return task

    def assign_task(self, actor: User, task_id: UUID, assignee_id: Optional[UUID]) -> None:
        self.auth.require(actor.role, "assign")
        self.history.do(AssignTaskCommand(repo=self.tasks, task_id=task_id, new_assignee=assignee_id))

    def change_status(self, actor: User, task_id: UUID, new_status: TaskStatus) -> None:
        self.auth.require(actor.role, "change_status")
        cmd = ChangeStatusCommand(repo=self.tasks, lifecycle=self.lifecycle, task_id=task_id, new_status=new_status)
        self.history.do(cmd)
        # cmd.old_status set during execute
        self.notifications.notify_status_changed(task_id=task_id, old_status=cmd.old_status, new_status=new_status)

    # Decorators
    def set_priority(self, actor: User, task_id: UUID, priority: str) -> None:
        self.auth.require(actor.role, "decorate")
        task = self.tasks.get(task_id)
        decorated = PriorityDecorator(task, priority=priority)
        self.history.do(DecorateTaskCommand(repo=self.tasks, task_id=task_id, decorated_task=decorated))

    def add_tag(self, actor: User, task_id: UUID, tag: str) -> None:
        self.auth.require(actor.role, "decorate")
        task = self.tasks.get(task_id)
        decorated = TagDecorator(task, tag=tag)
        self.history.do(DecorateTaskCommand(repo=self.tasks, task_id=task_id, decorated_task=decorated))

    def add_label(self, actor: User, task_id: UUID, label: str) -> None:
        self.auth.require(actor.role, "decorate")
        task = self.tasks.get(task_id)
        decorated = LabelDecorator(task, label=label)
        self.history.do(DecorateTaskCommand(repo=self.tasks, task_id=task_id, decorated_task=decorated))

    # Query
    def list_tasks(self):
        return self.tasks.list_all()

    # Undo/Redo
    def undo(self) -> None:
        self.history.undo()

    def redo(self) -> None:
        self.history.redo()

    # Memento
    def save_snapshot(self, actor: User) -> SystemMemento:
        self.auth.require(actor.role, "snapshot")
        return self.snapshots.save()

    def restore_snapshot(self, actor: User, snap: SystemMemento) -> None:
        self.auth.require(actor.role, "snapshot")
        self.snapshots.restore(snap)
