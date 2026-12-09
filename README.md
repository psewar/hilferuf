# Hilferuf

A Home Assistant speech-to-text entity for a "Hilfe" (help) wake word. It makes sure that **the wake word alone**
reaches your automation, even when nothing intelligible follows it, and adds whatever was said after it as details.

[Deutsch weiter unten](#deutsch)

## Why

Home Assistant stops a voice pipeline when speech-to-text returns no text. A child who shouts "Hilfe!" and then cries
would therefore never reach the alarm automation, although the satellite detected the wake word. This entity always
returns `Hilfe` (the trigger word) and appends the transcript of a wrapped speech-to-text engine, e.g.
`Hilfe Feuer im Keller`. Details: [docs/adr](docs/adr/README.md).

## Setup

1. Install via HACS (custom repository) or copy `custom_components/hilferuf` into your configuration.
2. Settings → Devices & services → Add integration → **Hilferuf**. Choose:
   - **Speech-to-text for details**: any existing `stt` entity (optional).
   - **Listening window**: seconds to listen after the wake word (default 4).
   - **Trigger word**: first word of every result (default `Hilfe`).
3. Create a voice assistant (pipeline) "Hilferuf" that uses `stt.hilfe` as speech-to-text and the Home Assistant
   conversation agent.
4. On each satellite set the second wake word to your "Hilfe" model and its assistant to the "Hilferuf" pipeline.
5. In your alarm automation, use a sentence trigger with `Hilfe` and `Hilfe {details}`; pass `trigger.slots.details`
   (if present) to your notification.

The entity's attributes show what happened last: `last_wrapped_result` (`ok`, `no_audio`, `no_text`,
`wrapped_missing`, `wrapped_unsupported`, `wrapped_timeout`, `wrapped_error`), `last_audio_seconds`, `last_details`,
`last_sentence`.

## Limits

Every detection of the wake word becomes an alarm. How often that happens by mistake depends entirely on the wake word
model. Measure it before relying on it.

---

## Deutsch

Eine Spracherkennungs-Entität für Home Assistant, gedacht für ein Weckwort „Hilfe“. Sie sorgt dafür, dass **schon das
Weckwort allein** die Automation erreicht, auch wenn danach nichts Verständliches folgt. Was nach dem Weckwort gesagt
wird, hängt sie als Details an.

### Warum

Home Assistant bricht eine Sprach-Pipeline ab, wenn die Spracherkennung keinen Text liefert. Ein Kind, das „Hilfe!“
ruft und dann weint, käme so nie bei der Alarm-Automation an, obwohl der Satellit das Weckwort erkannt hat. Diese
Entität liefert immer `Hilfe` (das Auslösewort) und hängt an, was eine eingebundene Spracherkennung verstanden hat,
z. B. `Hilfe Feuer im Keller`. Begründungen: [docs/adr](docs/adr/README.md).

### Einrichtung

1. Über HACS (benutzerdefiniertes Repository) installieren oder `custom_components/hilferuf` in die Konfiguration
   kopieren.
2. Einstellungen → Geräte & Dienste → Integration hinzufügen → **Hilferuf**. Auswählen:
   - **Spracherkennung für Details**: eine vorhandene `stt`-Entität (freiwillig).
   - **Hörfenster**: Sekunden, die nach dem Weckwort zugehört wird (Vorgabe 4).
   - **Auslösewort**: erstes Wort jedes Ergebnisses (Vorgabe `Hilfe`).
3. Einen Sprachassistenten (Pipeline) „Hilferuf“ anlegen, der `stt.hilfe` als Spracherkennung und den Home-Assistant-
   Gesprächsagenten nutzt.
4. Auf jedem Satelliten das zweite Weckwort auf das „Hilfe“-Modell und dessen Assistenten auf „Hilferuf“ stellen.
5. In der Alarm-Automation einen Satz-Auslöser mit `Hilfe` und `Hilfe {details}` verwenden und
   `trigger.slots.details` (falls vorhanden) in die Benachrichtigung übernehmen.

Die Attribute der Entität zeigen, was zuletzt geschah: `last_wrapped_result` (Werte siehe oben),
`last_audio_seconds`, `last_details`, `last_sentence`.

### Grenzen

Jede Erkennung des Weckworts wird zum Alarm. Wie oft das irrtümlich passiert, hängt allein vom Weckwort-Modell ab.
Vor dem Verlass darauf messen.
