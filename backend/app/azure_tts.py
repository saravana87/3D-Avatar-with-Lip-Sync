from __future__ import annotations

import base64
import logging
from typing import List

import azure.cognitiveservices.speech as speechsdk

from .config import Settings
from .viseme_converter import VisemeConverter, VisemeEvent

logger = logging.getLogger(__name__)


class SynthesisError(RuntimeError):
    """Raised when the speech service is unable to synthesize audio."""


class AzureSynthesizer:
    """Wrapper around Azure Neural TTS generating audio plus viseme events."""

    def __init__(self, settings: Settings, converter: VisemeConverter):
        self._settings = settings
        self._converter = converter
        self._speech_config = speechsdk.SpeechConfig(
            subscription=settings.azure_speech_key,
            region=settings.azure_speech_region,
        )
        self._speech_config.speech_synthesis_voice_name = settings.azure_speech_voice
        self._speech_config.set_speech_synthesis_output_format(
            speechsdk.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3
        )
        self._speech_config.set_property(
            speechsdk.PropertyId.SpeechServiceResponse_RequestSentenceBoundary,
            "true",
        )
        self._speech_config.set_property(
            speechsdk.PropertyId.SpeechServiceResponse_RequestWordBoundary,
            "true",
        )

    def synthesize(self, text: str, emotion: str | None = None) -> dict[str, object]:
        synthesizer = speechsdk.SpeechSynthesizer(
            speech_config=self._speech_config,
            audio_config=None,  # Return audio data instead of playing
        )

        viseme_events: List[VisemeEvent] = []

        def _handle_viseme(evt: speechsdk.VisemeEventArgs) -> None:
            offset_seconds = evt.audio_offset / 10_000_000  # 100-nanosecond units
            viseme_events.append(VisemeEvent(time=offset_seconds, viseme_id=evt.viseme_id))

        synthesizer.viseme_received.connect(_handle_viseme)

        ssml = self._build_ssml(text, emotion)
        logger.debug("Synthesizing SSML: %s", ssml)

        result = synthesizer.speak_ssml_async(ssml).get()

        if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
            cancellation = speechsdk.SpeechSynthesisCancellationDetails(result)
            message = f"Speech synthesis failed: {cancellation.reason}: {cancellation.error_details}"
            logger.error(message)
            raise SynthesisError(message)

        audio_data = result.audio_data
        duration_seconds = result.audio_duration.total_seconds()
        keyframes = self._converter.to_keyframes(viseme_events, duration_seconds)

        encoded_audio = base64.b64encode(audio_data).decode("utf-8")

        return {
            "audio_base64": encoded_audio,
            "duration": round(duration_seconds, 4),
            "keyframes": keyframes,
        }

    def _build_ssml(self, text: str, emotion: str | None) -> str:
        express_attr = f' style="{emotion}"' if emotion else ""
        escaped_text = _escape_text(text)
        return (
            "<speak version='1.0' xml:lang='en-US'>"
            f"<voice name='{self._settings.azure_speech_voice}'>"
            f"<mstts:express-as xmlns:mstts='https://www.w3.org/2001/mstts'{express_attr}>"
            f"{escaped_text}"
            "</mstts:express-as>"
            "</voice>"
            "</speak>"
        )


def _escape_text(text: str) -> str:
    from xml.sax.saxutils import escape

    return escape(text, {"'": "&apos;", '"': "&quot;"})
