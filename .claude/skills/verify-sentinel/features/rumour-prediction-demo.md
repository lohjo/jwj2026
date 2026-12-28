# Rumour prediction demo

## Sub-features

- `POST /predict-stream` streams a rumour forecast for a pasted announcement:
  `step` events for `topics`, `sources` and `analyze`, one `source` event per
  source, then a `result` event.
- The result holds `topics`, `predictions`, `historicalPatterns`,
  `communityLeadersCount`, `constituencies` and `sources`.
- The payload comes from `pipeline/predict_demo.py`, which returns deterministic
  hardcoded scenarios. No model, no retrieval, no network call.

## How to get to it (user POV)

Open the prediction panel on the dashboard, paste an announcement draft and
submit. Predicted narratives appear ranked by risk, with sources listed beneath.

## Driving it

```bash
curl -fsS -N -X POST http://127.0.0.1:8099/predict-stream \
  -H 'Content-Type: application/json' \
  -d '{"text":"MOH has raised the DORSCON level to Orange."}' | tee /tmp/predict.sse

# Event order.
grep '^event:' /tmp/predict.sse

# The result payload.
awk '/^event: result$/{getline; print}' /tmp/predict.sse

# Empty input.
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8099/predict-stream \
  -H 'Content-Type: application/json' -d '{"text":""}'
```

Expect the event order above, a `result` event with all six keys, and 400 on
empty input. Because the data is hardcoded, the same input always gives the same
output. That makes this the one feature you can assert on exactly.

## Gotchas

- This is a demo surface. Do not describe it as live prediction in a README, a
  release note or a pull request. `AGENTS.md` carries the same rule.
- Identical output for different inputs is expected here, not a bug.
- The `sources` list is streamed as individual `source` events before the
  `result`, and repeated inside the result. Consumers must not double-count.
- Everything after the first `step` is inside a generator wrapped in a broad
  `except`, so a bug in the payload shape surfaces as an `error` event with a
  200 status rather than a failed request.
