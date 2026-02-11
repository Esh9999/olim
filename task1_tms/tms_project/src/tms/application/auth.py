from __future__ import annotations
from dataclasses import dataclass
from typing import Set, Dict
from ..domain.enums import Role

@dataclass(frozen=True)
class AuthorizationService:
    """SRP: encapsulates access rules (RBAC)."""
    _permissions: Dict[Role, Set[str]]

    def __init__(self) -> None:
        object.__setattr__(self, "_permissions", {
            Role.ADMIN: {"create", "assign", "change_status", "decorate", "snapshot"},
            Role.MANAGER: {"create", "assign", "change_status", "decorate"},
            Role.EXECUTOR: {"change_status"},
        })

    def require(self, role: Role, action: str) -> None:
        if action not in self._permissions.get(role, set()):
            raise PermissionError(f"Role {role.name} cannot perform action '{action}'")
