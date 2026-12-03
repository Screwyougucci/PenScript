# PenScript language guide (prototype)

PenScript source files end in `.pen`. Commands are case-insensitive only where the parser explicitly says so; variable and function names are case-sensitive.

## Values and variables

```penscript
make username be "Alex"
make lives be 3
make ready be true
make colors be ["red", "green", "blue"]
```

Supported expression values are strings, numbers, booleans, lists, and parentheses supported by Python's expression parser. Arithmetic uses `+`, `-`, `*`, `/`, `//`, and `%`. Adding a string to another value converts the other value to text.

## Output

```penscript
say "Hello!"
say username
```

## Conditions

```penscript
if lives is more than 0
    say "Still playing"
otherwise
    say "Game over"
end
```

Comparison phrases include `is`, `is not`, `is more than`, `is less than`, `is at least`, and `is at most`.

## Repeating

```penscript
repeat 4 times
    say "Again!"
end
```

The prototype limits each repeat count to 10,000 and applies an instruction budget to stop runaway programs.

## Functions

```penscript
teach greet person
    say "Hello, " + person
end

greet "Taylor"
```

The first prototype supports simple positional parameters and function calls. Return values, modules, types, and advanced function features are planned.

## Persistent memory

```penscript
remember best_score be 900
say recall best_score
```

Saved values are JSON data stored by default in `~/.penscript/memory.json`. Use `--memory path/to/file.json` to choose a different file. The prototype writes updates atomically.

## Run a program

```powershell
py -m pip install -e ".[dev]"
pen examples/hello.pen
# or:
py -m penscript examples/hello.pen
pytest
```

## Prototype limitations

This is an interpreter prototype, not a native compiler. It does not yet have classes, modules, imports, async tasks, a native memory allocator, native Windows GUI APIs, game/graphics APIs, AI APIs, or kernel-development facilities. Those belong to later milestones. The current interpreter uses Python's managed memory and a restricted expression evaluator; it does not execute arbitrary Python code.
