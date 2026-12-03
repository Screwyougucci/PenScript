"""Small standard-library HTTP server used by PenScript backend programs.

This is an early development server, not a hardened production server.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Callable
from urllib.parse import urlsplit


class PenScriptWebApp:
    def __init__(self):
        self.routes: dict[str, Callable[[], str]] = {}

    def get(self, path: str, callback: Callable[[], str]) -> None:
        if not path.startswith("/") or "?" in path or "#" in path:
            raise ValueError("A route path must start with '/' and must not contain a query or fragment.")
        self.routes[path] = callback

    def make_handler(self):
        app = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = urlsplit(self.path).path
                callback = app.routes.get(path)
                if callback is None:
                    body = b"Not found"
                    self.send_response(404)
                else:
                    try:
                        body = str(callback()).encode("utf-8")
                        self.send_response(200)
                    except Exception:
                        body = b"Internal server error"
                        self.send_response(500)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)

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
