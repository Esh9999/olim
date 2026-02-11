# Архитектура Task Management System

## Цель
Показать применение GoF-паттернов и SOLID на примере системы управления задачами:
- типы задач (обычная/срочная/повторяющаяся)
- роли пользователей (администратор/менеджер/исполнитель)
- жизненный цикл задачи (Created → In Progress → In Review → Done)
- уведомления о смене статуса
- Undo/Redo
- сохранение/восстановление состояния (snapshot)
- сортировка/фильтрация

## Слои и пакеты
- `tms/domain` — доменные сущности и правила (Task, User, StateMachine)
- `tms/application` — прикладные сервисы (RBAC, lifecycle, query) и репозитории
- `tms/patterns` — реализации паттернов (Factory, Builder, Decorator, Observer, Command, Memento, Strategy)
- `tms/facade.py` — Facade: единая точка входа

## Паттерны (что и где)
Ниже — минимум 5 паттернов (фактически 8+), с обоснованием:

1) **Factory (Factory Method / Simple Factory)** — `patterns/factory.py` (`TaskFactory`)
   - зачем: инкапсулирует различия типов задач (default метаданные, due для URGENT, recurrence для RECURRING)
   - результат: добавление нового типа задачи локализовано в фабрике

2) **Builder** — `patterns/builder.py` (`TaskBuilder`)
   - зачем: безопасно собирать задачу с множеством опциональных полей; валидировать обязательные
   - результат: клиенты не “тонут” в длинном конструкторе

3) **State** — `domain/state.py` (`StateMachine`) + `application/services.py` (`TaskLifecycleService`)
   - зачем: централизовать правила допустимых переходов статуса
   - результат: любые команды/клиенты используют единый источник правил

4) **Observer** — `patterns/observer.py` (`EventBus`, `NotificationService`)
   - зачем: реакция на события (TaskStatusChanged) без жёсткой связности
   - результат: легко добавить новые каналы (email/webhook) как подписчиков

5) **Command** — `patterns/command.py` (команды + `CommandHistory`)
   - зачем: унифицировать операции и дать Undo/Redo
   - каноника: `Command` (интерфейс), `ConcreteCommand` (Create/Assign/ChangeStatus/Decorate), `Invoker` (History), `Receiver` (Repo/Services)

6) **Memento** — `patterns/memento.py` (`SystemMemento`, `SnapshotManager`)
   - зачем: сохранить и восстановить состояние системы без раскрытия внутренних структур наружу

7) **Decorator** — `patterns/decorator.py` (Priority/Tag/Label decorators)
   - зачем: динамически добавлять функциональность (meta-поля) без изменения `Task`

8) **Strategy** — `patterns/strategy.py` + `application/services.py` (`TaskQueryService`)
   - зачем: сменяемые алгоритмы сортировки/фильтрации

9) **Facade** — `facade.py` (`TaskManagementFacade`)
   - зачем: упростить взаимодействие с подсистемами, сконцентрировать use-cases

## SOLID (кратко)
- **S (SRP)**: Auth, Lifecycle, Query, Notifications, Snapshots — раздельные ответственности
- **O (OCP)**: новые стратегии сортировки/фильтрации добавляются без изменений сервисов
- **L (LSP)**: декораторы реализуют тот же протокол `ITask`, взаимозаменяемы с `Task`
- **I (ISP)**: узкие протоколы `ITaskRepository`, `SortStrategy`, `FilterStrategy`
- **D (DIP)**: сервисы зависят от абстракций (репозитории/стратегии), а не от деталей хранения

## UML
PlantUML диаграммы лежат в `docs/uml/`:
- `class_diagram.puml`
- `sequence_create_task.puml`
- `sequence_change_status.puml`
- `sequence_undo_redo.puml`
- `sequence_snapshot.puml`

