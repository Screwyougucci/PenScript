"""Secure-by-default account and session storage for PenScript."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import time
from pathlib import Path
from threading import RLock
from typing import Any


class PenScriptAccounts:
    """SQLite-backed accounts with salted password hashes and hashed session tokens."""

    ITERATIONS = 310_000
    SESSION_SECONDS = 12 * 60 * 60

    def __init__(self, path: str | Path):
        self.path = str(path)
        self._lock = RLock()
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS penscript_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                created_at INTEGER NOT NULL
            )
        """)
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS penscript_sessions (
                token_hash TEXT PRIMARY KEY,
                account_id INTEGER NOT NULL REFERENCES penscript_accounts(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL,
                created_at INTEGER NOT NULL
            )
        """)
        self.connection.commit()

    @staticmethod
    def _username(value: Any) -> str:
        if not isinstance(value, str):
            raise ValueError("A username must be text.")
        username = value.strip()
        if not 3 <= len(username) <= 64:
            raise ValueError("A username must be between 3 and 64 characters.")
        if not all(char.isalnum() or char in "._-" for char in username):
            raise ValueError("Usernames can use letters, numbers, dots, underscores, and hyphens.")
        return username

    @staticmethod
    def _password(value: Any) -> str:
        if not isinstance(value, str):
            raise ValueError("A password must be text.")
        if len(value) < 10:
            raise ValueError("Use a password with at least 10 characters.")
        if len(value) > 1024:
            raise ValueError("Password is too long.")
        return value

    @classmethod
    def _hash_password(cls, password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, cls.ITERATIONS)

    @staticmethod
    def _token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def create_account(self, username: Any, password: Any) -> dict[str, Any]:
        name = self._username(username)
        secret = self._password(password)
        salt = secrets.token_bytes(16)
        password_hash = self._hash_password(secret, salt)
        with self._lock:
            try:
                cursor = self.connection.execute(
                    "INSERT INTO penscript_accounts (username, password_salt, password_hash, created_at) VALUES (?, ?, ?, ?)",
                    (name, salt, password_hash, int(time.time())),
                )
                self.connection.commit()
            except sqlite3.IntegrityError as error:
                raise ValueError("That username is already registered.") from error
            return {"id": cursor.lastrowid, "username": name, "role": "member"}

    def login(self, username: Any, password: Any) -> str:
        name = self._username(username)
        secret = self._password(password)
        with self._lock:
            row = self.connection.execute(
                "SELECT id, password_salt, password_hash FROM penscript_accounts WHERE username = ?",
                (name,),
            ).fetchone()
            # Do comparable work for unknown usernames to reduce account enumeration timing.
            salt = row["password_salt"] if row else b"penscript-dummy-salt"
            expected = row["password_hash"] if row else self._hash_password("not-the-password", salt)
            actual = self._hash_password(secret, salt)
            if row is None or not hmac.compare_digest(actual, expected):
                raise ValueError("Username or password is incorrect.")
            token = secrets.token_urlsafe(32)
            now = int(time.time())
            self.connection.execute(
                "INSERT INTO penscript_sessions (token_hash, account_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (self._token_hash(token), row["id"], now + self.SESSION_SECONDS, now),
            )
            self.connection.commit()
            return token

    def get_account(self, token: Any) -> dict[str, Any] | None:
        if not isinstance(token, str) or not token:
            return None
        with self._lock:
            now = int(time.time())
            row = self.connection.execute(
                """SELECT a.id, a.username, a.role, a.created_at, s.expires_at
                   FROM penscript_sessions s
                   JOIN penscript_accounts a ON a.id = s.account_id
                   WHERE s.token_hash = ? AND s.expires_at > ?""",
                (self._token_hash(token), now),
            ).fetchone()
            self.connection.execute("DELETE FROM penscript_sessions WHERE expires_at <= ?", (now,))
            self.connection.commit()
            return dict(row) if row else None

    def logout(self, token: Any) -> None:
        if isinstance(token, str) and token:
            with self._lock:
                self.connection.execute(
                    "DELETE FROM penscript_sessions WHERE token_hash = ?",
                    (self._token_hash(token),),
                )
                self.connection.commit()

    def close(self) -> None:
        with self._lock:
            self.connection.close()
