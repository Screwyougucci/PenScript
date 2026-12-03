"""Command-line entry point for PenScript."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .runtime import Interpreter, PenScriptError


def main() -> int:
    parser = argparse.ArgumentParser(prog="pen", description="Run a PenScript program.")
    parser.add_argument("file", type=Path, help="Path to a .pen source file")
    parser.add_argument("--memory", type=Path, help="Path to the persistent memory JSON file")
    args = parser.parse_args()
    try:
        source = args.file.read_text(encoding="utf-8")
        Interpreter(memory_file=args.memory).run(source)
    except FileNotFoundError:
        print(f"File not found: {args.file}", file=sys.stderr)
        return 2
    except (OSError, PenScriptError, TypeError, ValueError, ZeroDivisionError) as error:
        print(f"PenScript: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
