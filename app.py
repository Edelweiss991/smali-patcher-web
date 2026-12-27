from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re

ROOT = Path(__file__).parent
STATIC_FILES = {
    "/": ROOT / "static" / "index.html",
    "/static/styles.css": ROOT / "static" / "styles.css",
    "/static/app.js": ROOT / "static" / "app.js",
}
MAX_REQUEST_BYTES = 64 * 1024
KEY_PATTERN = re.compile(r"[A-Za-z0-9_.-]{1,128}\Z")


def preview_config(text, key, new_value):
    if not isinstance(text, str) or not isinstance(key, str) or not isinstance(new_value, str):
        raise ValueError("Config, key, and value must be text.")
    if not KEY_PATTERN.fullmatch(key):
        raise ValueError("Key may contain only letters, numbers, dots, underscores, and hyphens.")
    if "\n" in new_value or "\r" in new_value:
        raise ValueError("New value must fit on one line.")

    target = re.compile(r"^([ \t]*" + re.escape(key) + r"[ \t]*=[ \t]*)(.*)$")
    result = []
    matches = 0

    for line in text.splitlines(keepends=True):
        if line.endswith("\r\n"):
            body, ending = line[:-2], "\r\n"
        elif line.endswith(("\n", "\r")):
            body, ending = line[:-1], line[-1:]
        else:
            body, ending = line, ""

        match = target.fullmatch(body)
        if match:
            matches += 1
            result.append(match.group(1) + new_value + ending)
        else:
            result.append(line)

    if matches == 0:
        raise ValueError("No matching key=value line was found.")
    if matches > 1:
        raise ValueError("The key appears more than once; make it unique before previewing.")
    return "".join(result)


class RequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        file_path = STATIC_FILES.get(self.path)
        if file_path is None:
            self.send_error(404)
            return

        try:
            body = file_path.read_bytes()
        except OSError:
            self.send_error(500)
            return

        content_type = {
            "/": "text/html; charset=utf-8",
            "/static/styles.css": "text/css; charset=utf-8",
            "/static/app.js": "text/javascript; charset=utf-8",
        }[self.path]
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/preview":
            self.send_error(404)
            return

        try:
            request_size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self.send_error(411)
            return
        if request_size < 0:
            self.send_error(400)
            return
        if request_size > MAX_REQUEST_BYTES:
            self.send_error(413)
            return

        try:
            payload = json.loads(self.rfile.read(request_size).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "Request body must be valid UTF-8 JSON."})
            return
        if not isinstance(payload, dict):
            self._send_json(400, {"error": "Request body must be a JSON object."})
            return

        try:
            result = preview_config(payload.get("config"), payload.get("key"), payload.get("value"))
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        self._send_json(200, {"preview": result})

    def log_message(self, format_string, *args):
        super().log_message(format_string, *args)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), RequestHandler)
    print("Smali Patcher Web is running at http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()
