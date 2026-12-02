# task-manager-api — AGENTS.md

## Что это
REST API управления задачами на Django + DRF: задачи, исполнители, отметка выполнения, комментарии, JWT, Swagger/Redoc. Подробности для людей - `README.md`.

## Стек
- Язык/рантайм: Python 3.12, зависимости через uv (`pyproject.toml`, `uv.lock`)
- Ключевые библиотеки: Django 6.1, djangorestframework, djangorestframework-simplejwt, drf-spectacular, django-filter, whitenoise, gunicorn
- Хранилища: PostgreSQL 16 в docker-compose и CI, SQLite локально без `DATABASE_URL`

## Как поднять
```bash
uv sync
uv run python manage.py migrate
```

## Как запустить
```bash
uv run python manage.py runserver      # локально, SQLite
docker compose up --build              # web + PostgreSQL, http://localhost:8000/api/docs/
```

## Как тестировать
```bash
uv run pytest                          # весь сьют
uv run pytest tests/test_comments.py   # точечно
uv run pytest --cov                    # с покрытием
```

## Линт и проверки
```bash
uv run ruff check . && uv run ruff format --check .
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py spectacular --validate --fail-on-warn --file /dev/null
```

## Конвенции
- Код, комментарии, сообщения коммитов - на английском; README - на русском.
- Коммиты атомарные, в повелительном наклонении («Add …», «Fix …»).
- Видимость задач определяется только `TaskQuerySet.visible_to()`; новые эндпоинты над задачами и их дочерними объектами проходят через него.
- Статус выполнения меняется только через `Task.mark_completed()` / `Task.reopen()`.
- Новая настройка - из переменной окружения с безопасным значением по умолчанию и строкой в `.env.example`.

## Что нельзя
- Коммитить `.env` и секреты (pre-commit хук gitleaks: `pre-commit install`).
- Править применённые миграции - только новые.
