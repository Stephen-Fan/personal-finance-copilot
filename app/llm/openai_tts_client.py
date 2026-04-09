from __future__ import annotations

import base64

from openai import OpenAI

from app.core.settings import get_settings


class OpenAITTSClient:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured")
        self.model = settings.openai_tts_model
        self.default_voice = settings.openai_tts_voice
        self.client = OpenAI(api_key=settings.openai_api_key)

    def synthesize(
        self,
        text: str,
        voice: str | None = None,
        audio_format: str = "mp3",
    ) -> dict[str, str]:
        normalized_format = audio_format.lower()
        if normalized_format != "mp3":
            raise ValueError("Only mp3 speech_format is currently supported")
        response = self.client.audio.speech.create(
            model=self.model,
            voice=voice or self.default_voice,
            input=text,
            response_format=normalized_format,
        )
        audio_bytes = response.read() if hasattr(response, "read") else response.content
        return {
            "audio_base64": base64.b64encode(audio_bytes).decode("utf-8"),
            "mime_type": "audio/mpeg",
            "model": self.model,
            "voice": voice or self.default_voice,
        }
