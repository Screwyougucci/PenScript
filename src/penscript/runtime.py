"""Small, safe-first PenScript interpreter prototype."""
from __future__ import annotations

import ast
import json
import operator
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from threading import RLock

from .web import PenScriptWebApp, PenScriptHTTPError
from .database import PenScriptDatabase
from .security import audit_source_file
from .accounts import PenScriptAccounts


class PenScriptError(Exception):
    """A friendly error caused by invalid PenScript code."""


@dataclass
class Node:
    kind: str
    value: Any = None
    body: list["Node"] | None = None
    alternate: list["Node"] | None = None


def _normalise_expression(source: str) -> str:
    source = source.strip()
    replacements = [
        (r"\bis more than\b", ">"),
        (r"\bis less than\b", "<"),
        (r"\bis at least\b", ">="),
        (r"\bis at most\b", "<="),
        (r"\bis equal to\b", "=="),
        (r"\bis not\b", "!="),
        (r"\bis\b", "=="),
    ]
    for pattern, replacement in replacements:
        source = re.sub(pattern, replacement, source, flags=re.IGNORECASE)
    source = re.sub(r"\band\b", "and", source, flags=re.IGNORECASE)
    source = re.sub(r"\bor\b", "or", source, flags=re.IGNORECASE)
    source = re.sub(r"\bnot\b", "not", source, flags=re.IGNORECASE)
    return source


