# Лабораторная работа: SQLite и Python API

Каталог учебных материалов с фильтрацией по теме и изменением записи через HTTP.
Данные хранятся в SQLite и сохраняются после перезапуска.

## Запуск

```bash
python3 app.py --host 127.0.0.1 --port 8001
```

Сервер создаёт `data/catalogue.db` при первом запуске и слушает `http://127.0.0.1:8001`.

## Порядок создания исходных материалов

1. `GET /health` → `{"status": "ok"}`
2. `POST /api/items` × 4:

```bash
curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"title": "Основы Python", "topic": "python"}' \
  http://127.0.0.1:8001/api/items
# → {"id": 1, "title": "Основы Python", "topic": "python"}

curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"title": "Функции в Python", "topic": "python"}' \
  http://127.0.0.1:8001/api/items
# → {"id": 2, "title": "Функции в Python", "topic": "python"}

curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"title": "Команды Linux", "topic": "linux"}' \
  http://127.0.0.1:8001/api/items
# → {"id": 3, "title": "Команды Linux", "topic": "linux"}

curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"title": "Права доступа", "topic": "linux"}' \
  http://127.0.0.1:8001/api/items
# → {"id": 4, "title": "Права доступа", "topic": "linux"}
```

## Фактические ответы

### Корректный PUT (`PUT /api/items/1`)

```bash
curl -i -X PUT -H 'Content-Type: application/json' \
  --data-binary @update_item.json \
  http://127.0.0.1:8001/api/items/1
```

```
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 72

{"id": 1, "title": "Обновлённый материал", "topic": "linux"}
```

### Ошибочный PUT (пустой title)

```bash
curl -i -X PUT -H 'Content-Type: application/json' \
  -d '{"title": "   ", "topic": "linux"}' \
  http://127.0.0.1:8001/api/items/1
```

```
HTTP/1.1 400 Bad Request
{"error": "Fields 'title' and 'topic' must not be blank"}
```

Ошибочный PUT не меняет данные: запись с `id=1` остаётся прежней.

### PUT несуществующего id

```
HTTP/1.1 404 Not Found
{"error": "item not found"}
```

### Фильтр после изменения темы

```bash
curl -s 'http://127.0.0.1:8001/api/items?topic=python'
# → {"items": [{"id": 2, "title": "Функции в Python", "topic": "python"}]}

curl -s 'http://127.0.0.1:8001/api/items?topic=linux'
# → {"items": [
#      {"id": 1, "title": "Обновлённый материал", "topic": "linux"},
#      {"id": 3, "title": "Команды Linux", "topic": "linux"},
#      {"id": 4, "title": "Права доступа", "topic": "linux"}
#    ]}

curl -s 'http://127.0.0.1:8001/api/items?topic=unknown'
# → {"items": []}
```

Запись `id=1` исчезла из выборки `python` и появилась в `linux`.

## Проверка сохранения после перезапуска

1. Остановить сервер (`Ctrl+C`).
2. Запустить снова: `python3 app.py --port 8001`.
3. `GET /api/items?topic=linux` — запись `id=1` с заголовком `"Обновлённый материал"` присутствует.
4. Сверка с базой:

```bash
sqlite3 data/catalogue.db 'SELECT id, title, topic FROM items ORDER BY id;'
```

Ожидаемый вывод:

```
1|Обновлённый материал|linux
2|Функции в Python|python
3|Команды Linux|linux
4|Права доступа|linux
```

Создание базы с нуля повторяется командами из раздела «Порядок создания исходных материалов».

## `.gitignore`

```
data/
*.db
*.db-journal
*.db-wal
*.db-shm
__pycache__/
*.pyc
.venv/
```