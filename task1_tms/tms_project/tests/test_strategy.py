from datetime import datetime, timedelta
from tms.facade import TaskManagementFacade
from tms.domain.enums import Role, TaskType, TaskStatus
from tms.domain.user import User
from tms.patterns.strategy import FilterByStatus, SortByStatus

def test_query_sort_and_filter():
    tms = TaskManagementFacade.create_default()
    admin = User.new("Admin", Role.ADMIN)
    manager = User.new("Manager", Role.MANAGER)
    executor = User.new("Executor", Role.EXECUTOR)
    tms.add_user(admin, admin)
    tms.add_user(admin, manager)
    tms.add_user(admin, executor)

    t1 = tms.create_task(manager, "A")
    t2 = tms.create_task(manager, "B", task_type=TaskType.URGENT)
    tms.change_status(executor, t2.id, TaskStatus.IN_PROGRESS)

    filtered = tms.queries.query(filter_=FilterByStatus(TaskStatus.IN_PROGRESS))
    assert [t.title for t in filtered] == ["B"]

    sorted_tasks = tms.queries.query(sort=SortByStatus())
    assert [t.title for t in sorted_tasks] == ["A", "B"]
