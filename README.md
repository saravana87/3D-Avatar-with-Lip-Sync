# 3D Talking Avatar POC

A quick proof-of-concept that turns arbitrary text into speech and synchronized facial animation for a 3D avatar. The backend uses Azure Neural TTS to obtain audio and viseme timings, while the frontend (React + Three.js) animates blendshape weights in real time.

## Prerequisites

- **Python** 3.10+
- **Node.js** 18+
- Azure Cognitive Services Speech resource (Neural TTS voice)
- Optional: rigged avatar exported as `avatar.glb` with ARKit-compatible blendshapes (place in `avatar-poc/public/`)

## Backend setup

```powershell
cd backend
copy .env.example .env  # fill in Azure credentials
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\python.exe -m pytest
..\.venv\Scripts\uvicorn app.main:app --reload
```

The FastAPI server exposes:

- `GET /health` – service heartbeat
- `POST /api/synthesize` – accepts `{ "text": "hello", "emotion": "friendly" }` and returns base64 mp3 + blendshape keyframes

## Frontend setup

```powershell
cd avatar-poc
npm install
npm run build
npm run dev
```

Set `VITE_API_BASE_URL` in `.env` (within `avatar-poc/`) if your backend runs on a different host or port.

### Avatar asset

Without a custom `avatar.glb`, the app renders a stylised fallback head that still responds to lip-sync weights. To use your own model:

1. Export a glTF/GLB with morph targets named after ARKit blendshapes (e.g., `jawOpen`, `mouthSmile_L`).
2. Place the file at `avatar-poc/public/avatar.glb`.
3. Restart `npm run dev` – the model loads automatically.

## Request flow

1. Frontend sends text to `/api/synthesize`.
2. Backend calls Azure Neural TTS, collects audio + viseme events, and maps them to blendshape weights using `app/data/viseme_map.json`.
3. Response contains base64-encoded mp3, audio duration, and ordered keyframes.
4. Frontend decodes audio, plays it via the Web Audio API, and interpolates blendshape weights in sync with playback.

## Next steps

- Swap the fallback mesh for a production-ready character (Ready Player Me, MetaHuman export).
- Extend `viseme_map.json` to match your avatar's morph target naming scheme.
- Stream partial keyframes to start playback sooner, or wire the service into a live chatbot pipeline.
