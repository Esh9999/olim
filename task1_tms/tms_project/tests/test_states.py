import pytest
from tms.facade import TaskManagementFacade
from tms.domain.enums import Role, TaskType, TaskStatus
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

def test_valid_transitions():
    tms, admin, manager, executor = setup_system()
    task = tms.create_task(manager, "t", task_type=TaskType.NORMAL, assignee_id=executor.id)
    tms.change_status(executor, task.id, TaskStatus.IN_PROGRESS)
    tms.change_status(executor, task.id, TaskStatus.IN_REVIEW)
    tms.change_status(executor, task.id, TaskStatus.DONE)
    assert tms.tasks.get(task.id).get_status() == TaskStatus.DONE

def test_invalid_transition_raises():
    tms, admin, manager, executor = setup_system()
    task = tms.create_task(manager, "t")
    with pytest.raises(ValueError):
        tms.change_status(executor, task.id, TaskStatus.IN_REVIEW)
