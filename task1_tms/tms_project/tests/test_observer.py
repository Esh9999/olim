from tms.facade import TaskManagementFacade
from tms.domain.enums import Role, TaskStatus
from tms.domain.user import User

def test_observer_notified_on_status_change():
    tms = TaskManagementFacade.create_default()
    admin = User.new("Admin", Role.ADMIN)
    manager = User.new("Manager", Role.MANAGER)
    executor = User.new("Executor", Role.EXECUTOR)
    tms.add_user(admin, admin)
    tms.add_user(admin, manager)
    tms.add_user(admin, executor)

    events = []
    tms.notifications.on_status_changed(lambda e: events.append(e))

    task = tms.create_task(manager, "Task")
    tms.change_status(executor, task.id, TaskStatus.IN_PROGRESS)

    assert len(events) == 1
    assert events[0].old_status == TaskStatus.CREATED
    assert events[0].new_status == TaskStatus.IN_PROGRESS