class Parser:
    def __init__(self, source: str):
        self.lines = [
            (number, line.strip())
            for number, line in enumerate(source.splitlines(), 1)
            if line.strip() and not line.strip().startswith("#")
        ]
        self.index = 0

    def parse(self) -> list[Node]:
        nodes, stop = self._block()
        if stop:
            number, keyword = stop
            raise PenScriptError(f"Line {number}: unexpected '{keyword}'.")
        return nodes

    def _block(self, stop_at_otherwise: bool = False):
        nodes: list[Node] = []
        while self.index < len(self.lines):
            number, line = self.lines[self.index]
            lower = line.lower()
            if lower == "end" or lower == "otherwise":
                if lower == "otherwise" and not stop_at_otherwise:
                    raise PenScriptError(f"Line {number}: 'otherwise' needs an 'if' above it.")
                self.index += 1
                return nodes, (number, lower)

            self.index += 1
            if lower.startswith("if "):
                condition = line[3:].strip()
                yes, stop = self._block(stop_at_otherwise=True)
                no: list[Node] = []
                if stop and stop[1] == "otherwise":
                    no, stop = self._block()
                if not stop or stop[1] != "end":
                    raise PenScriptError(f"Line {number}: this 'if' block needs 'end'.")
                nodes.append(Node("if", condition, yes, no))
            elif lower.startswith("repeat ") and lower.endswith(" times"):
                count = line[7:-6].strip()
                body, stop = self._block()
                if not stop or stop[1] != "end":
                    raise PenScriptError(f"Line {number}: this 'repeat' block needs 'end'.")
                nodes.append(Node("repeat", count, body))
            elif lower.startswith("teach "):
                signature = line[6:].strip()
                match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)(?:\s+(.+))?", signature)
                if not match:
                    raise PenScriptError(f"Line {number}: use 'teach function_name parameter'.")
                name = match.group(1)
                params = [p.strip() for p in (match.group(2) or "").split(",") if p.strip()]
                body, stop = self._block()
                if not stop or stop[1] != "end":
                    raise PenScriptError(f"Line {number}: this 'teach' block needs 'end'.")
                nodes.append(Node("teach", (name, params), body))
            elif lower.startswith("make accounts be "):
                match = re.fullmatch(r'make accounts be secure accounts at "([^"]+)"', line, re.IGNORECASE)
                if not match:
                    raise PenScriptError('Use: make accounts be secure accounts at "accounts.db".')
                nodes.append(Node("accounts", match.group(1)))
            elif lower.startswith("create account with username "):
                match = re.fullmatch(r"create account with username (.+?) and password (.+)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError('Use: create account with username "alex" and password "a long password".')
                nodes.append(Node("create_account", (match.group(1), match.group(2))))
            elif lower.startswith("log in "):
                match = re.fullmatch(r"log in (.+?) with password (.+?)(?: as ([A-Za-z_][A-Za-z0-9_]*))?", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError('Use: log in "alex" with password "a long password" as session.')
                nodes.append(Node("login", (match.group(1), match.group(2), match.group(3) or "session_token")))
            elif lower.startswith("find account using "):
                match = re.fullmatch(r"find account using ([A-Za-z_][A-Za-z0-9_]*) as ([A-Za-z_][A-Za-z0-9_]*)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError("Use: find account using session_token as signed_in_user.")
                nodes.append(Node("find_account", (match.group(1), match.group(2))))
            elif lower.startswith("require account using "):
                match = re.fullmatch(r"require account using ([A-Za-z_][A-Za-z0-9_]*)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError("Use: require account using session_token.")
                nodes.append(Node("require_account", match.group(1)))
            elif lower.startswith("log out "):
                match = re.fullmatch(r"log out ([A-Za-z_][A-Za-z0-9_]*)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError("Use: log out session_token.")
                nodes.append(Node("logout", match.group(1)))
            elif lower.startswith("inspect file "):
                match = re.fullmatch(r'inspect file "([^"]+)" for security issues', line, re.IGNORECASE)
                if not match:
                    raise PenScriptError('Use: inspect file "source.py" for security issues.')
                nodes.append(Node("security_audit", match.group(1)))
            elif lower.startswith("make database be "):
                match = re.fullmatch(r'make database be "([^"]+)"', line, re.IGNORECASE)
                if not match:
                    raise PenScriptError('Use: make database be "app.db".')
                nodes.append(Node("database", match.group(1)))
            elif lower.startswith("create table "):
                match = re.fullmatch(r"create table ([A-Za-z_][A-Za-z0-9_]*) with (.+)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError("Use: create table users with name text, age number.")
                nodes.append(Node("create_table", (match.group(1), match.group(2))))
            elif lower.startswith("add record to "):
                match = re.fullmatch(r"add record to ([A-Za-z_][A-Za-z0-9_]*) with (.+)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError('Use: add record to users with name "Alex", age 15.')
                nodes.append(Node("insert_record", (match.group(1), match.group(2))))
            elif lower.startswith("find all records in "):
                match = re.fullmatch(r"find all records in ([A-Za-z_][A-Za-z0-9_]*)(?: as ([A-Za-z_][A-Za-z0-9_]*))?", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError("Use: find all records in users as people.")
                nodes.append(Node("find_records", (match.group(1), match.group(2) or "records")))
            elif lower.startswith("make ") and re.fullmatch(r"make\s+[A-Za-z_][A-Za-z0-9_]*\s+be\s+a\s+web\s+server", line, re.IGNORECASE):
                name = re.match(r"make\s+([A-Za-z_][A-Za-z0-9_]*)", line, re.IGNORECASE).group(1)
                nodes.append(Node("web_app", name))
            elif lower.startswith("when someone sends data to "):
                match = re.fullmatch(r'when\s+someone\s+sends\s+data\s+to\s+"([^"]+)"', line, re.IGNORECASE)
                if not match:
                    raise PenScriptError(f"Line {number}: use when someone sends data to with a quoted path.")
                body, stop = self._block()
                if not stop or stop[1] != "end":
                    raise PenScriptError(f"Line {number}: this route needs end.")
                nodes.append(Node("route", ("POST", match.group(1)), body))
            elif lower.startswith("when someone visits "):
                match = re.fullmatch(r'when\s+someone\s+visits\s+"([^"]+)"', line, re.IGNORECASE)
                if not match:
                    raise PenScriptError(f"Line {number}: use when someone visits with a quoted path.")
                body, stop = self._block()
                if not stop or stop[1] != "end":
                    raise PenScriptError(f"Line {number}: this route needs end.")
                nodes.append(Node("route", ("GET", match.group(1)), body))
            elif lower.startswith("send json "):
                nodes.append(Node("send_json", line[10:].strip()))
            elif lower.startswith("send "):
                nodes.append(Node("send", line[5:].strip()))
            elif lower.startswith("start server on port "):
                nodes.append(Node("start_server", line[len("start server on port "):].strip()))
            elif lower.startswith("make "):
                match = re.fullmatch(r"make\s+([A-Za-z_][A-Za-z0-9_]*)\s+be\s+(.+)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError(f"Line {number}: use 'make name be value'.")
                nodes.append(Node("make", (match.group(1), match.group(2))))
            elif lower.startswith("remember "):
                match = re.fullmatch(r"remember\s+([A-Za-z_][A-Za-z0-9_]*)\s+be\s+(.+)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError(f"Line {number}: use 'remember name be value'.")
                nodes.append(Node("remember", (match.group(1), match.group(2))))
            elif lower.startswith("say "):
                nodes.append(Node("say", line[4:].strip()))
            elif lower.startswith("add "):
                match = re.fullmatch(r"add\s+(.+?)\s+to\s+([A-Za-z_][A-Za-z0-9_]*)", line, re.IGNORECASE)
                if not match:
                    raise PenScriptError(f"Line {number}: use 'add amount to name'.")
                nodes.append(Node("add", (match.group(1), match.group(2))))
            else:
                call = re.fullmatch(
                    r"([A-Za-z_][A-Za-z0-9_]*)\s+([A-Za-z_][A-Za-z0-9_]*|\"[^\"]*\"|'[^']*'|\d+(?:\.\d+)?)",
                    line,
                )
                if call:
                    nodes.append(Node("expression", f"{call.group(1)}({call.group(2)})"))
                else:
                    nodes.append(Node("expression", line))
        return nodes, None


class Interpreter:
    def __init__(self, memory_file: str | Path | None = None,
                 output: Callable[[str], None] = print):
        self.variables: dict[str, Any] = {}
        self.functions: dict[str, tuple[list[str], list[Node]]] = {}
        self.output = output
        self.memory_file = Path(memory_file or Path.home() / ".penscript" / "memory.json")
        self.memory: dict[str, Any] = self._load_memory()
        self.steps = 0
        self.max_steps = 100_000
        self.web_app = None
        self._response_parts = None
        self._route_lock = RLock()

    def _load_memory(self) -> dict[str, Any]:
        try:
            data = json.loads(self.memory_file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, json.JSONDecodeError):
            raise PenScriptError(f"Could not read saved memory at {self.memory_file}.")

    def _save_memory(self) -> None:
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix="penscript-", suffix=".tmp",
                                         dir=self.memory_file.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(self.memory, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, self.memory_file)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def run(self, source: str) -> None:
        self.steps = 0
        nodes = Parser(source).parse()
        self._execute(nodes)

    def _tick(self) -> None:
        self.steps += 1
        if self.steps > self.max_steps:
            raise PenScriptError("Program stopped: it used too many steps (possible endless loop).")

    def _execute(self, nodes: list[Node]) -> None:
        for node in nodes:
            self._tick()
            if node.kind == "make":
                name, expr = node.value
                self.variables[name] = self._eval(expr)
            elif node.kind == "accounts":
                old = self.variables.get("accounts")
                if isinstance(old, PenScriptAccounts):
                    old.close()
                self.variables["accounts"] = PenScriptAccounts(node.value)
            elif node.kind == "create_account":
                username_expr, password_expr = node.value
                try:
                    self.variables["new_account"] = self._accounts().create_account(
                        self._eval(username_expr), self._eval(password_expr)
                    )
                except ValueError as error:
                    raise PenScriptError(str(error)) from error
            elif node.kind == "login":
                username_expr, password_expr, token_name = node.value
                try:
                    self.variables[token_name] = self._accounts().login(
                        self._eval(username_expr), self._eval(password_expr)
                    )
                except ValueError as error:
                    raise PenScriptError(str(error)) from error
            elif node.kind == "find_account":
                token_name, account_name = node.value
                self.variables[account_name] = self._accounts().get_account(self.variables.get(token_name))
            elif node.kind == "require_account":
                account = self._accounts().get_account(self.variables.get(node.value))
                if account is None:
                    message = "Sign-in required. Log in with a valid, unexpired session first."
                    if self._response_parts is not None:
                        raise PenScriptHTTPError(401, message)
                    raise PenScriptError(message)
                self.variables["current_account"] = account
            elif node.kind == "logout":
                self._accounts().logout(self.variables.get(node.value))
                self.variables.pop(node.value, None)
                self.variables.pop("current_account", None)
            elif node.kind == "security_audit":
                self.variables["security_report"] = audit_source_file(node.value)
                report = self.variables["security_report"]
                self.output(f"Security review: {report.get('count', 0)} finding(s).")
                for finding in report.get("findings", []):
                    self.output(f"{finding['id']} line {finding['line']}: {finding['issue']} — {finding['recommendation']}")
                if report.get("error"):
                    self.output(f"Could not inspect file: {report['error']}")
            elif node.kind == "database":
                old = self.variables.get("database")
                if isinstance(old, PenScriptDatabase):
                    old.close()
                self.variables["database"] = PenScriptDatabase(node.value)
            elif node.kind == "create_table":
                table, definition = node.value
                self._database().create_table(table, self._parse_database_fields(definition, False))
            elif node.kind == "insert_record":
                table, values = node.value
                self._database().insert(table, self._parse_database_fields(values, True))
            elif node.kind == "find_records":
                table, variable = node.value
                self.variables[variable] = self._database().find_all(table)
            elif node.kind == "web_app":
                self.web_app = PenScriptWebApp()
                self.variables[node.value] = self.web_app
            elif node.kind == "route":
                if self.web_app is None:
                    raise PenScriptError("Create a web server first with make app be a web server.")
                method, path = node.value
                callback = lambda payload=None, headers=None, body=node.body or []: self._render_route(body, payload, headers)
                self.web_app.route(method, path, callback)
            elif node.kind in {"send", "send_json"}:
                if self._response_parts is None:
                    raise PenScriptError("send can only be used inside a web route.")
                value = self._eval(node.value)
                self._response_parts.append(json.dumps(value, ensure_ascii=False) if node.kind == "send_json" else str(value))
            elif node.kind == "start_server":
                if self.web_app is None:
                    raise PenScriptError("Create a web server first with make app be a web server.")
                port = self._eval(node.value)
                if not isinstance(port, int) or isinstance(port, bool):
                    raise PenScriptError("The server port must be a whole number.")
                self.web_app.serve(port=port)
            elif node.kind == "say":
                self.output(str(self._eval(node.value)))
            elif node.kind == "if":
                self._execute(node.body if self._eval(node.value) else (node.alternate or []))
            elif node.kind == "repeat":
                count = self._eval(node.value)
                if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                    raise PenScriptError("'repeat' needs a whole number of zero or more.")
                if count > 10_000:
                    raise PenScriptError("'repeat' is limited to 10,000 rounds per loop.")
                for _ in range(count):
                    self._execute(node.body or [])
            elif node.kind == "teach":
                name, params = node.value
                self.functions[name] = (params, node.body or [])
            elif node.kind == "remember":
                name, expr = node.value
                self.memory[name] = self._eval(expr)
                self._save_memory()
            elif node.kind == "add":
                amount, name = node.value
                if name not in self.variables:
                    raise PenScriptError(f"'{name}' does not exist yet. Create it with 'make {name} be 0'.")
                self.variables[name] += self._eval(amount)
            elif node.kind == "expression":
                self._eval(node.value)

    def _accounts(self) -> PenScriptAccounts:
        accounts = self.variables.get("accounts")
        if not isinstance(accounts, PenScriptAccounts):
            raise PenScriptError('Set up accounts first with make accounts be secure accounts at "accounts.db".')
        return accounts

    def _database(self) -> PenScriptDatabase:
        database = self.variables.get("database")
        if not isinstance(database, PenScriptDatabase):
            raise PenScriptError('Create a database first with make database be "app.db".')
        return database

    @staticmethod
    def _parse_database_fields(source: str, values: bool) -> dict[str, Any]:
        parts = re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', source)
        result: dict[str, Any] = {}
        for part in parts:
            match = re.fullmatch(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s+(.+?)\s*', part)
            if not match:
                raise PenScriptError("Use comma-separated field names and values.")
            name, raw = match.group(1), match.group(2).strip()
            if name in result:
                raise PenScriptError(f"Field '{name}' appears more than once.")
            if values:
                try:
                    result[name] = ast.literal_eval(raw)
                except (ValueError, SyntaxError):
                    if raw.lower() in {"true", "false"}:
                        result[name] = raw.lower() == "true"
                    else:
                        raise PenScriptError(f"Put the value for '{name}' in quotes or use a number.")
            else:
                result[name] = raw.lower()
        return result

    def _render_route(self, body: list[Node], request_data: Any = None,
                      request_headers: dict[str, str] | None = None) -> str:
        with self._route_lock:
            previous_response = self._response_parts
            temporary_names = ("request", "request_headers", "session_token", "current_account")
            previous_values = {name: (name in self.variables, self.variables.get(name))
                               for name in temporary_names}
            headers = request_headers or {}
            authorization = next(
                (value for key, value in headers.items() if key.lower() == "authorization"), ""
            )
            bearer = authorization[7:].strip() if authorization.lower().startswith("bearer ") else None
            self._response_parts = []
            self.variables["request"] = request_data
            self.variables["request_headers"] = headers
            self.variables["session_token"] = bearer
            self.variables.pop("current_account", None)
            try:
                self._execute(body)
                return "".join(self._response_parts)
            finally:
                self._response_parts = previous_response
                for name, (existed, value) in previous_values.items():
                    if existed:
                        self.variables[name] = value
                    else:
                        self.variables.pop(name, None)

    def _eval(self, source: str) -> Any:
        source = _normalise_expression(source)
        recall = re.fullmatch(r"recall\s+([A-Za-z_][A-Za-z0-9_]*)", source, re.IGNORECASE)
        if recall:
            key = recall.group(1)
            if key not in self.memory:
                raise PenScriptError(f"Nothing has been saved as '{key}' yet.")
            return self.memory[key]
        try:
            tree = ast.parse(source, mode="eval")
        except SyntaxError as error:
            raise PenScriptError(f"I couldn't understand this expression: {source}") from error
        return self._eval_node(tree.body)

    def _eval_node(self, node: ast.AST) -> Any:
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float, bool, type(None))):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in self.variables:
                return self.variables[node.id]
            if node.id in ("true", "True"):
                return True
            if node.id in ("false", "False"):
                return False
            raise PenScriptError(f"'{node.id}' hasn't been created yet. Try 'make {node.id} be ...'.")
        if isinstance(node, ast.List):
            return [self._eval_node(item) for item in node.elts]
        if isinstance(node, ast.Tuple):
            return tuple(self._eval_node(item) for item in node.elts)
        if isinstance(node, ast.BinOp) and type(node.op) in {
            ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod
        }:
            ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                   ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            if isinstance(node.op, ast.Add) and (isinstance(left, str) or isinstance(right, str)):
                return str(left) + str(right)
            return ops[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.Not, ast.USub, ast.UAdd)):
            value = self._eval_node(node.operand)
            return (not value) if isinstance(node.op, ast.Not) else (-value if isinstance(node.op, ast.USub) else +value)
        if isinstance(node, ast.BoolOp) and isinstance(node.op, (ast.And, ast.Or)):
            values = [self._eval_node(v) for v in node.values]
            return all(values) if isinstance(node.op, ast.And) else any(values)
        if isinstance(node, ast.Compare):
            left = self._eval_node(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                right = self._eval_node(comparator)
                funcs = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Gt: operator.gt,
                         ast.GtE: operator.ge, ast.Lt: operator.lt, ast.LtE: operator.le}
                fn = funcs.get(type(op))
                if fn is None or not fn(left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name not in self.functions:
                raise PenScriptError(f"I don't know a function called '{name}'.")
            params, body = self.functions[name]
            args = [self._eval_node(arg) for arg in node.args]
            if len(args) != len(params):
                raise PenScriptError(f"'{name}' needs {len(params)} input(s), but got {len(args)}.")
            previous = self.variables.copy()
            self.variables.update(dict(zip(params, args)))
            try:
                self._execute(body)
            finally:
                self.variables = previous
            return None
        raise PenScriptError(f"This kind of expression is not supported yet: {type(node).__name__}.")
