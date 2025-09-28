from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List


@dataclass
class VisemeEvent:
    """Represents a single viseme event emitted by the speech provider."""

    time: float
    viseme_id: int


class VisemeConverter:
    """Transforms provider-specific viseme events into avatar blendshape keyframes."""

    def __init__(self, mapping_path: Path):
        if not mapping_path.exists():
            raise FileNotFoundError(f"Viseme mapping file not found: {mapping_path}")

        with mapping_path.open("r", encoding="utf-8") as mapping_file:
            self._mapping: Dict[str, Dict[str, float]] = json.load(mapping_file)

        self._default_weights = self._mapping.get("default", {})

    def to_keyframes(
        self,
        events: Iterable[VisemeEvent],
        duration: float,
    ) -> List[dict[str, object]]:
        """Return keyframes sorted by time for the avatar runtime."""

        sorted_events = sorted(events, key=lambda e: e.time)
        keyframes: List[dict[str, object]] = []

        if not sorted_events:
            return self._with_terminal_frames(keyframes, duration)

        for event in sorted_events:
            weights = self._mapping.get(str(event.viseme_id), self._default_weights)
            keyframes.append({"time": round(event.time, 4), "weights": weights})

        return self._with_terminal_frames(keyframes, duration)

    def _with_terminal_frames(
        self, keyframes: List[dict[str, object]], duration: float
    ) -> List[dict[str, object]]:
        """Ensure animation starts and ends in a neutral pose."""

        if not keyframes or keyframes[0]["time"] > 0.0:
            keyframes.insert(0, {"time": 0.0, "weights": self._default_weights})

        if duration <= 0:
            return keyframes

        last_time = keyframes[-1]["time"]
        if duration - last_time > 1e-3:
            keyframes.append({"time": round(duration, 4), "weights": self._default_weights})

        return keyframes