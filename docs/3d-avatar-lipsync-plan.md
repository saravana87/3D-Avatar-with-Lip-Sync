# 3D Talking Avatar Strategy

## 1. Use-case focus and assumptions
- Goal: real-time (or near real-time) 3D avatar that speaks arbitrary backend text with synchronized lip and facial animation.
- Delivery surface: web browser (WebGL/WebGPU) and/or native app using a game engine runtime (Unity/Unreal). Assume stable network connectivity.
- Latency budget: target <2.5 s from chatbot response to avatar speech start; stretch goal <1.0 s with streaming.
- Hardware: primary inference runs server-side on GPU; client handles rendering and lightweight blendshape playback.

## 2. High-level system architecture
```
User → Chat UI → Backend Orchestrator → LLM / NLU → Dialogue Manager
                                              ↓
                                           Text (utterance)
                                              ↓
                                 TTS + Viseme/Phoneme Generator
                                              ↓
                                 Animation Service (blendshapes)
                                              ↓
                           Media Packager / Streaming Gateway (WebRTC/HLS)
                                              ↓
                                   Client Renderer (Three.js/Unity)
```

### Key services
1. **Dialogue Core**
   - Produces text + optional metadata (emotion, speaking rate).
   - Can expose REST/WebSocket endpoint.
2. **Speech + Lip-sync Service**
   - Converts text to audio stream.
   - Emits timed phoneme/viseme sequence (JSON) aligned with audio timestamps.
3. **Animation Synthesizer**
   - Maps phoneme timings to avatar rig blendshapes/morph targets.
   - Outputs animation clip (e.g., glTF `KHR_animation`, FBX, or raw blendshape frames).
4. **Rendering Endpoint**
   - Renders avatar model with received animation.
   - For web: Three.js/Babylon.js with WebGL2+; for native: Unity/Unreal runtime build.

## 3. Avatar asset creation workflow
1. **Character authoring**
   - Model high-res character in Blender or Maya, then retopologize for realtime.
   - Use MetaHuman Creator for fast AAA-quality base (Unreal) or Ready Player Me for cross-engine.
   - Ensure a consistent set of viseme blendshapes (`ARKit 52` or custom set). MetaHuman already ships with ARKit-compatible curves.
2. **Rigging**
   - Include facial rig (blendshapes or bones). For lip-sync automation, blendshapes with visemes are recommended.
   - Export to target format (glTF for web, FBX for Unity/Unreal) keeping naming consistent (e.g., `jawOpen`, `mouthFunnel`).
3. **LOD & materials**
   - Prepare multiple LODs for performance; bake PBR textures.
   - If deploying on the web, optimize mesh (<40k tris) and texture sizes (<4K).

## 4. Speech and lip-sync options

| Capability | Quick-start | Production-grade | Notes |
|------------|-------------|------------------|-------|
| TTS + visemes | ElevenLabs API (`/v1/text-to-speech/{voice_id}` with `optimize_streaming_latency`, `voice_settings` + forced alignment) | Microsoft Azure Neural TTS with SSML `<mstts:viseme>` events | Choose provider that yields viseme timestamps; Azure gives both audio stream & preset visemes. |
| Lip-sync generation | NVIDIA Omniverse Audio2Face (predicts blendshapes from audio) | Faceware Realtime, Oculus OVRLipSync (phoneme-based) | Audio-driven methods reduce dependency on TTS viseme output, but require GPU. |
| Offline baking | Rhubarb Lip Sync (open source) | JALI / Papagayo-NG | Useful for batch video generation. |

### Recommended stack
- **Speech**: Azure Neural TTS `Synthesizer.SpeakSsmlAsync` (returns audio + viseme sequence). Alternative: ElevenLabs `Stream` API + `alignment`.
- **Lip-sync mapping**: Convert visemes to ARKit blendshape weights. Maintain mapping table in JSON.
- **Facial expression**: Extend SSML with `<mstts:express-as style="friendly">` or custom metadata to pick expression curves.
- **Backend language**: Python (FastAPI) or Node.js (NestJS). Both have SDKs for Azure/ElevenLabs.

## 5. Backend service blueprint (Python example)

### Contract
- **Input**: `{ "text": "Turn left at the plaza.", "emotion": "excited" }`
- **Output**: `audio/wav` stream + JSON `{ "visemes": [{"t": 0.00, "id": "sil"}, ...] }`

### Skeleton
```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse, JSONResponse
from some_tts_provider import synthesize_with_visemes
from mapper import viseme_to_blendshape

app = FastAPI()

@app.post("/synthesize")
async def synthesize(payload: dict):
    text = payload["text"]
    emotion = payload.get("emotion", "neutral")
    audio_stream, visemes = synthesize_with_visemes(text, emotion)
    blendshape_frames = viseme_to_blendshape(visemes)
    return {
        "audio_base64": audio_stream.read(),
        "blendshapes": blendshape_frames,
    }
```
- `viseme_to_blendshape`: maintain mapping like `{ "AH": {"mouthOpen": 0.8, "jawOpen": 0.4, ...} }`. Interpolate between timestamps (e.g., cubic Hermite).
- For realtime streaming, chunk responses via `async generator` pushing audio buffer + latest blendshape weights to WebSocket.

