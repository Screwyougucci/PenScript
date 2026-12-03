from urllib.error import HTTPError
from urllib.request import urlopen

from penscript.web import PenScriptWebApp


def test_http_get_route_and_404():
    app = PenScriptWebApp()
    app.get("/health", lambda: "healthy")
    server, thread = app.start_background()
    host, port = server.server_address
    try:
        with urlopen(f"http://{host}:{port}/health", timeout=3) as response:
            assert response.status == 200
            assert response.read().decode() == "healthy"
        try:
            urlopen(f"http://{host}:{port}/missing", timeout=3)
        except HTTPError as error:
            assert error.code == 404
            assert error.read().decode() == "Not found"
        else:
            raise AssertionError("Expected a 404 response")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_route_rejects_invalid_path():
    app = PenScriptWebApp()
    try:
        app.get("health", lambda: "no")
    except ValueError as error:
        assert "start with '/'" in str(error)
    else:
        raise AssertionError("Expected invalid route path to fail")
