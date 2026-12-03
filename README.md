# PenScript

**Code that reads like English. Power that grows with you.**

PenScript is a backend-first, English-inspired programming language designed to feel like real code while staying approachable for first-time programmers. Its syntax uses familiar words such as `make`, `say`, `if`, `repeat`, and `teach`. Frontend tools are planned, but server-side development is the primary focus.

> Project status: early prototype. The interpreter, persistent memory, local HTTP routes, a beginner-friendly SQLite database layer, a local account/session engine, and a read-only defensive source-code auditor are implemented. Native compilation, production hosting, advanced database features, production-ready authentication and hosting, desktop applications, games, AI integrations, and operating-system development remain future goals.

## Example

```penscript
make player be "Alex"
make score be 0

teach greet person
    say "Hello, " + person
end

greet player

repeat 3 times
    add 10 to score
end

if score is more than 20
    say "Level up!"
otherwise
    say "Keep going!"
end
```

## Backend example

```penscript
make app be a web server

when someone visits "/"
    send "Welcome to PenScript!"
end

when someone visits "/health"
    send "healthy"
end

start server on port 3000
```

Run it with `pen examples/backend_server.pen`, then visit http://127.0.0.1:3000/health. This is a local development server, not production-hardened. Read [the backend guide](docs/BACKEND.md) before using it.


## Database example — no SQL required

```penscript
make database be "app.db"
create table users with name text, age number
add record to users with name "Alex", age 15
find all records in users as people
say people
```

See [the database guide](docs/DATABASES.md).


## Account example — built-in authentication

```penscript
make accounts be secure accounts at "accounts.db"
create account with username "alex" and password "a long unique password"
log in "alex" with password "a long unique password" as session
require account using session
say current_account
log out session
```

PenScript hashes passwords with salted PBKDF2 and stores only hashes of session tokens. Sessions expire after 12 hours. This is an early local authentication engine with bearer-token protected routes. Rate limiting, password resets, email verification, multi-factor authentication, and role management are not yet implemented. Do not use it to protect a public production service yet. Read [the accounts guide](docs/ACCOUNTS.md).

## Defensive security example

```penscript
inspect file "src/server.py" for security issues
```

This performs a local, read-only pattern scan for common mistakes such as hard-coded secrets, unsafe evaluation, shell execution, and disabled TLS verification. It is not a complete security scanner. Only assess files and systems you own or are authorized to test. See [the security guide](docs/SECURITY.md).

## Design goals

- **Readable code:** English-inspired keywords without hiding the fact that this is a programming language.
- **Safe memory by default:** the prototype runs on Python's managed runtime; future native runtimes will preserve safe ownership by default.
- **Saved memory:** a built-in `remember` / `recall` store for data that should survive program restarts.
- **Useful performance:** a small interpreter first, with a compiler and optimized runtime planned after the language semantics stabilize.
- **Grow into real software:** Windows apps, Linux tools, games, AI applications, networking, and graphics are roadmap goals.

## Current status

The repository is public and accepts issues and contributions. The prototype focuses on readable syntax, persistent data, local HTTP routes, SQL-free database basics, and defensive source-code checks. It is not yet a native compiler or production-ready server, and does not yet provide advanced database features, OS-kernel APIs, or game-engine APIs.

## Run the prototype

Requires Python 3.10 or newer.

```powershell
py -m pip install -e ".[dev]"
py -m penscript examples/hello.pen
pytest
```

## File extension

PenScript source files use `.pen`.

## Roadmap

1. Lexer, parser, and interpreter.
2. Variables, expressions, conditions, loops, functions, and helpful diagnostics.
3. Persistent memory with safe file handling.
4. Automated tests and a stable language specification.
5. Standard library, package manager, and debugger.
6. Native compiler/runtime and Windows/Linux tooling.
7. Graphics, games, AI integrations, and application frameworks.

## License

PenScript is released under the [MIT License](LICENSE).
