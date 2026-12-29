"""Configuration flow for a regional Just Eat refresh token."""

from __future__ import annotations

from aiohttp import ClientError
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectSelector, SelectSelectorConfig, SelectSelectorMode,
    TextSelector, TextSelectorConfig, TextSelectorType,
)
import voluptuous as vol

from .api import AuthenticationError, JustEatError, RateLimitedError
from .auth import async_refresh_tokens, parse_refresh_token
from .const import CONF_COUNTRY, CONF_REFRESH_TOKEN, DEFAULT_COUNTRY, DOMAIN, MARKETS, NAME, get_market
from .coordinator import token_entry_data

GUIDE_URL = "https://github.com/robinerhardt/ha-just-eat#connect-your-account"

def _token_schema(country: str, *, reauth: bool) -> vol.Schema:
    schema = {}
    if not reauth:
        schema[vol.Required(CONF_COUNTRY, default=country)] = SelectSelector(
            SelectSelectorConfig(
                options=[{"value": code, "label": market.label} for code, market in MARKETS.items()],
                mode=SelectSelectorMode.DROPDOWN,
            )
        )
    schema[vol.Required(CONF_REFRESH_TOKEN)] = TextSelector(
        TextSelectorConfig(type=TextSelectorType.PASSWORD)
    )
    return vol.Schema(schema)


class JustEatConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up and reauthenticate a single regional account."""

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
        reauth = step_id == "reauth_confirm"
        if reauth:
            country = self._get_reauth_entry().data.get(CONF_COUNTRY, DEFAULT_COUNTRY)
        else:
            country = (user_input or {}).get(CONF_COUNTRY, DEFAULT_COUNTRY)

        try:
            market = get_market(country)
        except ValueError:
            errors[CONF_COUNTRY if not reauth else "base"] = "invalid_country"
            market = get_market(DEFAULT_COUNTRY)

        if user_input is not None and not errors:
            try:
                token = parse_refresh_token(user_input[CONF_REFRESH_TOKEN])
            except ValueError:
                errors[CONF_REFRESH_TOKEN] = "invalid_token_format"
            else:
                try:
                    tokens = await async_refresh_tokens(
                        async_get_clientsession(self.hass), token, country=market.country
                    )
                except AuthenticationError:
                    errors["base"] = "invalid_auth"
                except RateLimitedError:
                    errors["base"] = "rate_limited"
                except (JustEatError, ClientError):
                    errors["base"] = "cannot_connect"
                else:
                    data = {**token_entry_data(tokens), CONF_COUNTRY: market.country}
                    if reauth:
                        return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates=data)
                    return self.async_create_entry(title=NAME, data=data)

        placeholders = {"guide_url": GUIDE_URL}
        if reauth:
            placeholders["website"] = market.origin

        return self.async_show_form(
            step_id=step_id,
            data_schema=_token_schema(market.country, reauth=reauth),
            errors=errors,
            description_placeholders=placeholders,
        )
