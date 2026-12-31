# Image, video and audio file detection

## Sub-features

- `POST /analyse-image-stream` streams the full image pipeline: Gemini vision
  caption and OCR, GUARD, misinformation, OpenCV manipulation heuristics,
  insights, then a combined verdict.
- `POST /detect-image` and `POST /ocr` return Gemini OCR with a Tesseract
  fallback.
- `POST /detect-image-manipulation` returns the OpenCV heuristics alone.
- `POST /detect-video` samples frames with OpenCV, runs Gemini per frame and
  transcribes the audio track.
- `POST /analyse-audio` transcribes with Deepgram, runs the full pipeline on the
  transcript and returns a base64 OGG spoken verdict from the Gemini Live API.
- Every upload is written to `uploads/` under a UUID prefix and deleted in a
  `finally` block. Each route returns 503 when its media module failed to
  import.

## How to get to it (user POV)

Pick the image, video or voice tab on the dashboard and choose a file, or send a
photo, video or voice note to the Telegram bot.

## Driving it

```bash
# A real but tiny PNG, so OpenCV has something valid to open.
python3 -c "
import base64,sys
sys.stdout.buffer.write(base64.b64decode(
 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='))
" > /tmp/pixel.png

curl -fsS -X POST http://127.0.0.1:8099/detect-image-manipulation -F 'file=@/tmp/pixel.png'
curl -fsS -X POST http://127.0.0.1:8099/ocr -F 'file=@/tmp/pixel.png'
curl -fsS -N -X POST http://127.0.0.1:8099/analyse-image-stream -F 'file=@/tmp/pixel.png'

# The repository ships a real voice note fixture.
curl -fsS -X POST http://127.0.0.1:8099/analyse-audio -F 'file=@tests/fixtures/test_audio.ogg'

# Uploads must not survive the request.
ls uploads
```

`/detect-image-manipulation` needs no key. OpenCV runs locally, so expect a real
verdict. On the one-pixel PNG above it reports `manipulation_detected: true`,
`manipulation_type: "visual_anomaly"`, confidence 0.7, and the two signals for
low Laplacian variance and low edge density. That is the heuristic working, not
a failure.

The provider-backed routes degrade instead: an empty caption with an `error`
field from the vision step, and an empty `transcript` with `success: false` from
the audio route. `uploads/` must be empty afterwards. With keys, the same calls
carry real captions, OCR text and spoken audio.

## Gotchas

- These routes take multipart form data, not JSON. Use `-F`.
- A zero-byte or non-image file makes OpenCV return `None` rather than raise, so
  the manipulation result degrades silently. Drive with a valid file.
- ffmpeg must be on `PATH` for audio conversion and video frame extraction.
  The container installs it; a bare developer machine often does not, and the
  failure shows up as an empty transcript rather than an error.
- Tesseract is a separate binary from the `pytesseract` wrapper. Without it the
  OCR fallback returns nothing.
- `/detect-video` has no size cap of its own. Cloud Run's request limit and the
  300 second timeout are the real ceiling.
- `MAX_AUDIO_SIZE` in `media/audio.py` rejects anything over 25 MB.
