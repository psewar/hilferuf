"""Tests for the Hilferuf speech-to-text entity."""

from __future__ import annotations

import asyncio
from unittest.mock import MagicMock, patch

from homeassistant.components import stt
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hilferuf.const import (
    CONF_LISTEN_SECONDS,
    CONF_TRIGGER_WORD,
    CONF_WRAPPED_STT,
    DOMAIN,
    RESULT_NO_AUDIO,
    RESULT_NO_TEXT,
    RESULT_OK,
    RESULT_WRAPPED_ERROR,
    RESULT_WRAPPED_MISSING,
    RESULT_WRAPPED_TIMEOUT,
    RESULT_WRAPPED_UNSUPPORTED,
)

ENTITY_ID = "stt.hilfe"
WRAPPED = "stt.details"
METADATA = stt.SpeechMetadata(
    language="de-CH",
    format=stt.AudioFormats.WAV,
    codec=stt.AudioCodecs.PCM,
    bit_rate=stt.AudioBitRates.BITRATE_16,
    sample_rate=stt.AudioSampleRates.SAMPLERATE_16000,
    channel=stt.AudioChannels.CHANNEL_MONO,
)


async def _audio(seconds: float):
    for _ in range(int(seconds * 50)):
        yield b"\x00\x01" * 320  # 20 ms at 16 kHz


async def _nothing():
    return
    yield b""  # pragma: no cover


@pytest.fixture
async def entity(hass: HomeAssistant, enable_custom_integrations: None) -> stt.SpeechToTextEntity:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Hilfe",
        options={CONF_WRAPPED_STT: WRAPPED, CONF_LISTEN_SECONDS: 1.0, CONF_TRIGGER_WORD: "Hilfe"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    ent = stt.async_get_speech_to_text_entity(hass, ENTITY_ID)
    assert ent is not None
    return ent


def _wrapped(result=None, raises=None, hangs=False, supported=True) -> MagicMock:
    mock = MagicMock()
    mock.check_metadata.return_value = supported

    async def process(metadata, stream):
        async for _ in stream:
            pass
        if hangs:
            await asyncio.sleep(3600)
        if raises:
            raise raises
        return result

    mock.internal_async_process_audio_stream = process
    return mock


async def _run(hass, entity, wrapped, audio):
    real = stt.async_get_speech_to_text_entity

    def lookup(h, entity_id):
        return wrapped if entity_id == WRAPPED else real(h, entity_id)

    with patch("custom_components.hilferuf.stt.stt.async_get_speech_to_text_entity", side_effect=lookup):
        result = await entity.async_process_audio_stream(METADATA, audio)
    assert result.result == stt.SpeechResultState.SUCCESS
    return result.text, hass.states.get(ENTITY_ID).attributes


async def test_details_are_appended(hass: HomeAssistant, entity) -> None:
    w = _wrapped(stt.SpeechResult("Hilfe! Feuer im Keller.", stt.SpeechResultState.SUCCESS))
    text, attrs = await _run(hass, entity, w, _audio(2))
    assert text == "Hilfe Feuer im Keller"
    assert attrs["last_wrapped_result"] == RESULT_OK
    assert attrs["last_audio_seconds"] == pytest.approx(1.0, abs=0.05)


@pytest.mark.parametrize(
    ("wrapped", "audio", "expected"),
    [
        (None, "speech", RESULT_WRAPPED_MISSING),
        ("raises", "speech", RESULT_WRAPPED_ERROR),
        ("empty", "speech", RESULT_NO_TEXT),
        ("failed", "speech", RESULT_NO_TEXT),
        ("unsupported", "speech", RESULT_WRAPPED_UNSUPPORTED),
        ("ok", "none", RESULT_NO_AUDIO),
    ],
)
async def test_always_returns_trigger_word(hass: HomeAssistant, entity, wrapped, audio, expected) -> None:
    w = {
        None: None,
        "raises": _wrapped(raises=RuntimeError("model crashed")),
        "empty": _wrapped(stt.SpeechResult("", stt.SpeechResultState.SUCCESS)),
        "failed": _wrapped(stt.SpeechResult(None, stt.SpeechResultState.ERROR)),
        "unsupported": _wrapped(supported=False),
        "ok": _wrapped(stt.SpeechResult("Feuer", stt.SpeechResultState.SUCCESS)),
    }[wrapped]
    text, attrs = await _run(hass, entity, w, _audio(1) if audio == "speech" else _nothing())
    assert text == "Hilfe"
    assert attrs["last_wrapped_result"] == expected


async def test_hanging_wrapped_engine_does_not_block(hass: HomeAssistant, entity) -> None:
    with patch("custom_components.hilferuf.stt.WRAPPED_STT_TIMEOUT_SECONDS", 0.2):
        text, attrs = await _run(hass, entity, _wrapped(hangs=True), _audio(1))
    assert text == "Hilfe"
    assert attrs["last_wrapped_result"] == RESULT_WRAPPED_TIMEOUT
