# Contributing to PenScript

Thanks for helping improve PenScript!

## Before opening a change

1. Search existing issues to avoid duplicates.
2. For bugs, include a small `.pen` program that reproduces the problem.
3. For syntax changes, update `docs/LANGUAGE.md` and add tests.
4. For backend changes, update `docs/BACKEND.md` and include tests.

## Development setup

Requires Python 3.10 or newer.

```powershell
git clone https://github.com/Screwyougucci/PenScript.git
cd PenScript
py -m pip install -e ".[dev]"
pytest
```

## Pull requests

- Keep changes focused.
- Add or update automated tests.
- Explain compatibility or syntax changes.
- Never commit passwords, API keys, tokens, or private user data.
- Do not describe roadmap features as implemented.

## Project direction

PenScript is backend-first. Priorities include a stable language grammar, safe runtime behavior, HTTP APIs, database interfaces, persistent memory, diagnostics, and clear beginner documentation. Frontend support is intentionally secondary.
