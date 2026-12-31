# SENTINEL

SENTINEL checks text, images, audio and video for signs of AI generation,
misinformation and image manipulation, and explains the verdict in the
language the content came in. It is built for Singapore, so it handles
English, Mandarin, Malay, Tamil and Singlish through AI Singapore's SEA-LION
models. It runs as a web dashboard and as a Telegram bot over the same
pipeline.

<p align="center">
  <img src="https://github.com/user-attachments/assets/4cf49266-f8da-409d-93dc-3b4747da2be3" alt="SENTINEL dashboard" width="100%" />
</p>

## Who it is for

Anyone who receives a forwarded message, voice note or image and wants a
second opinion before passing it on, and teams who want that check inside a
chat app rather than a separate site.

## What it does

- Detects AI generation and unsafe content with SEA-LION GUARD.
- Looks for fabricated quotes, false statistics and misleading context with
  Gemini, falling back to Groq when Gemini fails.
- Reads text out of images with Gemini Vision, falling back to Tesseract, and
  runs OpenCV heuristics for manipulation signals.
- Samples video frames with OpenCV and analyses them with Gemini Vision.
- Transcribes voice notes with Deepgram and speaks the verdict back through the
  Gemini Live API, falling back to ElevenLabs.
- Detects the input language, translates to English for detection, and
  translates the explanation back.
- Researches a claim on the web with Firecrawl and caches the result so the
  same question does not hit the network twice.
- Records telemetry in ClickHouse, with the user id hashed, and never lets a
  logging failure reach the user.
- Ships a rumour prediction panel that runs on hardcoded demo scenarios from
  `pipeline/predict_demo.py`. It makes no model or network call. Treat it as a
  demo of the interface, not a working forecaster.

Detection and translation functions never raise. When an upstream API is down
they return a documented fallback, so the verdict degrades instead of the
service falling over.

## How it works

```mermaid
flowchart LR
    IN["Telegram message
    or dashboard upload"] --> LANG["Detect language
    translate to English"]
    LANG --> PAR["Run in parallel"]
    PAR --> G["GUARD
    SEA-LION"]
    PAR --> M["Misinformation
    Gemini, Groq fallback"]
    G --> INS["Insights
    combined verdict"]
    M --> INS
    IMG["Image or video
    OpenCV and Gemini Vision"] --> INS
    INS --> BACK["Translate
    explanation back"]
    BACK --> OUT["HTML verdict
    and spoken reply"]
    INS --> LOG["ClickHouse
    telemetry"]
```

The web dashboard streams each step over Server Sent Events as it completes, so
the page fills in rather than waiting for the whole pipeline.

## Quickstart

Needs Python 3.11 or newer. ffmpeg is needed for audio and video, and Tesseract
for the OCR fallback. Both are optional: without them those paths return their
fallback result instead of failing.

```bash
git clone https://github.com/lohjo/jwj2026.git sentinel
cd sentinel

python -m venv .venv
source .venv/Scripts/activate   # Windows, Git Bash
# .venv\Scripts\activate        # Windows, PowerShell
# source .venv/bin/activate     # macOS and Linux

pip install -r requirements.txt
cp .env.example .env            # then fill in the three required keys
```

Run the web dashboard:

```bash
uvicorn app:app --host 127.0.0.1 --port 8080
```

Open <http://127.0.0.1:8080>. Run the Telegram bot instead with
`python telegram_bot.py`, or set `TELEGRAM_WEBHOOK_ENABLED=true` to have the web
process serve the bot over a webhook.

## Telegram commands

| Command | What it does |
| --- | --- |
| `/start` | Welcome message |
| `/help` | Usage instructions |
| `/detect <text>` | Analyse text for AI generation and misinformation |
| `/research <query>` | Search the web and summarise the findings |
| send a photo | OCR, AI signals and manipulation heuristics |
| send a voice note | Transcribe, analyse, reply with a spoken verdict |
| send a video | Frame and audio analysis |

## Configuration

