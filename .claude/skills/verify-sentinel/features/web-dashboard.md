# Web dashboard shell

## Sub-features

- `GET /` serves `static/index.html`, a single-page app of about 136 KB with no
  build step and no bundler.
- `GET /static/*` serves the same directory through `StaticFiles`.
- `GET /health` is the liveness probe used by the Dockerfile healthcheck and by
  Cloud Run.
- `GET /health/telegram` reports which Telegram delivery mode is active and
  whether the webhook app initialised.
- A fallback HTML stub is returned when `static/index.html` is missing, so the
  route never 404s.

## How to get to it (user POV)

Open the service root in a browser. The dashboard loads with tabs for text,
image, voice and video, plus the rumour prediction panel. Nothing else is
needed: no login, no API key in the browser.

## Driving it

```bash
curl -fsS http://127.0.0.1:8099/health
curl -fsS http://127.0.0.1:8099/health/telegram
curl -fsS -o /tmp/index.html -w '%{http_code} %{size_download}\n' http://127.0.0.1:8099/
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8099/static/index.html
grep -c 'predict-stream' /tmp/index.html
```

Expect `200 135890` from the root, `200` from the static mount, and at least one
`predict-stream` reference in the HTML, which shows the real page was served and
not the stub. The file is 138745 bytes on disk; the handler reads it as text, so
its CRLF line endings go out as LF and the body is 2855 bytes shorter.

## Gotchas

- The root handler reads the file from disk on every request and sends no
  `Cache-Control` header. That is fine for a shell that changes with each
  deploy, but it means every page view costs a read.
- A body of a few hundred bytes is the `<h1>SENTINEL API running</h1>` stub.
  Treat that as a failure, not a pass.
- `STATIC_DIR` is resolved from `app.py`, so the server works from any working
  directory, but `uploads/` is created relative to the process working
  directory. Launch from the repository root.
- `/health/telegram` returns 200 even when Telegram is off. Read the fields.
