# Планировщик: запуск бэкенда и фронтенда

Стек: Python + FastAPI, PostgreSQL (SQLAlchemy 2 async, Alembic), Vue 3.

>
> Команды ниже рассчитаны на Windows (PowerShell). Для Linux/macOS отличия указаны в отдельных строках.
> Места, где я не видел вашего проекта и сделал допущение, помечены **(проверьте)**.
>

## 1. Что нужно установить


| Что     | Версия                                                                                 | Зачем                                |
|------------|----------------------------------------------------------------------------------------------|-------------------------------------------|
| Python     | 3.12+ (в коде используется `datetime.UTC`, нужен 3.11 или выше) | бэкенд                              |
| PostgreSQL | 14+                                                                                          | основная и тестовая БД |
| Node.js    | 18+ (лучше 20 LTS)                                                                      | фронтенд                          |
| Git        | любая                                                                                   | репозиторий                    |


## 2. Запуск в Docker (всё сразу)

Из корня репозитория:

```powershell
docker compose up --build
```

Откройте http://localhost:8080 и войдите администратором из `.env` (`ADMIN_LOGIN` / `ADMIN_PASSWORD`).


| Адрес                 | Что                                                                                                                            |
|----------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| http://localhost:8080      | приложение (собранный фронтенд на nginx; `/api` и `/ws` проксируются на бэкенд) |
| http://localhost:8000/docs | Swagger бэкенда                                                                                                            |
| `localhost:5434`           | PostgreSQL для pgAdmin (логин и пароль из `.env`, БД `planner_db`)                                             |


Что происходит при запуске:

1. `db`: PostgreSQL 16, данные в томе `planner_pgdata` (между запусками сохраняются); остальные сервисы ждут его готовности.
2. `backend`: `entrypoint.sh` применяет миграции, засевает роли (`scripts.seed_roles`), создаёт администратора (`scripts.bootstrap_admin`, идемпотентно) и запускает `uvicorn`. Эталон скрипта лежит в `backend/entrypoint.reference.sh`: сверьте со своим, свой не заменяйте. Важно, чтобы был `--host 0.0.0.0`, иначе сервер не виден снаружи контейнера.
3. `frontend`: `npm run build` (`VITE_API_URL=/api/v1`, `VITE_USE_MOCK=false`) и nginx, который отдаёт `dist/` и проксирует запросы. Браузер ходит на один адрес, поэтому CORS не нужен.


Команды:

```powershell
docker compose up -d                   # запустить в фоне  
docker compose logs -f backend         # логи бэкенда  
docker compose up -d --build backend   # пересобрать бэкенд (frontend для фронтенда)  
docker compose down                    # остановить (данные БД сохраняются)  
docker compose down -v                 # остановить и УДАЛИТЬ данные БД
```

После слияния с основной веткой достаточно `docker compose up -d --build`: миграции применятся при старте. Правки фронтенда и переменных `VITE_*` в Docker видны только после пересборки (`--build`).

## 1. Запуск для разработки

## 2. Базы данных

Нужны две БД: рабочая и отдельная тестовая. Тесты создают и удаляют в тестовой БД все таблицы, **не указывайте в `TEST_DATABASE_URL` рабочую базу**.

В примере `../.env` рабочая БД на порту 5432, тестовая на 5433. Это либо два экземпляра PostgreSQL, либо одна БД на двух портах. Проще всего второй экземпляр поднять в Docker:

```bash
docker run -d --name planner-test-db -e POSTGRES_PASSWORD=ваш_пароль -e POSTGRES_DB=planner_test_db -p 5433:5432 postgres:16
```

Рабочую БД создайте один раз (если её ещё нет):

```bash
psql -U postgres -h localhost -p 5432 -c "CREATE DATABASE planner_db;"
```

Если вы используете один экземпляр PostgreSQL на порту 5432, создайте в нём вторую базу `planner_test_db` и поменяйте порт в `TEST_DATABASE_URL` на 5432.

## 3. Бэкенд

Бэкенд запускается одной командой через entrypoint.sh. Скрипт сам применяет миграции (alembic upgrade head), создаёт первого администратора (python -m scripts.bootstrap_admin) и запускает uvicorn. Отдельно ничего из этого запускать не нужно.

### 3.1. Окружение

```powershell
cd .\backend\        
python -m venv .venv        
.\.venv\Scripts\Activate.ps1        # Linux/macOS: source .venv/bin/activate        
pip install -r requirements.txt
```

