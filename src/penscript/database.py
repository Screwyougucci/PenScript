"""Beginner-friendly SQLite storage for PenScript.

SQL is an implementation detail: PenScript programs use safe table/record methods.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_TYPES = {
    "text": "TEXT",
    "number": "REAL",
    "integer": "INTEGER",
    "whole number": "INTEGER",
    "decimal": "REAL",
    "yes or no": "INTEGER",
    "boolean": "INTEGER",
}


class PenScriptDatabase:
    """Small SQLite store with validated identifiers and parameterized values."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row

    @staticmethod
    def _identifier(value: str) -> str:
        if not _IDENTIFIER.fullmatch(value):
            raise ValueError(f"Invalid database name: {value!r}")
        return '"' + value + '"'

    def create_table(self, name: str, fields: dict[str, str]) -> None:
        if not fields:
            raise ValueError("A table needs at least one field.")
        columns = []
        for field, kind in fields.items():
            sql_type = _TYPES.get(str(kind).lower())
            if sql_type is None:
                raise ValueError(f"Unknown field type {kind!r}. Use text, number, or integer.")
            columns.append(f"{self._identifier(field)} {sql_type}")
        self.connection.execute(
            f"CREATE TABLE IF NOT EXISTS {self._identifier(name)} "
            f"(id INTEGER PRIMARY KEY AUTOINCREMENT, {', '.join(columns)})"
        )
        self.connection.commit()

    def insert(self, table: str, fields: dict[str, Any]) -> None:
        if not fields:
            raise ValueError("A record needs at least one value.")
        names = list(fields)
        columns = ", ".join(self._identifier(name) for name in names)
        placeholders = ", ".join("?" for _ in names)
        self.connection.execute(
            f"INSERT INTO {self._identifier(table)} ({columns}) VALUES ({placeholders})",
            [fields[name] for name in names],
        )
        self.connection.commit()

    def find_all(self, table: str) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            f"SELECT * FROM {self._identifier(table)} ORDER BY id"
        ).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self.connection.close()
