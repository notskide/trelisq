# Trelisq Inference Engine (TLE) v1

Private inference adapter between Wispbyte and the local GGUF models. It wraps the existing llama.cpp llama-server binary; model execution stays on the VPS.

## Layout

- `tle/app.py`: FastAPI adapter and v1 API
- `requirements.txt`: Python dependencies
- `deploy/trelisq-tle.service`: systemd unit
- `deploy/tle.env.example`: environment template

## Runtime

TLE listens on `127.0.0.1:8100`. It starts each model worker lazily on its first request. Swift and Raven workers bind only to loopback ports 9931 and 9932. Keep all three ports private; Wispbyte should reach TLE through a private network or authenticated reverse proxy.

Defaults: 4096 context tokens, one slot per model, four CPU threads, 1024 maximum output tokens. Confirm actual memory use under load before production traffic.

## API

- `GET /health`
- `GET /api/v1/models`
- `POST /api/v1/chat`
- `POST /api/v1/chat/cancel`

Model IDs are `trelisq-swift` and `trelisq-raven`. Wispbyte remains responsible for user accounts, public API keys, quotas and billing.

## Known validation items

Streaming usage depends on llama.cpp emitting final usage metadata. Cancellation is best-effort and needs an integration test against the installed build before production billing. The adapter uses llama.cpp's OpenAI-compatible chat-completions endpoint.
