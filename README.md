# Микросервисы на FastAPI: ToDo и Short URL

Два независимых микросервиса на **FastAPI**. Данные хранятся в **SQLite**, сервисы упакованы в **Docker**-образы с **именованными томами** для сохранения данных и опубликованы на **Docker Hub**.

| Сервис | Папка | Локальный порт | Портов в Docker | Том |
|---|---|---|---|---|
| ToDo-сервис | `todo_app/` | 8000 | `8000:80` | `todo_data` |
| Сервис сокращения ссылок | `shorturl_app/` | 8001 | `8001:80` | `shorturl_data` |

**Ссылки**

- GitHub: https://github.com/KateF20/todo-isd
- Docker Hub: https://hub.docker.com/r/katef20/todo-service и https://hub.docker.com/r/katef20/shorturl-service

---

## Структура репозитория

```
todo-isd/
├── todo_app/
│   ├── main.py            # FastAPI-app и CRUD-endpoints
│   ├── database.py        # подключение к SQLite, создание таблиц при старте
│   ├── schemas.py         # Pydantic-модели
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── shorturl_app/
│   ├── main.py            # /shorten, редирект, /stats
│   ├── database.py        # подключение к SQLite, создание таблиц при старте
│   ├── schemas.py         # Pydantic-модели
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── .gitignore
└── README.md
```

Каждый сервис — отдельное FastAPI-приложение со своими зависимостями, Dockerfile и базой SQLite.

---

## Сервисы

### ToDo-сервис

CRUD-операции для списка задач. Данные хранятся в таблице `items` файла `data/todo.db`.

| Метод | Эндпоинт | Описание |
|---|---|---|
| `POST` | `/items` | Создание задачи: `title`, необязательный `description`, `completed` (по умолчанию `false`) |
| `GET` | `/items` | Список всех задач |
| `GET` | `/items/{task_id}` | Задача по её id (404, если не найдена) |
| `PUT` | `/items/{task_id}` | Обновление задачи по её id; меняются только переданные поля |
| `DELETE` | `/items/{task_id}` | Удаление задачи по её id (204 при успехе) |

### Сервис сокращения ссылок

Создаёт короткие ссылки для длинных URL, перенаправляет по короткому идентификатору и показывает информацию о ссылке. Данные (`short_id: full_url`) хранятся в таблице `urls` файла `data/shorturl.db`.

| Метод | Эндпоинт | Описание |
|---|---|---|
| `POST` | `/shorten` | Принимает `{"url": "..."}`, возвращает короткую ссылку |
| `GET` | `/{short_id}` | Перенаправляет (307) на полный URL, 404 если идентификатор не найден |
| `GET` | `/stats/{short_id}` | Возвращает JSON с полным URL, временем создания и числом переходов |

Короткий идентификатор — 6 случайных символов (`a-z`, `A-Z`, `0-9`), генерируется модулем `secrets`.

### Общее для обоих сервисов

- Автоматическая документация API по адресу **`/docs`** (Swagger UI).
- Таблица SQLite **создаётся автоматически при запуске**, если её ещё нет (`CREATE TABLE IF NOT EXISTS` в lifespan-обработчике FastAPI).
- Файл базы данных лежит в директории `data/` (внутри контейнера — `/app/data`), которая подключается как Docker-том. Путь можно изменить переменной окружения `DATA_DIR`.

---

## Локальный запуск

Нужен Python 3.12+.

```bash
git clone https://github.com/KateF20/todo-isd.git
cd todo-isd

python3 -m venv .venv
source .venv/bin/activate
pip install -r todo_app/requirements.txt
```

ToDo-сервис:

```bash
cd todo_app
uvicorn main:app --reload --port 8000
```

Сервис сокращения ссылок (во втором терминале, с активированным venv):

```bash
cd shorturl_app
uvicorn main:app --reload --port 8001
```

Документация: http://127.0.0.1:8000/docs и http://127.0.0.1:8001/docs

---

## Запуск через Docker

Каждый Dockerfile устанавливает зависимости (`pip install -r requirements.txt`), копирует код сервиса, объявляет `VOLUME /app/data` и запускает Uvicorn на порту 80.

### Сборка образов

```bash
docker build -t katef20/todo-service:latest todo_app/
docker build -t katef20/shorturl-service:latest shorturl_app/
```

### Создание именованных томов

```bash
docker volume create todo_data
docker volume create shorturl_data
```

### Запуск контейнеров

```bash
docker run -d --name todo -p 8000:80 -v todo_data:/app/data katef20/todo-service:latest
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data katef20/shorturl-service:latest
```

Документация: http://localhost:8000/docs и http://localhost:8001/docs

### Запуск образов с Docker Hub

Образы публичные, поэтому их можно запустить на любом хосте с Docker, не клонируя репозиторий:

```bash
docker run -d -p 8000:80 -v todo_data:/app/data katef20/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data katef20/shorturl-service:latest
```

---

## Тестирование

Сервисы можно проверить в браузере через `/docs` или с помощью `curl`.

### ToDo-сервис

```bash
# создать задачу
curl -X POST http://localhost:8000/items \
     -H "Content-Type: application/json" \
     -d '{"title": "Купить молоко", "description": "овсяное"}'

# список всех задач
curl http://localhost:8000/items

# одна задача
curl http://localhost:8000/items/1

# обновить задачу
curl -X PUT http://localhost:8000/items/1 \
     -H "Content-Type: application/json" \
     -d '{"completed": true}'

# удалить задачу
curl -i -X DELETE http://localhost:8000/items/1
```

### Сервис сокращения ссылок

```bash
# создать короткую ссылку
curl -X POST http://localhost:8001/shorten \
     -H "Content-Type: application/json" \
     -d '{"url": "https://github.com/KateF20/todo-isd"}'

# перейти по ссылке (видны статус 307 и заголовок Location)
curl -i http://localhost:8001/aB3xYz

# информация о ссылке
curl http://localhost:8001/stats/aB3xYz
```

> Редирект удобнее проверять через `curl -i` или открыв короткую ссылку в адресной строке браузера. В Swagger UI браузер блокирует переход на внешний сайт (CORS), поэтому «Try it out» показывает «Failed to fetch», хотя сервис работает.

### Сохранение данных после перезапуска контейнера

```bash
# удалить контейнеры
docker rm -f todo shorturl

# запустить новые контейнеры с теми же томами
docker run -d --name todo -p 8000:80 -v todo_data:/app/data katef20/todo-service:latest
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data katef20/shorturl-service:latest

# созданные ранее данные на месте
curl http://localhost:8000/items
curl http://localhost:8001/stats/aB3xYz
```

Контейнеры новые, но файлы SQLite хранятся в именованных томах, поэтому задачи и короткие ссылки переживают перезапуск.

---

## Публикация на Docker Hub

```bash
docker login
docker push katef20/todo-service:latest
docker push katef20/shorturl-service:latest
```

---

## Работа с Git

- `main` — релизы
- `develop` — интеграционная ветка
- `feature/*` — отдельная ветка на каждую задачу (`feature/todo_app`, `feature/shorturl_app`, `feature/docker`), вливается в `develop` через pull request
___

## Использование ИИ

При выполнении задания я использовала ИИ-ассистента Claude (Anthropic): для разбора требований и планирования работы, генерации Docker-файлов и черновика этого README. Основой послужили примеры с вебинаров курса. Весь код я разобрала, адаптировала под задание и проверила вручную через `/docs` и `curl`, локально и в Docker-контейнерах.
