"""Config and options flow for Hilferuf."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers import selector
import voluptuous as vol

from .const import (
    CONF_LISTEN_SECONDS,
    CONF_TRIGGER_WORD,
    CONF_WRAPPED_STT,
    DEFAULT_LISTEN_SECONDS,
    DEFAULT_TRIGGER_WORD,
    DOMAIN,
)


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    wrapped = defaults.get(CONF_WRAPPED_STT)
    return vol.Schema(
        {
            vol.Optional(
                CONF_WRAPPED_STT, description={"suggested_value": wrapped} if wrapped else None
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="stt")),
            vol.Required(
                CONF_LISTEN_SECONDS, default=defaults.get(CONF_LISTEN_SECONDS, DEFAULT_LISTEN_SECONDS)
            ): selector.NumberSelector(selector.NumberSelectorConfig(min=1, max=8, step=0.5, unit_of_measurement="s")),
            vol.Required(
                CONF_TRIGGER_WORD, default=defaults.get(CONF_TRIGGER_WORD, DEFAULT_TRIGGER_WORD)
            ): selector.TextSelector(),
        }
    )


class HilferufConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create one Hilferuf speech-to-text entity per entry."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the wrapped engine, the listening window and the trigger word."""
        if user_input is not None:
            return self.async_create_entry(title=user_input[CONF_TRIGGER_WORD], data={}, options=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> HilferufOptionsFlow:
        """Allow changing the settings later."""
        return HilferufOptionsFlow()


class HilferufOptionsFlow(OptionsFlowWithReload):
    """Change wrapped engine, listening window or trigger word; the entry reloads afterwards."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the same form as the setup, filled with the current values."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(step_id="init", data_schema=_schema(dict(self.config_entry.options)))
