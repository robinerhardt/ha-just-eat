"""Configuration flow for a one-time Lieferando refresh token."""

from __future__ import annotations

from aiohttp import ClientError
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType
import voluptuous as vol

from .api import AuthenticationError, LieferandoError, RateLimitedError
from .auth import async_refresh_tokens
from .const import CONF_REFRESH_TOKEN, DOMAIN
from .coordinator import token_entry_data

TOKEN_SCHEMA = vol.Schema({vol.Required(CONF_REFRESH_TOKEN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))})


class LieferandoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up and reauthenticate a single Lieferando account."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        return await self._async_token_form("user", user_input)

    async def async_step_reauth(self, entry_data: dict) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict | None = None) -> ConfigFlowResult:
        return await self._async_token_form("reauth_confirm", user_input)

    async def _async_token_form(self, step_id: str, user_input: dict | None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            token = user_input[CONF_REFRESH_TOKEN].strip()
            if not token:
                errors[CONF_REFRESH_TOKEN] = "invalid_auth"
            else:
                try:
                    tokens = await async_refresh_tokens(async_get_clientsession(self.hass), token)
                except AuthenticationError:
                    errors["base"] = "invalid_auth"
                except RateLimitedError:
                    errors["base"] = "rate_limited"
                except (LieferandoError, ClientError):
                    errors["base"] = "cannot_connect"
                else:
                    data = token_entry_data(tokens)
                    if step_id == "reauth_confirm":
                        return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates=data)
                    return self.async_create_entry(title="Lieferando", data=data)
        return self.async_show_form(step_id=step_id, data_schema=TOKEN_SCHEMA, errors=errors)
