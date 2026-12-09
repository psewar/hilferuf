"""Constants for the Hilferuf integration."""

DOMAIN = "hilferuf"

CONF_WRAPPED_STT = "wrapped_stt"
CONF_LISTEN_SECONDS = "listen_seconds"
CONF_TRIGGER_WORD = "trigger_word"

DEFAULT_LISTEN_SECONDS = 4.0
DEFAULT_TRIGGER_WORD = "Hilfe"

# Upper bound for the wrapped speech-to-text engine; the alarm must not wait longer than this for details.
WRAPPED_STT_TIMEOUT_SECONDS = 10.0

# Facts the entity reports about its last run (attribute "last_wrapped_result").
RESULT_OK = "ok"
RESULT_NO_AUDIO = "no_audio"
RESULT_NO_TEXT = "no_text"
RESULT_WRAPPED_MISSING = "wrapped_missing"
RESULT_WRAPPED_UNSUPPORTED = "wrapped_unsupported"
RESULT_WRAPPED_TIMEOUT = "wrapped_timeout"
RESULT_WRAPPED_ERROR = "wrapped_error"
