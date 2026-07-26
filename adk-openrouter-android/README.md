# ADK Chat — Google ADK + OpenRouter + Android APK

A minimal end-to-end project: a Google ADK agent (Python) backed by
**`InMemorySessionService`**, routed through **OpenRouter** via LiteLLM,
with an **Android app** (Kotlin) you compile to an `.apk`.

```
┌─────────────┐   POST /chat    ┌──────────────────────────────┐
│ Android APK │ ──────────────► │ FastAPI + ADK Runner         │
│  (Kotlin)   │ ◄────────────── │  └─ InMemorySessionService   │──► OpenRouter
└─────────────┘  reply +        │  └─ LlmAgent (LiteLlm)       │    (any model)
                 session_id     └──────────────────────────────┘
```

## Why not compile ADK itself into the APK?

Google ADK is a server-side Python framework. Its dependency tree
(`grpcio`, `google-genai`, `fastapi`, ...) has no Android wheels, so
Chaquopy/Buildozer embedding fails at `pip install`. The standard
pattern is exactly this repo: ADK runs as a backend, the APK is a thin
client. (For true on-device inference you'd use ExecuTorch/MediaPipe —
a different stack entirely.)

## 1. Run the ADK backend

```bash
cd server
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # paste your OpenRouter key
uvicorn main:app --host 0.0.0.0 --port 8000
```

Smoke test:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id":"akki","message":"My name is Akki. Remember it."}'

# Use the returned session_id in the next call:
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id":"akki","session_id":"<ID>","message":"What is my name?"}'
# → the agent remembers, because the Runner replays session events
```

Inspect the in-memory sessions: `GET /sessions/akki`.
Restart uvicorn → all sessions vanish. That *is* the
`InMemorySessionService` semantics — great for demos, wrong for prod
(swap in `DatabaseSessionService` or `VertexAiSessionService` there).

## 2. Build the APK

1. Open the `android/` folder in Android Studio (it will generate the
   Gradle wrapper on first sync, or run `gradle wrapper` yourself).
2. Set the backend URL in `MainActivity.kt`:
   - Emulator: keep `http://10.0.2.2:8000`
   - Real phone on same Wi-Fi: your laptop's LAN IP, e.g. `http://192.168.1.5:8000`
3. Build → **Build APK(s)**, or from CLI:

```bash
cd android
./gradlew assembleDebug
# APK at app/build/outputs/apk/debug/app-debug.apk
adb install app/build/outputs/apk/debug/app-debug.apk
```

`usesCleartextTraffic="true"` is set in the manifest so plain-HTTP LAN
calls work during development. Remove it and use HTTPS for anything real.

## 3. The InMemorySessionService demo flow (in the app)

1. Send "My name is Akki" → agent replies, app stores `session_id`.
2. Send "What's my name?" → agent answers correctly (session memory).
3. Tap **New Session** → app drops the `session_id`, backend creates a
   fresh session → ask again and the agent has no idea. Memory scoping,
   demonstrated in three taps.

## Swapping models

Edit `OPENROUTER_MODEL` in `.env` — any OpenRouter slug works with the
`openrouter/` prefix:

- `openrouter/openai/gpt-4o-mini`
- `openrouter/anthropic/claude-sonnet-4`
- `openrouter/meta-llama/llama-3.1-8b-instruct`