## 6. Client rendering strategies

### Web (Three.js + WebAudio)
1. Load avatar glTF with morph targets.
2. Fetch `/synthesize` response, decode audio via Web Audio API.
3. Schedule morph target weights based on `blendshapes` timeline.
4. Play audio using `AudioBufferSourceNode`, update morph targets every frame.

### Unity
- Import MetaHuman or custom FBX.
- Use `OculusLipSync` or custom script setting `SkinnedMeshRenderer.SetBlendShapeWeight()` per viseme.
- For streaming: connect to WebSocket; queue blendshape frames.

### Unreal Engine
- Use MetaHuman Animator or Sequencer Live Link.
- Create `AnimInstance` that consumes blendshape curve data.
- Optionally integrate `LiveLink` for Audio2Face stream.

## 7. Deployment targets
- **Realtime**: host backend on Azure App Service + Azure Speech. Use WebRTC (LiveKit, Daily) for low-latency streaming.
- **On-demand video**: generate clip offline (FFmpeg combine audio + rendered frames) and serve via CDN.

## 8. MVP milestone roadmap
1. **Milestone A – Offline talking-head demo**
   - Build character in MetaHuman/Ready Player Me.
   - Use Rhubarb or Audio2Face to generate lip sync for sample sentences.
   - Render short video in Unreal/Unity.
2. **Milestone B – Automated backend**
   - Implement `/synthesize` API using chosen TTS provider.
   - Compute blendshape timeline and return along with WAV audio.
3. **Milestone C – Interactive web client**
   - Build simple React frontend: text box → call API → play avatar with Three.js.
   - Add fallback text subtitles.
4. **Milestone D – Full chatbot integration**
   - Add LLM (OpenAI GPT-4o or open-source w/ RAG).
   - Stream responses; start audio playback once first chunk arrives.
5. **Milestone E – Enhancements**
   - Emotion-driven facial expressions and gestures.
   - Background removal, multi-camera angles, or AR support.

## 9. Testing & quality gates
- **Unit**: phoneme-to-blendshape mapping, interpolation, latency checks.
- **Integration**: ensure viseme timestamps align with audio playback (±40 ms tolerance).
- **UX**: user study focusing on naturalness (MOS score) and latency.

## 10. Helpful resources
- Azure Neural TTS viseme docs: <https://learn.microsoft.com/azure/cognitive-services/speech-service/how-to-speech-synthesis-viseme>
- NVIDIA Audio2Face: <https://www.nvidia.com/en-us/omniverse/apps/audio2face/>
- MetaHuman Creator tutorials: <https://www.unrealengine.com/metahuman>
- Ready Player Me docs: <https://docs.readyplayer.me/>
- Three.js morph target example: <https://threejs.org/examples/?q=morph#webgl_morphtargets_human>
- LiveKit WebRTC for avatars: <https://docs.livekit.io/client-sdk-js/>

## 11. 48-hour POC recipe
1. **Pick off-the-shelf assets**
   - Create a Ready Player Me avatar (export glTF with blendshapes) or download MetaHuman sample. Target a mesh with standard ARKit viseme names.
   - Drop the exported files in `assets/avatar/`. Verify `morphTargets` exist via Blender/Three.js editor.
2. **Spin up speech + viseme provider**
   - Provision Azure Speech (Neural TTS). Create key/region; note voice name (e.g., `en-US-AriaNeural`).
   - Test locally using the Azure Speech SDK sample to ensure viseme events are emitted.
3. **Implement minimal backend**
   - Create a Python virtualenv, install `azure-cognitiveservices-speech`, `fastapi`, `uvicorn`.
   - Build `/synthesize` endpoint: accept `{ text }`, call Azure TTS with SSML, collect audio bytes + viseme timeline (`speech_synthesizer.speak_ssml_async`).
   - Convert Azure viseme IDs to ARKit blendshape weights using a static JSON mapping. Linear interpolate between timestamps at 60 fps. Respond with base64 audio + array of `{ t, weights }`.
4. **Assemble lightweight frontend**
   - Start a Vite + Three.js project. Load avatar glTF via `GLTFLoader`. Attach `SkinnedMesh` morph targets to an animation loop.
   - On button click, POST text to backend, decode audio to `AudioBuffer`, schedule playback, and enqueue blendshape frames. Update morph target weights each `requestAnimationFrame`.
   - Add basic HUD showing current viseme for debugging.
5. **Demo script**
   - Seed two sample phrases in UI. Record screen capture proving lips move in sync while audio plays.
   - Measure latency from button press to speech start; log for later optimization.

**Deliverables after 48 hours:** running FastAPI server, Vite client, sample avatar assets, 1–2 video captures of the talking head, and README with setup steps.

---
**Next action items:**
- Decide on avatar asset pipeline (MetaHuman vs. custom). If web-first, consider Ready Player Me export to glTF.
- Pick TTS provider capable of returning viseme timings (start with Azure Neural TTS for predictable viseme IDs).
- Prototype the `/synthesize` service with a single voice and simple mapping table.
- Choose rendering stack (Three.js, Babylon.js, Unity). Build a proof-of-concept that plays returned audio and blendshapes on a sample avatar.
