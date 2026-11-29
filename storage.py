import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "catalogue.db"
SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    topic TEXT NOT NULL
)
"""


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH, autocommit=False)) as con:
        with con:
            con.execute(SCHEMA)


def list_items(topic=None):
    """Вернуть все записи или только по точному совпадению topic."""
    with closing(sqlite3.connect(DB_PATH, autocommit=False)) as con:
        con.row_factory = sqlite3.Row
        if topic is None:
            rows = con.execute(
                "SELECT id, title, topic FROM items ORDER BY id"
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT id, title, topic FROM items WHERE topic = ? ORDER BY id",
                (topic,),
            ).fetchall()
        return [dict(row) for row in rows]


def add_item(title, topic):
    with closing(sqlite3.connect(DB_PATH, autocommit=False)) as con:
        with con:
            cursor = con.execute(
                "INSERT INTO items (title, topic) VALUES (?, ?)",
                (title, topic),
            )
            return {"id": cursor.lastrowid, "title": title, "topic": topic}


def update_item(item_id, title, topic):
    """Обновить запись по id. Вернуть обновлённый dict или None, если не найдено."""
    with closing(sqlite3.connect(DB_PATH, autocommit=False)) as con:
        with con:
            cursor = con.execute(
                "UPDATE items SET title = ?, topic = ? WHERE id = ?",
                (title, topic, item_id),
            )
            if cursor.rowcount == 0:
                return None
            return {"id": item_id, "title": title, "topic": topic}