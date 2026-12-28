# Live audio over WebSocket

## Sub-features

- `WS /ws/live-audio` takes recorded audio: the client sends binary chunks, then
  the text `END`. The server transcribes, runs detection, asks the Gemini Live
  API for a spoken verdict, sends one JSON result and then the text `DONE`.
- `WS /ws/live-agent` is the conversational path. It holds an
  `InterruptibleLiveSession` and accepts raw PCM16 mono 16 kHz chunks, plus JSON
  messages of type `text`, `image`, `end_turn`, `interrupt` and `webm_audio`.
  It emits `connected`, `turn_start`, `audio`, `turn_end`, `interrupted` and
  `error`.
- Barge-in is a generation counter. `interrupt()` bumps it, the receive loop
  snapshots it per message and drops audio from a superseded generation, so
  chunks from the interrupted turn never leak into the next one.
- `interrupt` always answers with an explicit `interrupted` message, even when
  the response stream later emits `turn_end`.

## How to get to it (user POV)

Press the microphone on the voice tab and speak. The browser streams audio and
the assistant answers out loud. Speaking over the reply cuts it off.

## Driving it

Needs a real `GEMINI_API_KEY`. Launch with `.env` in place, then:

```bash
.venv/Scripts/python.exe - <<'PY'
import asyncio, json, websockets

async def main():
    async with websockets.connect("ws://127.0.0.1:8099/ws/live-agent") as ws:
        print(await ws.recv())                       # {"type": "connected"}
        await ws.send(json.dumps({"type": "text", "content": "Say hello briefly."}))
        await ws.send(json.dumps({"type": "end_turn"}))
        for _ in range(5):
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=30))
            print(msg.get("type"), len(msg.get("data", "")))
        await ws.send(json.dumps({"type": "interrupt"}))
        print(await asyncio.wait_for(ws.recv(), timeout=10))

asyncio.run(main())
PY
```

Expect `connected`, then `turn_start`, then `audio` frames, and an `interrupted`
message after the interrupt. Without a key the session fails to connect and the
server sends `{"type":"error",...}`, which is the only thing you can verify
offline.

## Gotchas

- Unverified on a machine without a Gemini key. Say so rather than claiming the
  path works. `tests/test_live.py` covers the generation-counter logic with
  mocks, which is not the same as a live session.
- `/ws/live-agent` wants raw PCM16 mono 16 kHz as binary frames. Anything else
  must arrive as a `webm_audio` JSON message so the server can convert it.
- Chunk size is 3200 bytes, which is 100 ms at 16 kHz mono. Sending one large
  blob removes the server's chance to honour an interrupt.
- Vertex AI does not support `audio_stream_end`, so `interrupt()` falls back.
  Behaviour differs between the API-key and Vertex paths.
- Cloud Run bills a min instance for idle WebSocket capacity. Keep
  `--min-instances=0` unless someone is measuring cold-start pain.
