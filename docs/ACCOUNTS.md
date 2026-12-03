# Accounts and authentication

PenScript has a built-in account store for small applications. You do not write Python authentication code or SQL.

```penscript
make accounts be secure accounts at "accounts.db"

create account with username "alex" and password "a long unique password"
log in "alex" with password "a long unique password" as session
require account using session

say current_account
log out session
```

## What it does

- Stores accounts in a local SQLite file.
- Validates usernames and requires passwords of at least 10 characters.
- Hashes passwords with PBKDF2-HMAC-SHA256 and a unique random salt.
- Creates random session tokens; only a SHA-256 hash of each token is stored.
- Expires sessions after 12 hours.
- Supports account lookup and explicit sign-in checks.
- Invalidates a session when it is logged out.
- Uses parameterized database operations and a lock around shared connection use.

## Language statements

| Statement | Purpose |
|---|---|
| `make accounts be secure accounts at "accounts.db"` | Open/create account store |
| `create account with username "alex" and password "…"` | Register account |
| `log in "alex" with password "…" as session` | Authenticate and create session |
| `find account using session as person` | Look up signed-in account, or set it to none |
| `require account using session` | Stop execution if session is invalid |
| `log out session` | Revoke session and clear the variable |

## Important current limitations

This is an early local account engine, not yet a complete production identity system. It does not yet connect HTTP Authorization headers to route guards, provide password reset or email verification, implement rate limiting or multi-factor authentication, or support role/permission management. Do not expose the prototype HTTP server to the public internet or use it to protect real accounts yet. Keep database files private and back them up securely.

## Protecting HTTP routes

The local HTTP server accepts bearer tokens in the standard Authorization header. A protected route can require a valid session before sending private data:

```penscript
make app be a web server

when someone visits "/profile"
    require account using session_token
    send json current_account
end

start server on port 3000
```

A request without a valid session receives HTTP 401. A signed-in request sends:

```http
Authorization: Bearer YOUR_SESSION_TOKEN
```

The token is returned by the log in statement. Do not put session tokens in URLs, logs, or public source files. Use HTTPS whenever credentials or session tokens cross a network.

## Important current limitations

This is still an early prototype, not a production identity platform. Rate limiting, password reset, email verification, multi-factor authentication, role/permission management, CSRF protections for cookie-based sessions, and hardened production hosting are not implemented. The built-in server is for local development only; do not expose it to the public internet or use it to protect real production accounts yet.
