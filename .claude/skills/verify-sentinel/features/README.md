# SENTINEL features

One file per user-facing feature. Each file says what the feature contains, how
a user reaches it, the exact commands that drive it, and what bites.

Read `../SKILL.md` first for launch, doctor and cleanup. Every command below
assumes a server already running on `http://127.0.0.1:8099`.

| Feature | File | Drivable without provider keys |
| --- | --- | --- |
| Web dashboard shell | `web-dashboard.md` | yes |
| Text detection | `text-detection.md` | partly, fallback verdict only |
| Rumour prediction demo | `rumour-prediction-demo.md` | yes, fully |
| Image, video and audio file detection | `media-detection.md` | the OpenCV manipulation check yes, the rest partly |
| Live audio over WebSocket | `live-audio.md` | no |
| Research agent and Telegram bot | `research-and-telegram.md` | no |

"Partly" means the route answers and returns its documented fallback dict
because the provider call fails without a key. That proves the never-raise
contract and the response shape. It does not prove the verdict. Say which of the
two you verified.
