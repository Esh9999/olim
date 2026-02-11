from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Dict, List, Type, Any, DefaultDict
from collections import defaultdict

@dataclass(frozen=True, slots=True)
class TaskStatusChanged:
    task_id: Any
    old_status: Any
    new_status: Any

Handler = Callable[[object], None]

class EventBus:
    """Observer: simple publish/subscribe event bus."""
    def __init__(self) -> None:
        self._subs: DefaultDict[Type[object], List[Handler]] = defaultdict(list)

    def subscribe(self, event_type: Type[object], handler: Handler) -> None:
        self._subs[event_type].append(handler)

    def publish(self, event: object) -> None:
        for handler in list(self._subs.get(type(event), [])):
            handler(event)

class NotificationService:
    """Facade-like wrapper over EventBus for notifying about domain events."""
    def __init__(self, bus: EventBus) -> None:
        self._bus = bus

    def on_status_changed(self, handler: Handler) -> None:
        self._bus.subscribe(TaskStatusChanged, handler)

    def notify_status_changed(self, task_id, old_status, new_status) -> None:
        self._bus.publish(TaskStatusChanged(task_id=task_id, old_status=old_status, new_status=new_status))
