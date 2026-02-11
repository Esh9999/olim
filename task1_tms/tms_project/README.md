# Task Management System (TMS) — Patterns demo

> В репозитории нет персональных данных; имена в примерах условные.

## Запуск

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -r requirements.txt
```

## Запуск тестов + покрытие (>=70%)

```bash
pytest
coverage run -m pytest
coverage report
# (опционально) HTML-отчёт:
coverage html
```

## Демонстрация функциональности

```bash
python demo.py
```

Демо показывает:
- создание срочной задачи (URGENT) через Builder+Factory
- добавление тега/приоритета через Decorator
- смену статуса с уведомлениями (Observer)
- Undo/Redo (Command)
- сохранение/восстановление состояния (Memento)

## UML и описание
- `docs/architecture.md` — обоснование паттернов + SOLID
- `docs/uml/*.puml` — PlantUML диаграммы (классов и последовательностей)
