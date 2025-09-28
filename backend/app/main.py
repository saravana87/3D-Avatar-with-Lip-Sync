from __future__ import annotations

import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .azure_tts import AzureSynthesizer, SynthesisError
from .config import Settings, get_settings
from .models import SynthesisRequest, SynthesisResponse
from .viseme_converter import VisemeConverter

logger = logging.getLogger(__name__)

app = FastAPI(title="Avatar Speech Synthesizer", version="0.1.0")

logging.basicConfig(level=logging.INFO)

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_converter(settings: Settings = Depends(get_settings)) -> VisemeConverter:
    mapping_path = Path(__file__).resolve().parent / "data" / "viseme_map.json"
    return VisemeConverter(mapping_path)


def get_synthesizer(
    converter: VisemeConverter = Depends(get_converter),
    settings: Settings = Depends(get_settings),
) -> AzureSynthesizer:
    return AzureSynthesizer(settings, converter)


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/synthesize", response_model=SynthesisResponse, tags=["speech"])
async def synthesize(
    payload: SynthesisRequest,
    synthesizer: AzureSynthesizer = Depends(get_synthesizer),
) -> SynthesisResponse:
    try:
        result = synthesizer.synthesize(text=payload.text, emotion=payload.emotion)
    except SynthesisError as exc:  # pragma: no cover - requires Azure failure
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return SynthesisResponse(**result)
