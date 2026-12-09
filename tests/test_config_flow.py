"""Tests for the config and options flow."""

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.hilferuf.const import CONF_LISTEN_SECONDS, CONF_TRIGGER_WORD, CONF_WRAPPED_STT, DOMAIN


async def test_user_flow_creates_entry(hass: HomeAssistant, enable_custom_integrations: None) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_WRAPPED_STT: "stt.details", CONF_LISTEN_SECONDS: 4, CONF_TRIGGER_WORD: "Hilfe"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Hilfe"
    assert result["options"][CONF_WRAPPED_STT] == "stt.details"
    await hass.async_block_till_done()
    assert hass.states.get("stt.hilfe") is not None


async def test_options_flow_changes_window(hass: HomeAssistant, enable_custom_integrations: None) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_LISTEN_SECONDS: 4, CONF_TRIGGER_WORD: "Hilfe"}
    )
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_LISTEN_SECONDS: 2.5, CONF_TRIGGER_WORD: "Hilfe"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("stt.hilfe").attributes["listen_seconds"] == 2.5
