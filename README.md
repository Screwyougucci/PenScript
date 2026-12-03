# PenScript

**Code that reads like English. Power that grows with you.**

PenScript is an English-inspired programming language designed to feel like real code while staying approachable for first-time programmers. Its syntax uses familiar words such as `make`, `say`, `if`, `repeat`, and `teach`—with indentation, expressions, functions, and reusable modules.

> Project status: early prototype. The first milestone is a safe, readable interpreter. Native compilation, desktop applications, games, AI integrations, and operating-system development are longer-term goals, not features claimed to exist yet.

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

## Design goals

- **Readable code:** English-inspired keywords without hiding the fact that this is a programming language.
- **Safe memory by default:** the prototype runs on Python's managed runtime; future native runtimes will preserve safe ownership by default.
- **Saved memory:** a built-in `remember` / `recall` store for data that should survive program restarts.
- **Useful performance:** a small interpreter first, with a compiler and optimized runtime planned after the language semantics stabilize.
- **Grow into real software:** Windows apps, Linux tools, games, AI applications, networking, and graphics are roadmap goals.

## Current status

The repository is the home of the language specification and implementation. The initial prototype focuses on core syntax and predictable behavior. It is not yet a native compiler and does not yet provide OS-kernel or game-engine APIs.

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

License to be selected by the project owner before public distribution.
