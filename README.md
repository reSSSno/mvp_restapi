# Task Management API

Защищённый REST API для управления задачами. Python 3.12, FastAPI, Pydantic v2, PostgreSQL, SQLAlchemy async, Alembic, Celery и Redis.

## Запуск

```bash
git clone https://github.com/reSSSno/mvp_restapi.git
cd mvp_restapi
docker compose up -d --build
```

Swagger UI: http://localhost:8000/docs

Проверка состояния: http://localhost:8000/health

Почтовый интерфейс Mailpit: http://localhost:8025

Миграции выполняются автоматически перед запуском API. Для остановки: `docker compose down`.

### Администратор и настройки

Перед первым запуском скопируйте `.env.example` в `.env` (PowerShell: `Copy-Item .env.example .env`). Замените JWT_SECRET случайным секретом, задайте пароль PostgreSQL и ADMIN_PASSWORD. Для пароля PostgreSQL используйте URL-безопасные символы. ADMIN_EMAIL и ADMIN_PASSWORD задают начального администратора, создаваемого при старте. Обычная регистрация всегда выдаёт USER. Если email уже занят обычным пользователем, автоматическое повышение роли не выполняется.

Без .env сервис запускается с локальными демонстрационными настройками и без администратора. Эти настройки не предназначены для публичного развёртывания. Для реального окружения нужны TLS, секреты и защищённый SMTP.

## Архитектура

```text
HTTP request
    |
API routes / Pydantic schemas / dependencies
    |
Services (business rules, access checks)
    |
Unit of Work (transaction boundary)
    |
Repositories (SQLAlchemy async)
    |
PostgreSQL

Task created -> BackgroundTasks -> Redis -> Celery -> SMTP / Mailpit
```

Модульный монолит с разделением ответственности: API не содержит SQL-запросов, репозитории отвечают за доступ к данным, сервисы — за бизнес-правила, Unit of Work — за транзакции. ORM-модели используются как сущности MVP. Фоновый worker работает отдельным процессом. В контейнерах нет режима reload/dev.

```text
src/
  api/
    routes/        # auth, tasks, users
    schemas/       # validation and response contracts
    dependencies.py
  core/            # settings, database, security, errors
  models/          # ORM entities and enums
  repositories/   # queries
  services/       # business logic and notifications
  utils/          # Unit of Work and admin bootstrap
  main.py
alembic/          # database migrations
tests/
  integration/
  unit/
```

## API

| Method | Path | Access |
|---|---|---|
| POST | /auth/register | Public |
| POST | /auth/login | Public |
| GET | /auth/profile | USER / ADMIN |
| GET | /tasks | USER / ADMIN |
| POST | /tasks | USER / ADMIN |
| GET | /tasks/{id} | Owner / ADMIN |
| PUT | /tasks/{id} | Owner / ADMIN |
| DELETE | /tasks/{id} | Owner / ADMIN |
| GET | /admin/users | ADMIN |
| PUT | /admin/users/{id}/role | ADMIN |

Примеры (JSON в Swagger UI):

Регистрация, POST /auth/register:

```json
{"email":"user@example.com","password":"secure123","name":"Иван Иванов"}
```

Вход, POST /auth/login:

```json
{"email":"user@example.com","password":"secure123"}
```

Скопируйте access_token в Swagger Authorize (без префикса Bearer). При обычном HTTP-запросе передавайте заголовок Authorization: Bearer TOKEN.

Создание, POST /tasks:

```json
{"title":"Разработать API","description":"Создать REST API","status":"pending","priority":"high","deadline":"2027-01-01T00:00:00Z"}
```

Фильтрация: GET /tasks?status=pending&priority=high&offset=0&limit=10

Обновление, PUT /tasks/1:

```json
{"status":"in_progress"}
```

Удаление: DELETE /tasks/1 (204).

Изменение роли, PUT /admin/users/1/role (только ADMIN):

```json
{"role":"ADMIN"}
```

## Безопасность

Пароли хешируются bcrypt; длина от 8 символов до 72 байт UTF-8. JWT HS256 имеет ограниченный срок действия. Роль проверяется по БД на каждом запросе, поэтому изменение роли применяется и к ранее выданным токенам. Запросы к задачам обычного пользователя ограничиваются его идентификатором. Чужая задача возвращает 404; попытка доступа к административному API — 403. Неаутентифицированный запрос — 401. Хеш пароля не включается в ответы.

## Уведомления

После успешного сохранения задачи Celery отправляет письмо через SMTP. Mailpit позволяет проверить письмо локально без отправки во внешнюю сеть. При недоступности брокера ошибка журналируется; гарантированная доставка через transactional outbox не входит в MVP.

## Тестирование

Требуется запущенный Docker для Testcontainers.

```bash
python -m venv .venv
pip install -r requirements.txt
pytest tests/ -v
ruff check src tests alembic
ruff format src tests alembic
```

Перед установкой активируйте окружение: PowerShell — `.venv\\Scripts\\Activate.ps1`, Linux — `source .venv/bin/activate`.

Шесть интеграционных тестов используют PostgreSQL в Testcontainers и httpx.AsyncClient. Проверяются регистрация, вход, профиль, CRUD, изоляция задач, административные права, ошибки и фильтрация. Отправка уведомлений подменяется в API-тестах. Три unit-теста проверяют bcrypt и JWT.

GitHub Actions запускает тесты, линтер, собирает Docker-образы и проверяет доступность Swagger после миграций.
