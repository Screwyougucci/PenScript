# PenScript defensive security tools

PenScript is intended to make defensive security and authorized testing approachable. Its first built-in security feature is a local source-code auditor.

```penscript
inspect file "my_backend.py" for security issues
```

The command reads a local text file without executing or changing it. It checks for common warning signs such as hard-coded credentials, dynamic `eval`, shell command execution, disabled TLS verification, debug mode, and unsafe pickle deserialization. Findings include a rule ID, line number, and remediation suggestion.

## Important limitations

This is a lightweight pattern-based review, not a full vulnerability scanner. It can miss issues and can flag harmless code. A clean report does not prove that an application is secure. Only inspect files and systems you own or have explicit permission to assess.

## Planned authorized-security features

- Dependency vulnerability checks with clear advisory sources.
- Web-application configuration and security-header checks.
- Local log analysis and incident timelines.
- Permission and exposed-service inventory for systems you administer.
- Human-readable reports and remediation guidance.

PenScript will prioritize visibility, safe defaults, explicit authorization, and remediation over stealth, persistence, credential theft, or unauthorized access.
