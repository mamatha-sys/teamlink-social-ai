"""Sarvam Bulbul v3, an Indian voice for Telugu and English.
https://docs.sarvam.ai/api-reference/text-to-speech/convert, checked 26 Dec 2026."""

import base64
import binascii
import io
import wave
from decimal import Decimal

import httpx2

from app.core.config import get_settings
from app.providers.base import ErrorKind, MediaResult, ProviderError, TTSRequest
from app.providers.http import refused, unreachable

URL = "https://api.sarvam.ai/text-to-speech"
MODEL = "bulbul:v3"
MAX_CHARACTERS = 2500
# Rupees for one character: 3 for each 1,000, and 18% GST that the price list leaves out.
INR_PER_CHARACTER = Decimal("0.003") * Decimal("1.18")
LANGUAGES = {"te": "te-IN", "en": "en-IN"}


def wav_duration_ms(data: bytes) -> int:
    """Counted from the sound itself, because some servers leave the length in the header empty."""
    with wave.open(io.BytesIO(data)) as sound:
        size = sound.getnchannels() * sound.getsampwidth()
        count: int = len(sound.readframes(sound.getnframes())) // size
        rate: int = sound.getframerate()
        return count * 1000 // rate


class SarvamTTS:
    key = "sarvam"
    is_mock = False

    def __init__(self, http_client: httpx2.AsyncClient | None = None) -> None:
        s = get_settings()
        self._key = s.sarvam_api_key.get_secret_value()
        self._voices = {"female": s.tts_voice_female, "male": s.tts_voice_male}
        self._rate = s.usd_inr
        self._http = http_client

    def worst_case_cost_usd(self, request: TTSRequest) -> Decimal:
        return len(request.text) * INR_PER_CHARACTER / self._rate

    async def synthesize(self, request: TTSRequest) -> MediaResult:
        if len(request.text) > MAX_CHARACTERS:
            raise ProviderError(ErrorKind.VALIDATION, "The text is too long for one recording")
        if self._http is not None:
            return await self._speak(self._http, request)
        async with httpx2.AsyncClient(timeout=120) as http:
            return await self._speak(http, request)

    async def _speak(self, http: httpx2.AsyncClient, request: TTSRequest) -> MediaResult:
        cost = self.worst_case_cost_usd(request)
        body = {
            "text": request.text,
            "language_code": LANGUAGES[request.language],
            "model": MODEL,
            "speaker": self._voices[request.voice],
            "pace": request.pace,
            "speech_sample_rate": 24_000,
            "output_audio_codec": "wav",
        }
        try:
            answer = await http.post(URL, json=body, headers={"api-subscription-key": self._key})
        except httpx2.HTTPError as exc:
            raise unreachable("the voice service", exc, cost_usd=None, model=MODEL) from exc
        if answer.status_code != 200:
            raise refused("The voice service", answer, model=MODEL)
        try:
            data = base64.b64decode(answer.json()["audios"][0], validate=True)
            length = wav_duration_ms(data)
        except (ValueError, KeyError, IndexError, binascii.Error, wave.Error, EOFError) as exc:
            raise ProviderError(
                ErrorKind.TRANSIENT, "The voice service sent no sound", cost_usd=cost, model=MODEL
            ) from exc
        if length == 0:
            raise ProviderError(
                ErrorKind.TRANSIENT, "The voice service sent no sound", cost_usd=cost, model=MODEL
            )
        return MediaResult(
            provider=self.key,
            model=MODEL,
            cost_usd=cost,
            units={"characters": len(request.text)},
            data=data,
            mime_type="audio/wav",
            duration_ms=length,
        )
