"""Pure helpers: collect a bounded slice of an audio stream and build the sentence for the conversation agent.

Kept free of Home Assistant imports so they can be tested in isolation.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable, AsyncIterator
import re

_PUNCTUATION = re.compile(r"[^\w\s'-]", re.UNICODE)
_SPACES = re.compile(r"\s+")


async def collect_audio(stream: AsyncIterable[bytes], max_bytes: int, max_seconds: float) -> bytes:
    """Read at most max_bytes from the stream, and stop after max_seconds of wall-clock time.

    The stream may end earlier (end of speech) or deliver nothing (satellite went quiet); both are normal and
    simply return what arrived. Uses asyncio.wait so that reaching the time limit is a returned state, not an
    exception.
    """
    buffer = bytearray()

    async def read() -> None:
        async for chunk in stream:
            buffer.extend(chunk)
            if len(buffer) >= max_bytes:
                return

    task = asyncio.ensure_future(read())
    done, _pending = await asyncio.wait({task}, timeout=max_seconds)
    if task not in done:
        task.cancel()
        await asyncio.wait({task})
    return bytes(buffer[:max_bytes])


async def as_stream(audio: bytes, chunk_size: int = 2048) -> AsyncIterator[bytes]:
    """Replay collected audio as a stream for the wrapped speech-to-text engine."""
    for start in range(0, len(audio), chunk_size):
        yield audio[start : start + chunk_size]


def clean_details(text: str | None, trigger_word: str) -> str:
    """Strip punctuation and leading repetitions of the trigger word from the wrapped transcript."""
    if not text:
        return ""
    words = _SPACES.sub(" ", _PUNCTUATION.sub(" ", text)).strip().split(" ")
    while words and words[0].casefold() == trigger_word.casefold():
        words.pop(0)
    return " ".join(w for w in words if w)


def build_sentence(trigger_word: str, details: str) -> str:
    """Sentence handed to the conversation agent: always starts with the trigger word."""
    return f"{trigger_word} {details}".strip()
