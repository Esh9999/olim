from tms.facade import TaskManagementFacade
from tms.domain.enums import Role, TaskStatus
from tms.domain.user import User

def setup_system():
    tms = TaskManagementFacade.create_default()
    admin = User.new("Admin", Role.ADMIN)
    manager = User.new("Manager", Role.MANAGER)
    executor = User.new("Executor", Role.EXECUTOR)
    tms.add_user(admin, admin)
    tms.add_user(admin, manager)
    tms.add_user(admin, executor)
    return tms, admin, manager, executor

def test_create_undo_redo():
    tms, admin, manager, executor = setup_system()
    task = tms.create_task(manager, "Task A")
    assert len(tms.list_tasks()) == 1
    tms.undo()
    assert len(tms.list_tasks()) == 0
    tms.redo()
    assert len(tms.list_tasks()) == 1

def test_status_undo_redo():
    tms, admin, manager, executor = setup_system()
    task = tms.create_task(manager, "Task B")
    tms.change_status(executor, task.id, TaskStatus.IN_PROGRESS)
    assert tms.tasks.get(task.id).get_status() == TaskStatus.IN_PROGRESS
    tms.undo()
    assert tms.tasks.get(task.id).get_status() == TaskStatus.CREATED
    tms.redo()
    assert tms.tasks.get(task.id).get_status() == TaskStatus.IN_PROGRESS
