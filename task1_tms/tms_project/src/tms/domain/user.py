from __future__ import annotations
from dataclasses import dataclass
from uuid import UUID, uuid4
from .enums import Role

@dataclass(frozen=True, slots=True)
class User:
    id: UUID
    name: str
    role: Role

    @staticmethod
    def new(name: str, role: Role) -> "User":
        return User(id=uuid4(), name=name, role=role)
