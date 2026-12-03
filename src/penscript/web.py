"""Small standard-library HTTP server used by PenScript backend programs.

This is an early development server, not a hardened production server.
"""
from __future__ import annotations

import json
import inspect
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Callable
from urllib.parse import urlsplit


class PenScriptHTTPError(Exception):
    """An intentional HTTP response raised by a PenScript route."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class PenScriptWebApp:
    MAX_BODY_BYTES = 1_048_576

    def __init__(self):
        self.routes: dict[tuple[str, str], Callable[[Any], str]] = {}

    def route(self, method: str, path: str, callback: Callable[[Any], str]) -> None:
        method = method.upper()
        if method not in {"GET", "POST"}:
            raise ValueError("Only GET and POST routes are supported in this prototype.")
        if not path.startswith("/") or "?" in path or "#" in path:
            raise ValueError("A route path must start with '/' and must not contain a query or fragment.")
        self.routes[(method, path)] = callback

    def get(self, path: str, callback: Callable[[Any], str]) -> None:
        self.route("GET", path, callback)

    def post(self, path: str, callback: Callable[[Any], str]) -> None:
        self.route("POST", path, callback)

    def make_handler(self):
        app = self

        class Handler(BaseHTTPRequestHandler):
            def _dispatch(self, method: str):
                path = urlsplit(self.path).path
                callback = app.routes.get((method, path))
                if callback is None:
                    self._reply(404, b"Not found", "text/plain; charset=utf-8")
                    return

                payload = None
                if method == "POST":
                    try:
                        length = int(self.headers.get("Content-Length", "0"))
                    except ValueError:
                        self._reply(400, b"Invalid content length", "text/plain; charset=utf-8")
                        return
                    if length < 0 or length > app.MAX_BODY_BYTES:
                        self._reply(413, b"Request body too large", "text/plain; charset=utf-8")
                        return
                    try:
                        raw = self.rfile.read(length)
                        payload = json.loads(raw.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        self._reply(400, b"Expected a valid JSON request body", "text/plain; charset=utf-8")
                        return

                try:
                    try:
                        parameters = inspect.signature(callback).parameters.values()
                        accepts_headers = len(inspect.signature(callback).parameters) >= 2 or any(
                            item.kind == inspect.Parameter.VAR_POSITIONAL for item in parameters
                        )
                    except (TypeError, ValueError):
                        accepts_headers = False
                    result = callback(payload, dict(self.headers.items())) if accepts_headers else callback(payload)
                    body = str(result).encode("utf-8")
                    content_type = "application/json; charset=utf-8" if method == "POST" else "text/plain; charset=utf-8"
                    self._reply(200, body, content_type)
                except PenScriptHTTPError as error:
                    self._reply(error.status, str(error).encode("utf-8"), "text/plain; charset=utf-8")
                except Exception:
                    self._reply(500, b"Internal server error", "text/plain; charset=utf-8")

            def _reply(self, status: int, body: bytes, content_type: str):
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self._dispatch("GET")

            def do_POST(self):
                self._dispatch("POST")

            def log_message(self, format, *args):
                return

        return Handler

    def create_server(self, host: str = "127.0.0.1", port: int = 3000) -> ThreadingHTTPServer:
        if not isinstance(port, int) or isinstance(port, bool) or not 0 <= port <= 65535:
            raise ValueError("The server port must be between 0 and 65535.")
        return ThreadingHTTPServer((host, port), self.make_handler())

    def serve(self, host: str = "127.0.0.1", port: int = 3000) -> None:
        server = self.create_server(host, port)
        print(f"PenScript server listening on http://{host}:{server.server_address[1]}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()

    def start_background(self, host: str = "127.0.0.1", port: int = 0):
        """Start a server in a daemon thread; primarily useful for tests and embedding."""
        server = self.create_server(host, port)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server, thread
