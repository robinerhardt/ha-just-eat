"""Regression tests for the coordinator's token lifecycle.

Use synthetic HTTP responses and an in-memory Home Assistant config entry;
no Home Assistant installation, real account or credentials are required.
"""

from datetime import timedelta
import importlib
from pathlib import Path
import sys
import time
import types
import unittest
from unittest.mock import patch

from test_api import Response
from test_models import order


class ConfigEntryAuthFailed(Exception):
    pass


class UpdateFailed(Exception):
    pass


class ClientError(Exception):
    pass


class DataUpdateCoordinator:
    def __init__(self, hass, logger, *, config_entry, name, update_interval):
        self.hass = hass
        self.update_interval = update_interval

    @classmethod
    def __class_getitem__(cls, item):
        return cls


def module(name, **attributes):
    result = types.ModuleType(name)
    result.__dict__.update(attributes)
    return result


# Stub only the Home Assistant and aiohttp framework interfaces. The
# coordinator, OAuth implementation and API client are all real code.
package = module(
    "_just_eat_coordinator",
    __path__=[str(Path(__file__).parents[1] / "custom_components" / "just_eat")],
)
with patch.dict(sys.modules, {
    package.__name__: package,
    "aiohttp": module("aiohttp", ClientError=ClientError, ClientSession=object),
    "homeassistant": module("homeassistant"),
    "homeassistant.config_entries": module("homeassistant.config_entries", ConfigEntry=object),
    "homeassistant.core": module("homeassistant.core", HomeAssistant=object),
    "homeassistant.exceptions": module("homeassistant.exceptions", ConfigEntryAuthFailed=ConfigEntryAuthFailed),
    "homeassistant.helpers": module("homeassistant.helpers"),
    "homeassistant.helpers.update_coordinator": module(
        "homeassistant.helpers.update_coordinator",
        DataUpdateCoordinator=DataUpdateCoordinator,
        UpdateFailed=UpdateFailed,
    ),
}):
    coordinator = importlib.import_module("_just_eat_coordinator.coordinator")


class ScriptedSession:
    """Return queued HTTP responses in the order that requests arrive."""

    def __init__(self, *responses):
        self.responses = iter(responses)
        self.requests = []
        self.urls = []

    def get(self, url, **kwargs):
        self.urls.append(url)
        self.requests.append(("GET", kwargs["headers"]["Authorization"]))
        return next(self.responses)

    def post(self, url, **kwargs):
        self.urls.append(url)
        self.requests.append(("POST", kwargs["data"]["refresh_token"]))
        return next(self.responses)


class Entries:
    def async_update_entry(self, entry, *, data):
        entry.data = dict(data)


def expired_entry():
    return types.SimpleNamespace(data={
        "access_token": "old-access",
        "refresh_token": "old-refresh",
        "expires_at": time.time() - 86400,
    })


def new_token(access="new-access", refresh="new-refresh"):
    return Response(200, {
        "access_token": access,
        "refresh_token": refresh,
        "expires_in": 3600,
        "token_type": "Bearer",
    })


class CoordinatorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.hass = types.SimpleNamespace(config_entries=Entries())

    async def test_restart_after_long_outage_refreshes_and_persists_rotation(self):
        entry = expired_entry()
        session = ScriptedSession(new_token(), Response(200, {"orders": []}))
        first = coordinator.JustEatCoordinator(self.hass, entry, session)
        snapshot = await first._async_update_data()

        self.assertEqual(snapshot.active_orders, ())
        self.assertEqual(session.requests, [
            ("POST", "old-refresh"), ("GET", "Bearer new-access"),
        ])
        self.assertEqual(session.urls, [
            "https://auth.lieferando.de/connect/token",
            "https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders/de",
        ])
        self.assertEqual(entry.data["refresh_token"], "new-refresh")
        self.assertEqual(entry.data["access_token"], "new-access")
        self.assertGreater(entry.data["expires_at"], time.time() + 3500)

        # Simulate another restart after the renewed access token expires.
        entry.data["expires_at"] = time.time() - 1
        second_session = ScriptedSession(
            new_token("next-access", "next-refresh"),
            Response(200, {"orders": []}),
        )
        second = coordinator.JustEatCoordinator(self.hass, entry, second_session)
        await second._async_update_data()
        self.assertEqual(second_session.requests, [
            ("POST", "new-refresh"), ("GET", "Bearer next-access"),
        ])
        self.assertEqual(entry.data["refresh_token"], "next-refresh")

    async def test_country_survives_refresh_and_restart(self):
        entry = expired_entry()
        entry.data["country"] = "nl"
        session = ScriptedSession(new_token(), Response(200, {"orders": []}))
        await coordinator.JustEatCoordinator(self.hass, entry, session)._async_update_data()

        self.assertEqual(entry.data["country"], "nl")
        self.assertEqual(entry.data["refresh_token"], "new-refresh")
        self.assertEqual(session.urls, [
            "https://auth.thuisbezorgd.nl/connect/token",
            "https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders/nl",
        ])

        second = ScriptedSession(Response(200, {"orders": []}))
        await coordinator.JustEatCoordinator(self.hass, entry, second)._async_update_data()
        self.assertEqual(second.urls, [
            "https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders/nl",
        ])

    async def test_provider_rejects_access_token_before_expiry(self):
        entry = expired_entry()
        entry.data["expires_at"] = time.time() + 3600
        session = ScriptedSession(
            Response(401, {}), new_token(), Response(200, {"orders": []}),
        )
        instance = coordinator.JustEatCoordinator(self.hass, entry, session)
        await instance._async_update_data()
        self.assertEqual(session.requests, [
            ("GET", "Bearer old-access"), ("POST", "old-refresh"),
            ("GET", "Bearer new-access"),
        ])
        self.assertEqual(entry.data["refresh_token"], "new-refresh")

    async def test_revoked_refresh_token_requires_reauthentication(self):
        entry = expired_entry()
        session = ScriptedSession(Response(400, {"error": "invalid_grant"}))
        instance = coordinator.JustEatCoordinator(self.hass, entry, session)
        with self.assertRaises(ConfigEntryAuthFailed):
            await instance._async_update_data()
        self.assertEqual(entry.data["refresh_token"], "old-refresh")

    async def test_temporary_token_endpoint_failure_does_not_require_reauthentication(self):
        entry = expired_entry()
        session = ScriptedSession(
            Response(503, {}), new_token(), Response(200, {"orders": []}),
        )
        instance = coordinator.JustEatCoordinator(self.hass, entry, session)
        with self.assertRaises(UpdateFailed):
            await instance._async_update_data()
        self.assertEqual(entry.data["refresh_token"], "old-refresh")
        snapshot = await instance._async_update_data()
        self.assertEqual(snapshot.active_orders, ())
        self.assertEqual(entry.data["refresh_token"], "new-refresh")
        self.assertEqual(instance.update_interval, timedelta(minutes=5))

    async def test_polling_speeds_up_during_active_orders_and_slows_when_idle(self):
        entry = expired_entry()
        entry.data["expires_at"] = time.time() + 3600
        session = ScriptedSession(
            Response(200, {"orders": [order()]}), Response(200, {"orders": []}),
        )
        instance = coordinator.JustEatCoordinator(self.hass, entry, session)
        self.assertEqual(len((await instance._async_update_data()).active_orders), 1)
        self.assertEqual(instance.update_interval, timedelta(seconds=30))
        self.assertEqual((await instance._async_update_data()).active_orders, ())
        self.assertEqual(instance.update_interval, timedelta(minutes=5))

    async def test_rate_limit_blocks_early_requests_and_recovers(self):
        entry = expired_entry()
        entry.data["expires_at"] = time.time() + 3600
        session = ScriptedSession(
            Response(429, {}, {"Retry-After": "120"}), Response(200, {"orders": [order()]}),
        )
        instance = coordinator.JustEatCoordinator(self.hass, entry, session)
        clock = [100.0]
        with patch.object(coordinator, "time", types.SimpleNamespace(monotonic=lambda: clock[0])):
            with self.assertRaises(UpdateFailed):
                await instance._async_update_data()
            self.assertEqual(instance.update_interval, timedelta(seconds=120))
            clock[0] = 219.0
            with self.assertRaises(UpdateFailed):
                await instance._async_update_data()
            self.assertEqual(len(session.requests), 1)
            clock[0] = 220.0
            self.assertEqual(len((await instance._async_update_data()).active_orders), 1)
            self.assertEqual(instance.update_interval, timedelta(seconds=30))

    async def test_refresh_rotation_survives_failed_order_request(self):
        entry = expired_entry()
        session = ScriptedSession(new_token(), Response(503, {}), Response(200, {"orders": []}))
        instance = coordinator.JustEatCoordinator(self.hass, entry, session)
        with self.assertRaises(UpdateFailed):
            await instance._async_update_data()
        self.assertEqual(entry.data["refresh_token"], "new-refresh")
        self.assertEqual(entry.data["access_token"], "new-access")
        await instance._async_update_data()
        self.assertEqual(session.requests, [
            ("POST", "old-refresh"), ("GET", "Bearer new-access"), ("GET", "Bearer new-access"),
        ])


if __name__ == "__main__":
    unittest.main()
