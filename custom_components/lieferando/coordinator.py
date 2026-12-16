"""Coordinate authenticated order updates for Home Assistant."""

from __future__ import annotations

from datetime import timedelta
import logging
import time

from aiohttp import ClientError, ClientSession
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AuthenticationError, LieferandoClient, LieferandoError, RateLimitedError
from .auth import Tokens, async_refresh_tokens
from .const import (
    ACTIVE_INTERVAL, CONF_ACCESS_TOKEN, CONF_COUNTRY, CONF_EXPIRES_AT,
    CONF_REFRESH_TOKEN, DEFAULT_COUNTRY, IDLE_INTERVAL, get_market,
)
from .models import OrderSnapshot

_LOGGER = logging.getLogger(__name__)


def token_entry_data(tokens: Tokens) -> dict[str, str | float]:
    """Return the credential fields persisted by the config entry."""
    return {
        CONF_ACCESS_TOKEN: tokens.access_token,
        CONF_REFRESH_TOKEN: tokens.refresh_token,
        CONF_EXPIRES_AT: tokens.expires_at,
    }


class LieferandoCoordinator(DataUpdateCoordinator[OrderSnapshot]):
    """One read-only polling connection per account."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, session: ClientSession) -> None:
        self.market = get_market(entry.data.get(CONF_COUNTRY, DEFAULT_COUNTRY))
        super().__init__(hass, _LOGGER, config_entry=entry, name=self.market.brand, update_interval=IDLE_INTERVAL)
        self._entry = entry
        self._session = session
        self._client = LieferandoClient(session, country=self.market.country)
        self._tokens = Tokens(entry.data[CONF_ACCESS_TOKEN], entry.data[CONF_REFRESH_TOKEN], entry.data[CONF_EXPIRES_AT])
        self._next_request_at = 0.0

    async def _refresh(self) -> None:
        tokens = await async_refresh_tokens(self._session, self._tokens.refresh_token, country=self.market.country)
        self._tokens = tokens
        # Persist rotating refresh tokens before performing another request.
        self.hass.config_entries.async_update_entry(self._entry, data={**self._entry.data, **token_entry_data(tokens)})

    async def _async_update_data(self) -> OrderSnapshot:
        if time.monotonic() < self._next_request_at:
            raise UpdateFailed("Lieferando API is temporarily rate limited")
        try:
            if self._tokens.expiring:
                await self._refresh()
            try:
                snapshot = await self._client.async_fetch_orders(self._tokens.access_token)
            except AuthenticationError:
                await self._refresh()
                snapshot = await self._client.async_fetch_orders(self._tokens.access_token)
            self.update_interval = ACTIVE_INTERVAL if snapshot.active_orders else IDLE_INTERVAL
            return snapshot
        except AuthenticationError:
            raise ConfigEntryAuthFailed("Lieferando authorization expired") from None
        except RateLimitedError as error:
            delay = max(error.retry_after or IDLE_INTERVAL, timedelta(seconds=60))
            self._next_request_at = time.monotonic() + delay.total_seconds()
            self.update_interval = delay
            raise UpdateFailed("Lieferando API is rate limited") from None
        except LieferandoError as error:
            raise UpdateFailed(str(error)) from None
        except ClientError:
            raise UpdateFailed("Could not reach Lieferando") from None
