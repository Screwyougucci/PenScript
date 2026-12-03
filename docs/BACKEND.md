# PenScript backend development (prototype)

PenScript is backend-first. The first backend feature is a small HTTP server built on Python's standard library.

## Hello server

```penscript
make app be a web server

when someone visits "/"
    send "Welcome to PenScript!"
end

when someone visits "/health"
    send "healthy"
end

when someone sends data to "/echo"
    send json request
end

start server on port 3000
```

Run it:

```powershell
pen examples/backend_server.pen
```

Then visit:

- http://127.0.0.1:3000/
- http://127.0.0.1:3000/health

Press Ctrl+C to stop the development server.

## Current limitations and safety

- Basic HTTP GET and JSON POST routes are implemented.
- GET responses are plain text; POST routes accept JSON request bodies and return JSON.
- The server binds to 127.0.0.1 by default; it is intended for local development.
- This is not a production-hardened server. Do not expose it directly to the public internet.
- Authentication, richer request parsing, database drivers, TLS, async I/O, and production deployment support are future work.