Every variable is listed in `.env.example`, and
`tests/test_env_example.py` fails if the code reads one that is missing from it.
Only `config.py` reads the environment.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `TELEGRAM_TOKEN` | yes | none | Bot token from BotFather |
| `OPENAI_API_KEY` | yes | none | SEA-LION API key, used for GUARD and translation |
| `GEMINI_API_KEY` | yes unless using Vertex AI | none | Google AI Studio key |
| `OPENAI_API_BASE` | no | `https://api.sea-lion.ai/v1` | SEA-LION endpoint |
| `MODEL`, `GUARD_MODEL`, `TRANSLATOR_MODEL` | no | SEA-LION defaults | Which SEA-LION model each stage uses |
| `GEMINI_MODEL` | no | `gemini-2.5-flash` | Detection and insights model |
| `GEMINI_LIVE_MODEL`, `GEMINI_LIVE_VOICE` | no | native audio, `Aoede` | Spoken verdict |
| `GOOGLE_GENAI_USE_VERTEXAI` | no | `false` | Use Vertex AI instead of an API key |
| `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` | no | empty, `asia-southeast1` | Vertex AI target |
| `GROQ_API_KEY`, `GROQ_MODEL` | no | empty | Fallback LLM when Gemini fails |
| `DEEPGRAM_API_KEY` | no | empty | Voice note transcription |
| `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` | no | empty | Spoken reply fallback |
| `FIRECRAWL_API_KEY` | no | empty | Web research |
| `RESEARCH_DIR` | no | `research` | Where research output is written |
| `CLICKHOUSE_*` | no | empty, port 8443 | Telemetry. Logging is skipped when the host is empty |
| `TELEGRAM_WEBHOOK_ENABLED` | no | `false` | Serve the bot over a webhook, for Cloud Run |
| `TELEGRAM_BACKGROUND_POLLER_ENABLED` | no | `false` | Poll instead. Never enable both |
| `TELEGRAM_WEBHOOK_PATH`, `TELEGRAM_WEBHOOK_URL`, `TELEGRAM_WEBHOOK_SECRET` | no | `/telegram/webhook`, empty, empty | Webhook route and shared secret |
| `PORT` | no | `8080` | Port the server binds, injected by Cloud Run |
| `COOLDOWN_SECONDS`, `LIVE_API_TIMEOUT_SECONDS` | no | `3.0`, `20.0` | Per-user rate limit and Live API timeout |

## Running the checks

One command runs everything, locally and in CI:

```bash
bash scripts/check.sh
```

It compiles every module, runs the test suite with pytest, and runs
`verify_hackathon.py`, which asserts 46 structural invariants about the
pipeline, the container and the deploy files. On failure it prints which stage
broke and what to do next. `.github/workflows/ci.yml` runs the same command on
every pull request.

To launch the app and drive a feature by hand, follow
`.claude/skills/verify-sentinel/SKILL.md`.

## Project layout

```
app.py                FastAPI server: REST, SSE, WebSocket, static dashboard
telegram_bot.py       Telegram handlers, webhook and poller modes
agent.py              ADK entry point for `adk web` and `adk api_server`
config.py             The only place the environment is read
pipeline/             detector, guard, insights, translator, formatter,
                      logger, predict_demo, ADK runner, tools, callbacks
media/                image, audio, video and Gemini Live API handling
research_agent/       Firecrawl crawler, summariser and skill cache
db/sql/               ClickHouse schema and materialised views
static/index.html     The dashboard, no build step
tests/                pytest suite
scripts/check.sh      Every check, one command
docs/                 Architecture, changelog and deployment notes
```

## Deployment

The repository builds a container with the included `Dockerfile` and deploys to
Google Cloud Run through `cloudbuild.yaml`. See
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the current setup, the cost of
keeping instances warm, and cheaper options ranked from free upward.

## Documentation

| Document | What is in it |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Rules for agents and contributors, and what enforces each one |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to propose a change |
| [SECURITY.md](SECURITY.md) | How to report a vulnerability |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Hosting, cost and cheaper options |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Pipeline internals and data flow |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Release history |
| [TECHNICAL_DETAILS.md](TECHNICAL_DETAILS.md) | Deeper notes on flows and schemas |
| [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | Feature inventory and user flows |

`TECHNICAL_DETAILS.md` and `PRODUCT_SPEC.md` still describe a proactive
prediction pipeline that was never built. Read them with that in mind.

## Licence

MIT. See [LICENSE](LICENSE).
