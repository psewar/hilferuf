---
status: accepted
date: 2026-12-09
decision-makers: maintainer
---

# Wrap speech-to-text so that the wake word alone triggers the alarm

## Context and Problem Statement

A satellite that detects the "Hilfe" wake word starts its pipeline: speech-to-text, then the conversation agent, where
an automation's sentence trigger fires the alarm. Home Assistant's pipeline stops with `stt-no-text-recognized` when the
transcript is empty (`assist_pipeline/default_pipeline.py`). A child who shouts only "Hilfe" and then cries or stays
silent produces exactly that, so the alarm would not fire although the wake word was detected.

The wake word itself is the alarm signal. Words after it ("Feuer", "Einbrecher") are welcome details, never a
precondition.

## Decision Drivers

* The alarm must not depend on recognising any speech after the wake word.
* Details should still reach the notification when they are spoken.
* The alarm logic (who is notified, how often) stays in a Home Assistant automation where it can be changed without
  code.
* No changes to Home Assistant core or to the satellites.

## Considered Options

* Speech-to-text entity that always returns the trigger word and appends what a wrapped engine heard.
* Custom conversation agent for the help pipeline that fires the alarm for any text.
* Automation on satellite state (e.g. "listening" after the second wake word).

## Decision Outcome

Chosen option: "Speech-to-text entity that always returns the trigger word", because it is the only option that is
not stopped by an empty transcript. A conversation agent is never reached when speech-to-text returns nothing, and the
satellite state does not say which wake word started the run.

The entity returns `"<trigger word> <details>"`. The existing automation keeps its sentence trigger and gains a
wildcard form (`Hilfe {details}`) to pass the details on.

### Consequences

* Good, because every detection of the wake word reaches the automation, with or without further speech.
* Good, because the automation remains the single place for alarm behaviour.
* Good, because the wrapped engine is replaceable (any `stt` entity).
* Bad, because a false wake word detection always becomes an alarm; the wake word model's false-accept rate is the
  only filter (see ADR-0001).
* Neutral, because the help pipeline must use this entity as its speech-to-text engine; the regular pipeline is
  untouched.

### Confirmation

Tests cover: no audio, no wrapped engine, wrapped engine failing, hanging, unsupported, empty, and returning text. In
every case the result is successful and starts with the trigger word. The entity reports each outcome as the attribute
`last_wrapped_result`.
