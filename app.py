import argparse
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

from storage import DB_PATH, add_item, init_db, list_items, update_item


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = (json.dumps(data, ensure_ascii=False) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Content-Type must be application/json")
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid Content-Length") from None
        if not 0 < size <= 8192:
            raise ValueError("Body must contain 1 to 8192 bytes")
        raw = self.rfile.read(size)
        if len(raw) != size:
            raise ValueError("Incomplete body")
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("Invalid JSON") from None

    def database_error(self, error):
        self.log_error("Database error: %s", error)
        self.send_json(500, {"error": "database unavailable"})

    @staticmethod
    def validate_payload(data):
        """Проверить тело запроса, вернуть (title, topic) или бросить ValueError."""
        if not isinstance(data, dict):
            raise ValueError("Body must be a JSON object")
        title = data.get("title")
        topic = data.get("topic")
        if not isinstance(title, str) or not isinstance(topic, str):
            raise ValueError("Fields 'title' and 'topic' must be strings")
        if not title.strip() or not topic.strip():
            raise ValueError("Fields 'title' and 'topic' must not be blank")
        return title.strip(), topic.strip()

    def do_GET(self):
        parsed = urlsplit(self.path)
        path = parsed.path
        if path == "/health":
            self.send_json(200, {"status": "ok"})
            return
        if path == "/api/items":
            query = parse_qs(parsed.query)
            topic_values = query.get("topic")
            topic = topic_values[0] if topic_values else None
            try:
                self.send_json(200, {"items": list_items(topic)})
            except sqlite3.Error as error:
                self.database_error(error)
            return
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if urlsplit(self.path).path != "/api/items":
            self.send_json(404, {"error": "not found"})
            return
        try:
            data = self.read_json()
            title, topic = self.validate_payload(data)
            item = add_item(title, topic)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        except sqlite3.Error as error:
            self.database_error(error)
            return
        self.send_json(201, item)

    def do_PUT(self):
        parsed = urlsplit(self.path)
        path = parsed.path
        prefix = "/api/items/"
        if not path.startswith(prefix):
            self.send_json(404, {"error": "not found"})
            return
        raw_id = path[len(prefix):]
        if not raw_id.isdigit() or int(raw_id) <= 0:
            self.send_json(400, {"error": "id must be a positive integer"})
            return
        item_id = int(raw_id)

        # Сначала проверяем тело, затем обновляем.
        try:
            data = self.read_json()
            title, topic = self.validate_payload(data)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return

        try:
            updated = update_item(item_id, title, topic)
        except sqlite3.Error as error:
            self.database_error(error)
            return

        if updated is None:
            self.send_json(404, {"error": "item not found"})
            return
        self.send_json(200, updated)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    init_db()
    print(f"Database: {DB_PATH}", flush=True)
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        print(f"Listening on {args.host}:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()