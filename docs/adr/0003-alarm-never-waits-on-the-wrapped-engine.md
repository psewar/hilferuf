---
status: accepted
date: 2026-12-09
decision-makers: maintainer
---

# The alarm never waits long on the wrapped engine: bounded listening window and timeout

## Context and Problem Statement

After the wake word the pipeline streams audio until its voice activity detector sees the end of speech, which can
take up to about 15 seconds when nobody speaks clearly (observed in pipeline debug runs). The wrapped engine may be a
local model that is busy or a network service that is down. Every second spent here delays the alarm.

## Decision Drivers

* Details are optional; speed of the alarm is not.
* Short calls ("Hilfe, Feuer!") fit into a few seconds.
* No exception may stop the alarm, and timeouts must be a reported state, not an error path.

## Considered Options

* Listen until the pipeline's own end-of-speech detection.
* Fixed, configurable listening window (default 4 s) plus a hard timeout for the wrapped engine (10 s).
* No details at all (return the trigger word immediately).

## Decision Outcome

Chosen option: "Fixed, configurable listening window plus hard timeout", because it bounds the delay while keeping
the details that matter. The window ends early when the stream ends; it is measured in audio bytes and backed by a
wall-clock limit for silent streams. Timeouts use `asyncio.wait` and are reported as `wrapped_timeout`.

### Consequences

* Good, because the worst-case delay is known: listening window plus wrapped timeout.
* Good, because "no details" remains possible by not configuring a wrapped engine.
* Bad, because long explanations are cut off after the window.

### Confirmation

Tests check that a silent stream returns after the wall-clock limit and that a hanging wrapped engine yields the
trigger word with `last_wrapped_result: wrapped_timeout`.
