# AGENTS.md

Rules for agents and people working in this repository. Only what a check
cannot catch. Everything else lives in `bash scripts/check.sh`.

## Before you finish

Run `bash scripts/check.sh`. It must exit 0. It is the same command CI runs.

## Conventions a check cannot catch

- Detection, translation and logging functions never raise. On any failure they
  return the documented fallback dict, so a dead upstream API degrades the
  verdict instead of taking the bot down. Keep that contract when you add a
  module.
- Only `config.py` reads the environment. If you need a new setting, add it
  there and to `.env.example` in the same change.
- Reply in the user's own language. Translate into English for detection, then
  translate the explanation back.
- External calls are awaited or wrapped in `asyncio.to_thread`. Nothing blocking
  runs inside a Telegram handler or a WebSocket loop.
- ClickHouse telemetry is best effort. `log_to_clickhouse` swallows everything
  and hashes the user id before it writes.
- The rumour prediction surface is a demo. `pipeline/predict_demo.py` returns
  hardcoded scenarios. Do not describe it as a live prediction system.
- Keep secrets out of tracked files. `.env.example` holds placeholders only.

## Rule to enforcement

| rule | enforced by |
| --- | --- |
| Code compiles | `compileall` step in `scripts/check.sh` |
| Behaviour is tested | `pytest tests` in `scripts/check.sh` |
| Every env var is documented | `tests/test_env_example.py` |
| `.env.example` holds no live credential | `tests/test_env_example.py` |
| Telegram replies use HTML, never MarkdownV2 | `verify_hackathon.py` |
| Live API wiring stays in place | `verify_hackathon.py` |
| Container and deploy files stay present | `verify_hackathon.py` |
| Checks run on every pull request | `.github/workflows/ci.yml` |
| Secrets and build output stay untracked | `.gitignore`, `.gcloudignore` |
| Never-raise contract, language parity, config ownership | review, this file |

## Verifying by hand

`.claude/skills/verify-sentinel/SKILL.md` launches the app, checks its health,
drives a feature and cleans up. Use it when a change touches a route, the
dashboard or the Live API path.
