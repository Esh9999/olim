from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol, Iterable
from uuid import UUID

from ..domain.task import ITask
from ..domain.user import User

class ITaskRepository(Protocol):
    def add(self, task: ITask) -> None: ...
    def get(self, task_id: UUID) -> ITask: ...
    def update(self, task: ITask) -> None: ...
    def remove(self, task_id: UUID) -> None: ...
    def list_all(self) -> List[ITask]: ...

class IUserRepository(Protocol):
    def add(self, user: User) -> None: ...
    def get(self, user_id: UUID) -> User: ...
    def list_all(self) -> List[User]: ...

@dataclass
class InMemoryTaskRepository:
    _items: Dict[UUID, ITask]

    def __init__(self) -> None:
        self._items = {}

    def add(self, task: ITask) -> None:
        self._items[task.id] = task

    def get(self, task_id: UUID) -> ITask:
        if task_id not in self._items:
            raise KeyError(f"Task not found: {task_id}")
        return self._items[task_id]

    def update(self, task: ITask) -> None:
        if task.id not in self._items:
            raise KeyError(f"Task not found: {task.id}")
        self._items[task.id] = task

    def remove(self, task_id: UUID) -> None:
        self._items.pop(task_id, None)

    def list_all(self) -> List[ITask]:
        return list(self._items.values())

@dataclass
class InMemoryUserRepository:
    _items: Dict[UUID, User]

    def __init__(self) -> None:
        self._items = {}

    def add(self, user: User) -> None:
        self._items[user.id] = user

    def get(self, user_id: UUID) -> User:
        if user_id not in self._items:
            raise KeyError(f"User not found: {user_id}")
        return self._items[user_id]

    def list_all(self) -> List[User]:
        return list(self._items.values())
