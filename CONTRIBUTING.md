# Contributing

Thanks for helping. Read [AGENTS.md](AGENTS.md) first: it holds the conventions
a check cannot catch, and a table of what enforces each rule.

## Proposing a change

1. Open an issue describing the problem before writing a large change, so we can
   agree on the shape of the fix.
2. Branch off `main`. Use a short prefixed name, for example
   `fix/audio-timeout` or `feat/tamil-translation`.
3. Keep one concern per pull request. A fix and a refactor in the same diff is
   two reviews.
4. Write commit subjects as `type(scope): subject`, for example
   `fix(media): close the Live API session on timeout`.

## Before you open a pull request

```bash
bash scripts/check.sh
```

It must exit 0. CI runs the same command, so a green local run is a green CI
run. If your change touches a route, the dashboard or the Live API path, also
drive the running app with
`.claude/skills/verify-sentinel/SKILL.md` and quote the evidence in the
description.

## Where code goes

- `telegram_bot.py` and `app.py` hold handlers and wiring. Business logic lives
  in `pipeline/`, `media/` and `research_agent/`.
- Every text LLM call goes through `pipeline/insights.py::call_llm`, which owns
  the Gemini to Groq fallback. Live API audio goes through `media/live.py`, and
  always inside an `async with` so the session closes.
- ClickHouse access uses `clickhouse-connect`. Do not add `clickhouse-driver`.
- A new detection module returns a fallback dict on every failure path, plugs
  into `pipeline/detector.py`, and arrives with its own test file.

## Tests

- Add a test for anything with a branch, a parser or a fallback. Assert what a
  caller can observe, not how the function is written inside.
- Mock every external provider: Gemini, Groq, SEA-LION, Deepgram, ElevenLabs,
  Firecrawl and ClickHouse. A test must never open a real socket. Live API
  tests mock `client.aio.live.connect`.
- Async tests rely on `asyncio_mode = "auto"` from `pyproject.toml`, so no
  decorator is needed.

## Reporting a security problem

Do not open an issue. Follow [SECURITY.md](SECURITY.md).

## Licence

Contributions are accepted under the MIT licence in [LICENSE](LICENSE).
