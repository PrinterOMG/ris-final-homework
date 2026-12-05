# Итоговая работа по разработке информационных систем

В проекте два сервиса на FastAPI. ToDo позволяет создавать, смотреть, менять и удалять задачи. Short URL сокращает ссылки и перенаправляет на исходный адрес. Каждый сервис хранит данные в своей базе SQLite.

## Локальный запуск

### Через uv

Из корня проекта нужно запустить по одной команде в отдельных терминалах.

```bash
uv --directory todo_app run --locked --python 3.12 uvicorn main:app --port 8000
uv --directory shorturl_app run --locked --python 3.12 uvicorn main:app --port 8001
```

### Через venv и pip

Нужен Python 3.12. Нужно запустить команды из корня проекта, каждый сервис в отдельном терминале.

**ToDo**

```bash
python3.12 -m venv todo_app/.venv
todo_app/.venv/bin/python -m pip install -r todo_app/requirements.txt
todo_app/.venv/bin/python -m uvicorn todo_app.main:app --port 8000
```

**Short URL**

```bash
python3.12 -m venv shorturl_app/.venv
shorturl_app/.venv/bin/python -m pip install -r shorturl_app/requirements.txt
shorturl_app/.venv/bin/python -m uvicorn shorturl_app.main:app --port 8001
```

## Запуск через Docker

Готовые образы на Docker Hub

- [ToDo — gkitaev/todo-service:latest](https://hub.docker.com/r/gkitaev/todo-service/tags)
- [Short URL — gkitaev/shorturl-service:latest](https://hub.docker.com/r/gkitaev/shorturl-service/tags)

Чтобы собрать образы локально, выполни команды из корня проекта.

```bash
docker build -t netology-todo:local ./todo_app
docker build -t netology-shorturl:local ./shorturl_app

docker volume create todo_data
docker volume create shorturl_data

docker run -d -p 8000:80 -v todo_data:/app/data netology-todo:local
docker run -d -p 8001:80 -v shorturl_data:/app/data netology-shorturl:local
```

Базы хранятся в именованных томах, поэтому данные сохраняются при пересоздании контейнеров.

Проверить API можно через Swagger: [ToDo](http://localhost:8000/docs) и [Short URL](http://localhost:8001/docs).

## Проверка через curl

### ToDo

![Создание, просмотр, изменение и удаление задачи](screenshots/todo.png)

### Short URL

![Создание короткой ссылки, редирект и просмотр статистики](screenshots/short-url.png)
