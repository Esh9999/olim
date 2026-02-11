from __future__ import annotations
from enum import Enum, auto

class Role(Enum):
    ADMIN = auto()
    MANAGER = auto()
    EXECUTOR = auto()

class TaskType(Enum):
    NORMAL = auto()
    URGENT = auto()
    RECURRING = auto()

class TaskStatus(Enum):
    CREATED = auto()
    IN_PROGRESS = auto()
    IN_REVIEW = auto()
    DONE = auto()
