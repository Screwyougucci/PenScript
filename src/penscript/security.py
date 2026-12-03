"""Defensive, local source-code checks for common security mistakes."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any


_RULES: list[tuple[str, re.Pattern[str], str, str]] = [
    ("PSSEC001", re.compile(r"(?:api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]", re.I),
     "Possible hard-coded credential", "Move secrets into environment variables or a secret store."),
    ("PSSEC002", re.compile(r"\beval\s*\(", re.I),
     "Dynamic eval usage", "Avoid evaluating untrusted text as code."),
    ("PSSEC003", re.compile(r"\bos\.system\s*\(", re.I),
     "Shell command execution", "Prefer argument-list process APIs and validate inputs."),
    ("PSSEC004", re.compile(r"shell\s*=\s*True", re.I),
     "Shell enabled for process execution", "Avoid shell mode when handling untrusted input."),
    ("PSSEC005", re.compile(r"\bdebug\s*=\s*True", re.I),
     "Debug mode enabled", "Disable debug mode in deployed applications."),
    ("PSSEC006", re.compile(r"\bverify\s*=\s*False", re.I),
     "TLS certificate verification disabled", "Keep certificate verification enabled."),
    ("PSSEC007", re.compile(r"pickle\.loads?\s*\(", re.I),
     "Unsafe pickle deserialization", "Do not deserialize pickle data from untrusted sources."),
]


def audit_source_file(path: str | Path) -> dict[str, Any]:
    """Inspect a local text file; never executes or modifies the inspected file."""
    target = Path(path)
    try:
        if not target.is_file():
            raise FileNotFoundError(f"No file exists at {target}.")
        if target.stat().st_size > 2_000_000:
            raise ValueError("Security audit is limited to files under 2 MB.")
        source = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError, ValueError) as error:
        return {"file": str(target), "findings": [], "error": str(error)}

    findings = []
    for number, line in enumerate(source.splitlines(), 1):
        for rule_id, pattern, title, recommendation in _RULES:
            if pattern.search(line):
                findings.append({
                    "id": rule_id,
                    "line": number,
                    "issue": title,
                    "recommendation": recommendation,
                })
    return {
        "file": str(target),
        "findings": findings,
        "count": len(findings),
        "summary": "Review the findings; this lightweight scan cannot prove a file is secure.",
    }
