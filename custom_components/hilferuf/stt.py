"""Speech-to-text entity that always answers with the trigger word, plus whatever a wrapped engine heard.

Used as the speech-to-text engine of a dedicated pipeline that a satellite runs after its "Hilfe" wake word.
The wake word itself is the alarm; the transcript only adds details ("Hilfe Feuer"). See docs/adr/0001 and 0002.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable
import logging
from typing import Any

from homeassistant.components import stt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .audio import as_stream, build_sentence, clean_details, collect_audio
from .const import (
    CONF_LISTEN_SECONDS,
    CONF_TRIGGER_WORD,
    CONF_WRAPPED_STT,
    DEFAULT_LISTEN_SECONDS,
    DEFAULT_TRIGGER_WORD,
    DOMAIN,
    RESULT_NO_AUDIO,
    RESULT_NO_TEXT,
    RESULT_OK,
    RESULT_WRAPPED_ERROR,
    RESULT_WRAPPED_MISSING,
    RESULT_WRAPPED_TIMEOUT,
    RESULT_WRAPPED_UNSUPPORTED,
    WRAPPED_STT_TIMEOUT_SECONDS,
)

_LOGGER = logging.getLogger(__name__)

LANGUAGES = ["de", "de-DE", "de-CH", "de-AT", "de-LI", "de-LU"]
BYTES_PER_SECOND = 16000 * 2  # 16 kHz, 16 bit, mono


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the Hilferuf speech-to-text entity."""
    async_add_entities([HilferufSpeechToText(entry)])


class HilferufSpeechToText(stt.SpeechToTextEntity):
    """Returns "<trigger word> <details>" for every request; never fails and never returns empty text."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, entry: ConfigEntry) -> None:
        """Store the configuration of the entry."""
        options = {**entry.data, **entry.options}
        self._wrapped_id: str | None = options.get(CONF_WRAPPED_STT) or None
        self._listen_seconds = float(options.get(CONF_LISTEN_SECONDS, DEFAULT_LISTEN_SECONDS))
        self._trigger_word = str(options.get(CONF_TRIGGER_WORD, DEFAULT_TRIGGER_WORD)).strip() or DEFAULT_TRIGGER_WORD
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title, entry_type=DeviceEntryType.SERVICE
        )
        self._last: dict[str, Any] = {}

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Facts about the last request: what the wrapped engine did and what was handed on."""
        return {"wrapped_stt": self._wrapped_id, "listen_seconds": self._listen_seconds, **self._last}

    @property
    def supported_languages(self) -> list[str]:
        """German variants; the trigger word is German."""
        return LANGUAGES

    @property
    def supported_formats(self) -> list[stt.AudioFormats]:
        """Only WAV, as sent by assist pipelines."""
        return [stt.AudioFormats.WAV]

    @property
    def supported_codecs(self) -> list[stt.AudioCodecs]:
        """Only raw PCM."""
        return [stt.AudioCodecs.PCM]

    @property
    def supported_bit_rates(self) -> list[stt.AudioBitRates]:
        """16 bit."""
        return [stt.AudioBitRates.BITRATE_16]

    @property
    def supported_sample_rates(self) -> list[stt.AudioSampleRates]:
        """16 kHz."""
        return [stt.AudioSampleRates.SAMPLERATE_16000]

    @property
    def supported_channels(self) -> list[stt.AudioChannels]:
        """Mono."""
        return [stt.AudioChannels.CHANNEL_MONO]

    async def async_process_audio_stream(
        self, metadata: stt.SpeechMetadata, stream: AsyncIterable[bytes]
    ) -> stt.SpeechResult:
        """Listen for at most listen_seconds, ask the wrapped engine for details, always succeed."""
        audio = await collect_audio(
            stream,
            max_bytes=int(self._listen_seconds * BYTES_PER_SECOND),
            max_seconds=self._listen_seconds + 1.0,
        )
        state, heard = await self._details(metadata, audio)
        details = clean_details(heard, self._trigger_word)
        sentence = build_sentence(self._trigger_word, details)
        self._last = {
            "last_wrapped_result": state,
            "last_audio_seconds": round(len(audio) / BYTES_PER_SECOND, 2),
            "last_details": details,
            "last_sentence": sentence,
        }
        self.async_write_ha_state()
        _LOGGER.debug("Hilferuf: %s", self._last)
        return stt.SpeechResult(sentence, stt.SpeechResultState.SUCCESS)

    async def _details(self, metadata: stt.SpeechMetadata, audio: bytes) -> tuple[str, str | None]:
        """Ask the wrapped engine what followed the wake word. Returns (state, text); never raises."""
        if not audio:
            return RESULT_NO_AUDIO, None
        if not self._wrapped_id:
            return RESULT_WRAPPED_MISSING, None
        wrapped = stt.async_get_speech_to_text_entity(self.hass, self._wrapped_id)
        if wrapped is None:
            return RESULT_WRAPPED_MISSING, None
        if not wrapped.check_metadata(metadata):
            return RESULT_WRAPPED_UNSUPPORTED, None

        task = asyncio.ensure_future(wrapped.internal_async_process_audio_stream(metadata, as_stream(audio)))
        done, _pending = await asyncio.wait({task}, timeout=WRAPPED_STT_TIMEOUT_SECONDS)
        if task not in done:
            task.cancel()
            return RESULT_WRAPPED_TIMEOUT, None
        # The wrapped engine is foreign code (local model, network service). Whatever it raises must not stop the
        # alarm, and there is no way to check beforehand whether it will fail, so its exception is read here once.
        if task.exception() is not None:
            _LOGGER.warning("Hilferuf: wrapped speech-to-text %s failed: %r", self._wrapped_id, task.exception())
            return RESULT_WRAPPED_ERROR, None
        result: stt.SpeechResult = task.result()
        if result.result != stt.SpeechResultState.SUCCESS or not result.text:
            return RESULT_NO_TEXT, None
        return RESULT_OK, result.text
