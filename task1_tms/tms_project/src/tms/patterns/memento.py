from __future__ import annotations
from dataclasses import dataclass
from typing import Dict
from uuid import UUID
import copy

from ..domain.task import ITask
from ..domain.user import User
from ..application.repositories import InMemoryTaskRepository, InMemoryUserRepository

@dataclass(frozen=True)
class SystemMemento:
    """Memento: snapshot of repositories state."""
    tasks: Dict[UUID, ITask]
    users: Dict[UUID, User]

class SnapshotManager:
    def __init__(self, tasks_repo: InMemoryTaskRepository, users_repo: InMemoryUserRepository) -> None:
        self._tasks_repo = tasks_repo
        self._users_repo = users_repo

    def save(self) -> SystemMemento:
        return SystemMemento(
            tasks=copy.deepcopy(self._tasks_repo._items),
            users=copy.deepcopy(self._users_repo._items),
        )

    def restore(self, memento: SystemMemento) -> None:
        self._tasks_repo._items = copy.deepcopy(memento.tasks)
        self._users_repo._items = copy.deepcopy(memento.users)