### 3.2. Файл `../.env`

Создайте `../.env` в корне проекта.

```env
# Рабочая БД (драйвер asyncpg, как и у тестовой)        
DATABASE_URL=postgresql+asyncpg://postgres:ваш_пароль@localhost:5432/planner_db        
# Тестовая БД. Драйвер asyncpg: через него работают тесты и приложение        
TEST_DATABASE_URL=postgresql+asyncpg://postgres:ваш_пароль@localhost:5433/planner_test_db        

# JWT        
SECRET_KEY=длинная_случайная_строка        
ALGORITHM=HS256        
ACCESS_TOKEN_EXP_MINUTES=15
```

Замечания:

- **`SECRET_KEY`.** Значение из примера (`super_secret_key_for_jwt_12345`) годится только для локальной разработки. Для любого общего стенда сгенерируйте своё.
- **`ACCESS_TOKEN_EXP_MINUTES`.** Сейчас 15 минут.
- Пароль в URL с символами `@`, `:`, `/`, `#` нужно кодировать (`@` → `%40`).

### 3.3. Запуск

Из корня бэкенда, с активированным виртуальным окружением:

```
sh entrypoint.sh        # Windows: в Git Bash или WSL; Linux/macOS: в терминале
```

Проверка: Swagger на http://localhost:8000/docs, все маршруты начинаются с `/api`.

Если какой-то шаг завершится ошибкой, `entrypoint.sh` остановится и сервер не запустится (из-за `set -e`). Причина будет в выводе.

### 3.4. Тесты

```powershell
pytest                              # все тесты        
pytest tests/modules/teams -v       # один модуль        
pytest -x -q                        # остановиться на первой ошибке
```

Тестовая БД из `TEST_DATABASE_URL` должна быть доступна. Таблицы создаются и удаляются автоматически, каждый тест идёт в откатываемой транзакции.

Если все тесты падают на старте с `NoReferencedTableError`, значит, новую модель не добавили в `app/core/models_registry.py`.

## 4. Фронтенд

Создайте в директории фронтенда файл .env.local копируйте содержимое файла .env.example,
замените VITE_USE_MOCK=true на VITE_USE_MOCK=false

```powershell
cd .\frontend\        
npm install        
npm run dev
```

Откройте адрес из вывода (по умолчанию Vite: http://localhost:5173).

Адрес бэкенда фронтенд берёт из переменной окружения или прокси Vite.

```env
VITE_API_URL=http://localhost:8000/api
```

Если фронтенд на другом порту, чем бэкенд, браузер потребует CORS. Проверьте, что в `main.py` в `CORSMiddleware` разрешён адрес фронтенда (`http://localhost:5173`) и методы `GET`, `POST`, `PATCH`, `DELETE`. Если токен хранится в cookie, нужен ещё `allow_credentials=True` и точный список адресов, без `*`.

## 5. Порядок запуска с нуля

1. Поднять PostgreSQL (рабочую и тестовую БД).
2. Создать `../.env`.
3. `pip install -r requirements.txt`, затем `alembic upgrade head`.
4. Завести первого администратора (п. 3.5).
5. `uvicorn app.main:app --reload`.
6. В другом терминале: `npm install`, `npm run dev`.
7. Открыть фронтенд, войти администратором.


## 6. Частые проблемы


| Симптом                                                           | Причина и решение                                                                                                               |
|--------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------|
| `password authentication failed`                                         | Неверный пароль или порт в `DATABASE_URL`; проверьте, что БД запущена на нужном порту |
| `alembic` не видит БД                                           | Alembic использует `DATABASE_URL` с драйвером `psycopg`: установите `psycopg[binary]`                            |
| Тесты падают с `NoReferencedTableError`                      | Не импортирована модель в `models_registry.py` (напр., `Sprint`, `Protocol`)                                         |
| Все эндпоинты нового модуля дают 404         | Роутер не подключён в `main.py` (`app.include_router(router, prefix="/api")`)                                                |
| Вход возвращает 500                                        | Названия ролей в БД не совпадают с `ROLE_BY_NAME`                                                                  |
| Пользователя часто выбрасывает на вход | `ACCESS_TOKEN_EXP_MINUTES=15`, увеличьте срок                                                                                     |
| Ошибки CORS в консоли браузера                     | Адрес фронтенда не добавлен в `CORSMiddleware`                                                                        |
| `Multiple head revisions`                                                | Склейте головы: `alembic merge` (п. 3.3)                                                                                         |


 
