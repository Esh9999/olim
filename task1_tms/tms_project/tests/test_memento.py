from tms.facade import TaskManagementFacade
from tms.domain.enums import Role, TaskStatus
from tms.domain.user import User

def test_save_restore_snapshot():
    tms = TaskManagementFacade.create_default()
    admin = User.new("Admin", Role.ADMIN)
    manager = User.new("Manager", Role.MANAGER)
    executor = User.new("Executor", Role.EXECUTOR)
    tms.add_user(admin, admin)
    tms.add_user(admin, manager)
    tms.add_user(admin, executor)

    task = tms.create_task(manager, "Task")
    snap = tms.save_snapshot(admin)

    tms.change_status(executor, task.id, TaskStatus.IN_PROGRESS)
    assert tms.tasks.get(task.id).get_status() == TaskStatus.IN_PROGRESS

    tms.restore_snapshot(admin, snap)
    assert tms.tasks.get(task.id).get_status() == TaskStatus.CREATED
