"""Tests for the pure audio helpers."""

import asyncio
import time

from custom_components.hilferuf.audio import as_stream, build_sentence, clean_details, collect_audio


async def _chunks(n: int, size: int = 100, pause: float = 0.0):
    for _ in range(n):
        if pause:
            await asyncio.sleep(pause)
        yield b"\x01" * size


async def _silent_forever():
    while True:
        await asyncio.sleep(3600)
        yield b""


async def test_collect_stops_at_max_bytes() -> None:
    audio = await collect_audio(_chunks(50), max_bytes=1000, max_seconds=5)
    assert len(audio) == 1000


async def test_collect_returns_when_stream_ends() -> None:
    audio = await collect_audio(_chunks(3), max_bytes=10_000, max_seconds=5)
    assert len(audio) == 300


async def test_collect_returns_after_time_limit_on_silent_stream() -> None:
    start = time.monotonic()
    audio = await collect_audio(_silent_forever(), max_bytes=10_000, max_seconds=0.2)
    assert audio == b""
    assert time.monotonic() - start < 1.0


async def test_collect_keeps_audio_received_before_time_limit() -> None:
    audio = await collect_audio(_chunks(100, pause=0.05), max_bytes=1_000_000, max_seconds=0.3)
    assert 0 < len(audio) < 100 * 100


async def test_as_stream_replays_everything() -> None:
    data = bytes(range(256)) * 20
    assert b"".join([c async for c in as_stream(data, chunk_size=1000)]) == data


def test_clean_details_strips_trigger_and_punctuation() -> None:
    assert clean_details("Hilfe! Hilfe, Feuer!", "Hilfe") == "Feuer"
    assert clean_details("hilfe einbrecher im keller.", "Hilfe") == "einbrecher im keller"
    assert clean_details("Hilfe!", "Hilfe") == ""
    assert clean_details(None, "Hilfe") == ""
    assert clean_details("", "Hilfe") == ""


def test_build_sentence_always_starts_with_trigger() -> None:
    assert build_sentence("Hilfe", "Feuer") == "Hilfe Feuer"
    assert build_sentence("Hilfe", "") == "Hilfe"
