from datetime import datetime, timedelta
from tms.facade import TaskManagementFacade
from tms.domain.enums import Role, TaskType, TaskStatus
from tms.domain.user import User

def main():
    tms = TaskManagementFacade.create_default()

    admin = User.new("Admin", Role.ADMIN)
    manager = User.new("Manager", Role.MANAGER)
    executor = User.new("Executor", Role.EXECUTOR)

    tms.add_user(admin, admin)
    tms.add_user(admin, manager)
    tms.add_user(admin, executor)

    def print_event(e):
        print(f"[NOTIFY] Task {e.task_id}: {e.old_status.name} -> {e.new_status.name}")

    tms.notifications.on_status_changed(print_event)

    task = tms.create_task(
        actor=manager,
        title="Подготовить отчёт",
        description="Собрать метрики и оформить PDF",
        task_type=TaskType.URGENT,
        assignee_id=executor.id,
        due_at=datetime.utcnow() + timedelta(hours=8),
    )
    tms.add_tag(manager, task.id, "report")
    tms.set_priority(manager, task.id, "high")

    print("Created:", task.id, task.title, task.get_status().name, task.get_meta())

    snap = tms.save_snapshot(admin)

    tms.change_status(executor, task.id, TaskStatus.IN_PROGRESS)
    tms.change_status(executor, task.id, TaskStatus.IN_REVIEW)

    print("Status now:", tms.tasks.get(task.id).get_status().name)

    print("Undo last:")
    tms.undo()
    print("Status:", tms.tasks.get(task.id).get_status().name)

    print("Redo last:")
    tms.redo()
    print("Status:", tms.tasks.get(task.id).get_status().name)

    print("Restore snapshot:")
    tms.restore_snapshot(admin, snap)
    print("Status after restore:", tms.tasks.get(task.id).get_status().name)

if __name__ == "__main__":
    main()
