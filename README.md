# Task Manager API

REST API для управления задачами на Django и Django REST Framework: задачи, назначение исполнителя, отметка выполнения, комментарии. Авторизация по JWT, документация в Swagger и Redoc.

## Возможности

- Регистрация и вход по JWT (access + refresh).
- Создание, просмотр, редактирование и удаление задач.
- Назначение задачи другому пользователю и снятие назначения.
- Отметка задачи выполненной и возврат в работу.
- Комментарии к задачам.
- Фильтры по статусу, автору и исполнителю, поиск по тексту, сортировка, пагинация.

## Стек

Python 3.12, Django 6.1, Django REST Framework, djangorestframework-simplejwt, drf-spectacular, django-filter, PostgreSQL 16 (SQLite для локального запуска без Docker), pytest, ruff, uv, Docker Compose, GitHub Actions.

## Запуск в Docker

```bash
cp .env.example .env   # без .env compose не стартует; вне локального запуска замените DJANGO_SECRET_KEY
docker compose up --build
```

- Swagger UI: http://localhost:8000/api/docs/
- Redoc: http://localhost:8000/api/redoc/
- Админка: http://localhost:8000/admin/ (суперпользователь: `docker compose exec web python manage.py createsuperuser`)

Миграции применяются при старте контейнера. В Docker приложение работает с `DJANGO_DEBUG=false` под gunicorn, статику отдаёт whitenoise.

## Запуск без Docker

Нужен [uv](https://docs.astral.sh/uv/). Без `DATABASE_URL` используется SQLite, без `DJANGO_SECRET_KEY` - отладочный ключ (только при `DJANGO_DEBUG=true`, это значение по умолчанию вне Docker).

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

## Тесты и линтеры

```bash
uv run pytest                 # все тесты
uv run pytest --cov           # с покрытием
uv run ruff check .           # линтер
uv run ruff format --check .  # форматирование
```

Тесты на PostgreSQL в Docker:

```bash
docker compose run --rm web pytest
```

GitHub Actions на push в `main` и на pull request запускает ruff, проверку несозданных миграций, валидацию OpenAPI-схемы и тесты с покрытием на PostgreSQL. Те же ruff и gitleaks доступны как pre-commit хуки: `pre-commit install`.

## Как пользоваться

Удобнее всего через Swagger UI: получить токен в `POST /api/auth/token/`, нажать **Authorize** и вставить `access`. То же через curl:

```bash
# Регистрация двух пользователей
curl -s -X POST localhost:8000/api/auth/register/ -H 'Content-Type: application/json' \
  -d '{"username": "alice", "email": "alice@example.com", "password": "Str0ng-pass-phrase"}'
curl -s -X POST localhost:8000/api/auth/register/ -H 'Content-Type: application/json' \
  -d '{"username": "bob", "email": "bob@example.com", "password": "Str0ng-pass-phrase"}'

# Токен alice
TOKEN=$(curl -s -X POST localhost:8000/api/auth/token/ -H 'Content-Type: application/json' \
  -d '{"username": "alice", "password": "Str0ng-pass-phrase"}' | python3 -c 'import json, sys; print(json.load(sys.stdin)["access"])')

# Задача, назначенная bob (id пользователя - из GET /api/users/)
curl -s -X POST localhost:8000/api/tasks/ -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"title": "Prepare release", "assignee_id": 2}'

# Комментарий и отметка выполнения
curl -s -X POST localhost:8000/api/tasks/1/comments/ -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"text": "Release notes are in the wiki"}'
curl -s -X POST localhost:8000/api/tasks/1/complete/ -H "Authorization: Bearer $TOKEN"
```

## Эндпоинты

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/api/auth/register/` | Регистрация |
| POST | `/api/auth/token/` | Получить пару access/refresh |
| POST | `/api/auth/token/refresh/` | Обновить access |
| GET | `/api/users/` | Активные пользователи для выбора исполнителя, `?search=` |
| GET | `/api/users/me/` | Профиль текущего пользователя |
| GET, POST | `/api/tasks/` | Список и создание задач |
| GET, PUT, PATCH, DELETE | `/api/tasks/{id}/` | Задача |
| POST | `/api/tasks/{id}/complete/` | Отметить выполненной |
| POST | `/api/tasks/{id}/reopen/` | Вернуть в работу |
| GET, POST | `/api/tasks/{task_pk}/comments/` | Комментарии задачи |
| GET, PUT, PATCH, DELETE | `/api/tasks/{task_pk}/comments/{id}/` | Комментарий |

Фильтры списка задач: `is_completed=true|false`, `author=<id>`, `assignee=<id>`, `search=<текст>` (название и описание), `ordering=created_at|updated_at|completed_at|title` (с `-` для обратного порядка). Пагинация - `?page=N`, по 20 записей.

## Правила доступа

| Действие | Автор | Исполнитель | Остальные |
|---|---|---|---|
| Видеть задачу и её комментарии | да | да | нет, 404 |
| Редактировать и удалять задачу, менять исполнителя | да | нет, 403 | нет, 404 |
| Отмечать выполненной и возвращать в работу | да | да | нет, 404 |
| Комментировать | да | да | нет, 404 |
| Редактировать и удалять комментарий | только свой | только свой | нет, 404 |

## Решения

- **Видимость.** Задачу видят только автор и исполнитель. Чужие задачи возвращают 404, а не 403, чтобы не раскрывать их существование. Правило видимости описано в одном месте, `TaskQuerySet.visible_to()`, и через него проходят и задачи, и комментарии.
- **Выполнение - отдельные действия.** Статус хранится одним полем `completed_at`: `null` - задача открыта, иначе - время выполнения. `is_completed` вычисляется из него, поэтому два поля не могут разойтись. Менять статус могут автор и исполнитель через `complete`/`reopen`. Попытка сменить `is_completed` через `PUT`/`PATCH` возвращает 400 с подсказкой, а не молча игнорируется; то же значение, что уже стоит, принимается, чтобы работал цикл GET → PUT.
- **Без гонок.** `complete` и `reopen` - один условный `UPDATE`, поэтому параллельные запросы не перетирают друг друга: время первого выполнения сохраняется.
- **Своя модель пользователя** заведена с первой миграции: заменить `auth.User` позже - дорогая миграция. Email уникален без учёта регистра (функциональный `UniqueConstraint` в БД) и хранится в нижнем регистре.
- **Удаление пользователей.** Автора задач удалить нельзя (`PROTECT`): иначе вместе с ним пропали бы задачи, назначенные другим. Пользователей деактивируют; исполнитель при удалении просто снимается с задачи.
- **Только JWT.** В API подключена только JWT-аутентификация (сессии остаются у админки), поэтому анонимный запрос к API получает 401, а не 403. Access-токен живёт 30 минут, refresh - 7 дней, оба настраиваются через env.
- **Список пользователей** отдаёт только `id` и `username` активных пользователей - этого хватает для выбора исполнителя, email виден только владельцу в `/users/me/`.
- **Запросы к БД.** Список задач - два запроса независимо от числа строк (`select_related` + аннотация `comments_count`), это проверяется тестами.
- **Стабильная пагинация.** К любой сортировке из `?ordering=` добавляется `-id`, поэтому строки с равными значениями не повторяются и не теряются между страницами.
- **Ошибки в схеме.** Ответы 400/401/403/404 добавляет в OpenAPI хук `config/openapi.py` по свойствам операции (тело запроса, нужен ли токен, метод изменения, id в пути), а не повторение в каждом view.
- **Длина строки - 99 символов.** PEP 8 допускает до 99 по договорённости команды. Проверяет ruff.
