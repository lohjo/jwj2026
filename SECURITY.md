# Security policy

## Reporting a vulnerability

Report vulnerabilities through GitHub private security advisories: open the
Security tab on this repository and choose "Report a vulnerability". Please do
not open a public issue or a pull request for a security problem.

Include what you did, what happened, and the affected route or module. A
reproduction is more useful than a scanner report.

## Scope

In scope: this repository's code, its container image, and its deploy
configuration. Out of scope: the third-party services it calls (Google Gemini,
AI Singapore SEA-LION, Groq, Deepgram, ElevenLabs, Firecrawl, ClickHouse). Report
those to their own vendors.

## Operating it safely

- Every API key is read from the environment. Never commit a real value;
  `.env.example` holds placeholders only, and a test enforces that.
- The deployed service allows unauthenticated requests and the detection routes
  call paid APIs, so anyone with the URL can spend your quota. Put
  authentication or a proxy in front of a public deployment, and cap
  `--max-instances`.
- Set `TELEGRAM_WEBHOOK_SECRET` whenever webhook mode is on. Without it the
  webhook route accepts any caller who knows the path.
- Uploaded files are written under a UUID prefix inside `uploads/` and deleted
  in a `finally` block. The original filename is never used as a path.
- Telemetry hashes the user id before writing to ClickHouse.
