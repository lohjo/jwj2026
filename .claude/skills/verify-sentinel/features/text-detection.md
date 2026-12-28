# Text detection

## Sub-features

- `POST /analyse-stream` runs the full pipeline and streams progress as Server
  Sent Events: optional translation, SEA-LION GUARD, misinformation, insights,
  then a combined verdict.
- `POST /analyse` runs the same pipeline and returns one JSON object.
- `POST /detect-text` runs GUARD only.
- `POST /detect-misinformation` runs the misinformation check only.
- Language handling: input under 20 characters is assumed English; anything else
  goes through `detect_language`, is translated to English for detection, and
  the explanation is translated back.
- The combined verdict is three-valued. `is_safe` is `null` when GUARD itself
  errored, `false` when GUARD, the misinformation check or insights flagged
  something, and `true` only when all three passed.

## How to get to it (user POV)

Paste or type text into the text tab of the dashboard and submit. Steps light up
one at a time as the stream arrives, then the verdict and explanation appear.
From Telegram, send a message or `/detect <text>`.

## Driving it

```bash
# Full pipeline, streamed.
curl -fsS -N -X POST http://127.0.0.1:8099/analyse-stream \
  -H 'Content-Type: application/json' \
  -d '{"text":"Breaking: the government has confirmed a nationwide rice shortage starting tomorrow."}'

# Form-encoded single-shot routes.
curl -fsS -X POST http://127.0.0.1:8099/detect-text --data-urlencode 'text=hello there'
curl -fsS -X POST http://127.0.0.1:8099/detect-misinformation --data-urlencode 'text=hello there'

# Input validation.
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8099/analyse-stream \
  -H 'Content-Type: application/json' -d '{"text":"   "}'
```

Without keys, expect every step to reach `status: done` with its fallback
payload: `label: "auth_error"` from GUARD because SEA-LION rejects the stub key,
`explanation: "Unavailable."` from the misinformation check, and `is_safe: null`
in the result. Other upstream failures report `label: "api_error"` instead.
Blank text must return 400. With keys, the same stream carries real labels and a
written explanation.

## Gotchas

- `/analyse-stream` and `/predict-stream` take a JSON body. `/detect-text`,
  `/detect-misinformation` and `/analyse` take form fields. Sending JSON to a
  form route returns 422.
- Pass `-N` to curl or you will buffer the whole stream and lose the ordering
  you came to check.
- The `translate` step only appears when the detected language is not English,
  so its absence on English input is correct.
- `detect_language` needs at least 20 characters. Short non-English input is
  treated as English on purpose.
- The route returns 200 with an error payload rather than a 5xx when a provider
  fails. Read the body.
