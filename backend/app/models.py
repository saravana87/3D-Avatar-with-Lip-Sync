from typing import Dict, List

from pydantic import BaseModel, Field


class SynthesisRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Text to synthesize")
    emotion: str | None = Field(
        default=None,
        description="Optional emotion/style hint passed through to the TTS provider.",
    )


class BlendshapeKeyframe(BaseModel):
    time: float = Field(..., ge=0.0, description="Timestamp in seconds from start")
    weights: Dict[str, float] = Field(
        default_factory=dict,
        description="Blendshape weights keyed by morph target name.",
    )


class SynthesisResponse(BaseModel):
    audio_base64: str = Field(..., description="Base64-encoded audio data (mp3)")
    duration: float = Field(..., ge=0.0, description="Audio duration in seconds")
    keyframes: List[BlendshapeKeyframe] = Field(
        default_factory=list,
        description="Ordered keyframes describing blendshape weights over time.",
    )