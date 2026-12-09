---
status: accepted
date: 2026-12-09
decision-makers: maintainer
---

# Dedicated wake word "Hilfe" instead of a sentence after the regular wake word

## Context and Problem Statement

Anyone, including young children, should be able to call for help by shouting "Hilfe" at a voice satellite. With
only the regular wake word ("Okay Nabu"), a caller has to say the wake word, wait until the satellite listens, and then
say "Hilfe". When the word follows in the same breath, the satellite is not listening yet, the voice activity detector
never sees speech start, and nothing happens. A child in distress will not follow a two-step protocol.

## Decision Drivers

* Must work with one word, shouted, in a child's voice, without any preceding phrase.
* Must run locally on satellites that run microWakeWord models and support a second wake word with its own pipeline.
* False alarms must stay rare enough that the alarm is taken seriously.

## Considered Options

* Sentence trigger after "Okay Nabu" only (status quo).
* Custom microWakeWord model "Hilfe" as the satellites' second wake word, with its own pipeline.
* Continuous transcription of all audio and keyword search.

## Decision Outcome

Chosen option: "Custom microWakeWord model", because it is the only option that reacts to the single word itself,
runs on the satellites as they are, and keeps audio local until the word is detected. Continuous transcription was
rejected for privacy and load reasons.

### Consequences

* Good, because one shouted word is enough.
* Good, because the satellites already offer a second wake word slot, so "Okay Nabu" keeps working unchanged.
* Bad, because the model must be trained (synthetic German voices, pitched up for children) and its false-accept rate
  has to be measured before it is trusted.
* Bad, because the satellite's pipeline would still drop the request when nothing follows the wake word; see
  [ADR-0002](0002-wrap-speech-to-text-so-the-wake-word-alone-triggers.md).

### Confirmation

The trained model reports its false accepts per hour on held-out negative audio, and recall on voices that were never
used in training, before it is deployed. A real shout at each satellite must reach the alarm.
