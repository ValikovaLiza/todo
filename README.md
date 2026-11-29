# Микросервисы: ToDo и Short URL

Два независимых сервиса на **FastAPI** с хранением данных в **SQLite**. Каждый сервис упакован в Docker-контейнер, а база лежит в именованном томе, поэтому данные сохраняются после перезапуска контейнера.

| Сервис | Папка | Порт на хосте | Образ на Docker Hub | Файл БД |
|---|---|---|---|---|
| ToDo | `todo/` | 8000 | `dellian/todo-service` | `todo.db` |
| Short URL | `shortUrl/` | 8001 | `dellian/shorturl-service` | `shorturl.db` |

Внутри контейнеров оба сервиса слушают порт 80.

## Структура репозитория
```
.
├── todo/
│ ├── app/
│ │ ├── __init__.py
│ │ └── main.py
│ ├── Dockerfile
│ ├── requirements.txt
│ └── .dockerignore
├── shortUrl/
│ ├── app/
│ │ ├── __init__.py
│ │ └── main.py
│ ├── Dockerfile
│ ├── requirements.txt
│ └── .dockerignore
├── .gitignore
└── README.md
```


### ToDo-сервис

| Метод | Путь | Описание |
|---|---|---|
| POST | `/items` | Создать задачу (`title`, `description?`, `completed=false`) |
| GET | `/items` | Получить список задач |
| GET | `/items/{item_id}` | Получить задачу по ID |
| PUT | `/items/{item_id}` | Обновить задачу |
| DELETE | `/items/{item_id}` | Удалить задачу |

Документация: http://localhost:8000/docs

### Short URL-сервис

| Метод | Путь | Описание |
|---|---|---|
| POST | `/shorten` | Принимает `{"url": "..."}`, возвращает короткую ссылку |
| GET | `/{short_id}` | Перенаправляет (HTTP 307) на полный URL |
| GET | `/stats/{short_id}` | Возвращает JSON-файл с информацией о ссылке |

Документация: http://localhost:8001/docs

> Кнопка **Execute** для `GET /{short_id}` в Swagger может показывать `Failed to fetch`. Это ограничение CORS в браузере. Работоспособность можно проверить ссылкой https://httpbin.org/get

## Запуск через Docker

### Требования

- Docker Desktop (`docker --version`)

### 1. Создать тома

```bash
docker volume create todo_data
docker volume create shorturl_data
```

### 2. Запустить из опубликованных образов

```bash
docker run -d --name todo -p 8000:80 -v todo_data:/app/data dellian/todo-service:latest
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data dellian/shorturl-service:latest
```

### 3. Или собрать образы локально

Команды выполняйте из корня репозитория.

```bash
docker build -t <dockerhub_user>/todo-service:latest ./todo
docker build -t <dockerhub_user>/shorturl-service:latest ./shortUrl
```

После сборки запустите контейнеры командами из пункта 2.

### Остановка и удаление

```bash
docker rm -f todo shorturl
```

Удалить данные полностью можно командой `docker volume rm todo_data shorturl_data`.

Образы доступны на Docker Hub:

- ToDo: https://hub.docker.com/r/dellian/todo-service
- Short URL: https://hub.docker.com/r/dellian/shorturl-service

## Локальный запуск без Docker

Требуется Python 3.12 или новее.

### ToDo

```powershell
cd todo
python -m venv .venv
.venv\Scripts\Activate
pip install -r requirements.txt
$env:DATA_DIR = ".\data"
uvicorn app.main:app --port 8000
```

### Short URL

```powershell
cd shortUrl
python -m venv .venv
.venv\Scripts\Activate
pip install -r requirements.txt
$env:DATA_DIR = ".\data"
uvicorn app.main:app --port 8001
```

Переменная `DATA_DIR` задаёт папку для файла базы. По умолчанию это `/app/data`, как в контейнере. Папка и таблица создаются автоматически при старте.
