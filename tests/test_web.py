from urllib.error import HTTPError
from urllib.request import urlopen

from penscript.web import PenScriptWebApp


def test_http_get_route_and_404():
    app = PenScriptWebApp()
    app.get("/health", lambda _: "healthy")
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
        app.get("health", lambda _: "no")
    except ValueError as error:
        assert "start with '/'" in str(error)
    else:
        raise AssertionError("Expected invalid route path to fail")



def test_http_post_json_route():
    import json
    from urllib.request import Request

    app = PenScriptWebApp()
    app.post("/echo", lambda payload: json.dumps(payload))
    server, thread = app.start_background()
    host, port = server.server_address
    try:
        request = Request(
            f"http://{host}:{port}/echo",
            data=b'{"message":"hello"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=3) as response:
            assert response.status == 200
            assert response.headers["Content-Type"].startswith("application/json")
            assert json.loads(response.read().decode()) == {"message": "hello"}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_http_post_rejects_invalid_json():
    from urllib.error import HTTPError
    from urllib.request import Request

    app = PenScriptWebApp()
    app.post("/echo", lambda payload: "unexpected")
    server, thread = app.start_background()
    host, port = server.server_address
    try:
        request = Request(
            f"http://{host}:{port}/echo",
            data=b"not-json",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urlopen(request, timeout=3)
        except HTTPError as error:
            assert error.code == 400
        else:
            raise AssertionError("Expected invalid JSON to be rejected")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
