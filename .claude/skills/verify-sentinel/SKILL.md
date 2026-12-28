---
name: verify-sentinel
description: Launch SENTINEL, check its health, drive a feature against the running server and capture evidence. Use after any change to a route, the dashboard, the detection pipeline or the Gemini Live API path, and before opening a pull request that touches them.
---

# Verify SENTINEL

SENTINEL is a FastAPI app (`app.py`) that serves a single-page dashboard and
REST, SSE and WebSocket endpoints. This skill drives the real server over HTTP.

`bash scripts/check.sh` covers compilation, unit tests and repo invariants. It
does not start the app. Use this skill when you need proof the app itself runs.

Feature notes live in `features/`. Read `features/README.md` first.

## Launch

The app needs the three required variables from `config.py` before it imports.
Stubs are enough for every offline route; a route that calls a provider returns
its documented fallback instead of a verdict.

```bash
cd "$(git rev-parse --show-toplevel)"
export TELEGRAM_TOKEN=stub OPENAI_API_KEY=stub GEMINI_API_KEY=stub
export TELEGRAM_WEBHOOK_ENABLED=false TELEGRAM_BACKGROUND_POLLER_ENABLED=false
export PYTHONIOENCODING=utf-8
PORT=8099
PY=.venv/Scripts/python.exe; [ -x "$PY" ] || PY=.venv/bin/python; [ -x "$PY" ] || PY=python3
nohup "$PY" -m uvicorn app:app --host 127.0.0.1 --port "$PORT" > /tmp/sentinel.log 2>&1 &
echo $! > /tmp/sentinel.pid
```

Startup takes about ten seconds, mostly OpenCV and the Google SDKs. Wait for
`Application startup complete` in `/tmp/sentinel.log` rather than sleeping a
fixed time.

With real keys in `.env`, `config.py` loads that file and overrides the stubs.

## Doctor

Three checks, in this order. Stop at the first failure.

```bash
curl -fsS http://127.0.0.1:8099/health
curl -fsS http://127.0.0.1:8099/health/telegram
curl -fsS -o /dev/null -w '%{http_code} %{size_download}\n' http://127.0.0.1:8099/
```

- `/health` must return `{"status":"healthy","service":"sentinel"}`. This is the
  same path the Dockerfile healthcheck and Cloud Run use.
- `/health/telegram` reports which delivery mode is live. With the stub
  environment above, `webhook_enabled` and `background_poller_enabled` are both
  false and `webhook_ready` is false. That is correct, not a failure.
- `/` must return 200 and 135890 bytes, which is `static/index.html` with its
  CRLF line endings normalised to LF on the way out. A few hundred bytes means
  the file is missing and the fallback stub was served.

If startup fails, read `/tmp/sentinel.log`. A `Missing required env var` line
means the export block above was skipped.

## Drive

Drive `/predict-stream`. It is the only feature that produces a full result
without a provider key, so it proves the SSE contract end to end.

```bash
curl -fsS -N -X POST http://127.0.0.1:8099/predict-stream \
  -H 'Content-Type: application/json' \
  -d '{"text":"MOH has raised the DORSCON level to Orange."}'
```

Expect, in order: `step` events for `topics`, `sources` and `analyze`, one
`source` event per source, then a single `result` event whose data holds
`topics`, `predictions`, `historicalPatterns`, `communityLeadersCount`,
`constituencies` and `sources`. Empty input must return HTTP 400 with
`{"error":"Text is required"}`.

To drive a second feature, pick one from `features/` and follow its
`Driving it` section.

## Evidence

Capture the response bodies, not a description of them.

```bash
OUT=evidence; mkdir -p "$OUT"
curl -fsS http://127.0.0.1:8099/health > "$OUT/health.json"
curl -fsS http://127.0.0.1:8099/health/telegram > "$OUT/health-telegram.json"
curl -fsS -o "$OUT/index.html" -w 'index %{http_code} %{size_download}\n' http://127.0.0.1:8099/ > "$OUT/index.txt"
curl -fsS -N -X POST http://127.0.0.1:8099/predict-stream \
  -H 'Content-Type: application/json' -d '{"text":"MOH has raised the DORSCON level to Orange."}' \
  > "$OUT/predict-stream.sse"
cp /tmp/sentinel.log "$OUT/server.log"
```

Quote the evidence paths in the pull request. A claim without a captured
response is not verified.

## Cleanup

```bash
kill "$(cat /tmp/sentinel.pid)" 2>/dev/null || true
curl -fsS -m 3 -o /dev/null http://127.0.0.1:8099/health && echo "still up, kill by port"
rm -f /tmp/sentinel.pid /tmp/sentinel.log
rm -rf uploads
```

Under Git Bash, `$!` is the shell's own job id and killing it often leaves
uvicorn running. Always re-check the port, and kill by port if it answers:

```powershell
Get-NetTCPConnection -LocalPort 8099 -State Listen |
  ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

On Linux, `fuser -k 8099/tcp` does the same.

`app.py` creates `uploads/` on import and deletes each upload in a `finally`
block, so the directory should already be empty. It is gitignored either way.

## Helpers

Wait for the port instead of sleeping:

```bash
for _ in $(seq 1 60); do
  curl -fsS -o /dev/null http://127.0.0.1:8099/health && break
  sleep 1
done
```

Read one SSE event type out of a captured stream:

```bash
awk '/^event: result$/{getline; print}' evidence/predict-stream.sse
```

Pick a free port when 8099 is taken:

```bash
PORT=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
```

## What this skill cannot verify here

- Any route that reaches Gemini, SEA-LION, Groq, Deepgram, ElevenLabs or
  Firecrawl. Without keys they return their fallback dict, which proves the
  never-raise contract but not the verdict.
- The Gemini Live API WebSocket routes. They need a real key and a live audio
  stream, so they stay unverified until someone runs them with credentials.
- ffmpeg and Tesseract paths. Neither binary is installed on this machine, so
  audio conversion and the OCR fallback are untested outside the container.
- Telegram delivery. It needs a bot token and a public webhook URL.
