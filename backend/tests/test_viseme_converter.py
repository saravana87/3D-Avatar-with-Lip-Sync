from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.viseme_converter import VisemeConverter, VisemeEvent


def test_converter_inserts_default_frames():
    mapping_path = Path(__file__).resolve().parents[1] / "app" / "data" / "viseme_map.json"
    converter = VisemeConverter(mapping_path)

    events = [VisemeEvent(time=0.2, viseme_id=6), VisemeEvent(time=0.5, viseme_id=10)]
    keyframes = converter.to_keyframes(events, duration=1.0)

    assert keyframes[0]["time"] == 0.0
    assert keyframes[-1]["time"] == 1.0
    assert keyframes[1]["weights"]["mouthSmile_L"] == 0.2
    assert keyframes[2]["weights"]["mouthPucker"] == 0.4


def test_converter_handles_empty_events():
    mapping_path = Path(__file__).resolve().parents[1] / "app" / "data" / "viseme_map.json"
    converter = VisemeConverter(mapping_path)

    keyframes = converter.to_keyframes([], duration=0.8)

    assert len(keyframes) == 2
    assert keyframes[0]["time"] == 0.0
    assert keyframes[1]["time"] == 0.8