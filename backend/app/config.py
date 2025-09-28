from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings


DEFAULT_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


class Settings(BaseSettings):
    """Application configuration sourced from environment variables."""

    azure_speech_key: str = Field(..., alias="AZURE_SPEECH_KEY")
    azure_speech_region: str = Field(..., alias="AZURE_SPEECH_REGION")
    azure_speech_voice: str = Field("en-US-AriaNeural", alias="AZURE_SPEECH_VOICE")
    cors_allow_origins_raw: str | None = Field(None, alias="CORS_ALLOW_ORIGINS")

    @property
    def cors_allow_origins(self) -> List[str]:
        raw = self.cors_allow_origins_raw
        if not raw:
            return DEFAULT_ORIGINS

        stripped = raw.strip()
        if not stripped:
            return DEFAULT_ORIGINS

        if stripped.startswith("["):
            try:
                decoded = json.loads(stripped)
                if isinstance(decoded, list):
                    origins = [str(origin).strip() for origin in decoded if str(origin).strip()]
                    return _with_defaults(origins)
            except json.JSONDecodeError:
                pass

        origins = [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return _with_defaults(origins)


def _with_defaults(origins: List[str]) -> List[str]:
    combined = origins + DEFAULT_ORIGINS
    deduped: List[str] = []
    for origin in combined:
        if origin not in deduped:
            deduped.append(origin)
    return deduped

    model_config = {
        "env_file": [
            str(Path(__file__).resolve().parent.parent / ".env"),
            str(Path(__file__).resolve().parent.parent.parent / ".env"),
        ],
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""

    try:
        return Settings()
    except ValidationError as exc:  # pragma: no cover - startup failure
        missing = [error["loc"][0] for error in exc.errors() if error["type"] == "missing"]
        joined = ", ".join(missing)
        raise RuntimeError(
            "Missing required environment variables: "
            f"{joined}. Ensure backend/.env is populated."
        ) from exc