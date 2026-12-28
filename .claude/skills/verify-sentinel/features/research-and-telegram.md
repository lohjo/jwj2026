# Research agent and Telegram bot

## Sub-features

- `POST /research` runs the research agent: it checks the local skill cache
  first, then searches and scrapes with Firecrawl, summarises with the LLM
  gateway, and writes `research/raw/`, `research/summaries/` and
  `research/skills/`.
- The skill cache is Jaccard similarity over cached topic cards, with a 0.80
  threshold. A hit skips the network entirely.
- Telegram delivery has two modes. Webhook mode is for Cloud Run and exposes
  `POST /telegram/webhook`, guarded by the `X-Telegram-Bot-Api-Secret-Token`
  header. Poller mode is for a long-lived host. `app.py` starts whichever is
  enabled, and webhook wins if both are.
- Bot commands: `/start`, `/help`, `/detect <text>`, `/research <query>`. Photos,
  voice notes and videos are handled by message handlers, not commands.
- Flagged content triggers a background research run, scheduled rather than
  awaited so the reply is not delayed.

## How to get to it (user POV)

Use the research box on the dashboard, or message the bot on Telegram and send
`/research <query>`.

## Driving it

The research route needs `FIRECRAWL_API_KEY` and an LLM key.

```bash
curl -fsS -X POST http://127.0.0.1:8099/research \
  -H 'Content-Type: application/json' -d '{"query":"POFMA corrections 2026"}'

# Validation, no key needed.
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8099/research \
  -H 'Content-Type: application/json' -d '{"query":"   "}'

# Webhook guard, no token needed. Expect 404 while webhook mode is off.
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8099/telegram/webhook \
  -H 'Content-Type: application/json' -d '{}'
```

Expect 400 on blank query and 404 from the webhook path while
`TELEGRAM_WEBHOOK_ENABLED` is false. With webhook mode on and a wrong secret,
expect 403. With a Firecrawl key, `/research` returns a summary, a source list
and `cache_hit`.

## Gotchas

- Unverified here. There is no Firecrawl key and no bot token on this machine,
  so only the validation and the webhook guard were driven.
- The generated `research/` output is gitignored. A fresh clone starts with an
  empty cache, so the first query always goes to the network.
- `RESEARCH_DIR` is resolved relative to the process working directory. On Cloud
  Run the container filesystem is ephemeral, so the cache does not survive a
  revision.
- Poller mode calls `getUpdates` and will fight any other process polling the
  same token. Only one of webhook and poller should ever be on.
- `/telegram/webhook` returns 503 when the Telegram app failed to initialise.
  Telegram retries on 503, so a broken deploy produces repeated delivery
  attempts.
