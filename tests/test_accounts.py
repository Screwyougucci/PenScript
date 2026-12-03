import sqlite3

import pytest

from penscript import Interpreter, PenScriptError


def execute(source, tmp_path):
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=lambda _: None)
    interpreter.run(source)
    return interpreter


def test_create_account_login_and_require_account(tmp_path):
    db = tmp_path / "accounts.db"
    interpreter = execute(
        f'make accounts be secure accounts at "{db}"\n'
        'create account with username "alex" and password "a very long test password"\n'
        'log in "alex" with password "a very long test password" as session\n'
        'require account using session',
        tmp_path,
    )
    assert interpreter.variables["new_account"]["username"] == "alex"
    assert interpreter.variables["current_account"]["username"] == "alex"
    assert interpreter.variables["current_account"]["role"] == "member"
    assert len(interpreter.variables["session"]) > 30


def test_passwords_and_session_tokens_are_not_stored_in_plaintext(tmp_path):
    db = tmp_path / "accounts.db"
    interpreter = execute(
        f'make accounts be secure accounts at "{db}"\n'
        'create account with username "alex" and password "a very long test password"\n'
        'log in "alex" with password "a very long test password" as session',
        tmp_path,
    )
    stored_password, stored_token = sqlite3.connect(db).execute(
        "SELECT password_hash, password_salt FROM penscript_accounts"
    ).fetchone()
    assert stored_password != b"a very long test password"
    assert stored_token != b"a very long test password"
    token_hash = sqlite3.connect(db).execute(
        "SELECT token_hash FROM penscript_sessions"
    ).fetchone()[0]
    assert token_hash != interpreter.variables["session"]


def test_bad_password_is_rejected_and_does_not_create_session(tmp_path):
    db = tmp_path / "accounts.db"
    interpreter = execute(
        f'make accounts be secure accounts at "{db}"\n'
        'create account with username "alex" and password "a very long test password"',
        tmp_path,
    )
    with pytest.raises(PenScriptError, match="incorrect"):
        interpreter.run('log in "alex" with password "wrong password" as session')
    assert "session" not in interpreter.variables


def test_logout_invalidates_session(tmp_path):
    interpreter = execute(
        f'make accounts be secure accounts at "{tmp_path / "accounts.db"}"\n'
        'create account with username "alex" and password "a very long test password"\n'
        'log in "alex" with password "a very long test password" as session\n'
        'log out session',
        tmp_path,
    )
    assert "session" not in interpreter.variables
    assert interpreter.variables["accounts"].get_account(None) is None


def test_require_account_rejects_missing_session(tmp_path):
    interpreter = execute(
        f'make accounts be secure accounts at "{tmp_path / "accounts.db"}"',
        tmp_path,
    )
    with pytest.raises(PenScriptError, match="Sign-in required"):
        interpreter.run("require account using session")


def test_http_route_requires_bearer_session(tmp_path):
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen

    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=lambda _: None)
    interpreter.run(
        f'make accounts be secure accounts at "{tmp_path / "accounts.db"}"\\n'
        'create account with username "alex" and password "a very long test password"\\n'
        'log in "alex" with password "a very long test password" as session\\n'
        'make app be a web server\\n'
        'when someone visits "/private"\\n'
        '    require account using session_token\\n'
        '    send json current_account\\n'
        'end'
    )
    server, thread = interpreter.web_app.start_background()
    host, port = server.server_address
    try:
        try:
            urlopen(f"http://{host}:{port}/private", timeout=3)
        except HTTPError as error:
            assert error.code == 401
        else:
            raise AssertionError("Expected unauthenticated request to be rejected")

        request = Request(
            f"http://{host}:{port}/private",
            headers={"Authorization": "Bearer " + interpreter.variables["session"]},
        )
        with urlopen(request, timeout=3) as response:
            import json
            account = json.loads(response.read().decode())
            assert response.status == 200
            assert account["username"] == "alex"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
