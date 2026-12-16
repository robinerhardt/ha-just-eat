"""Test regional setup and reauthentication against synthetic OAuth responses."""

import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

from test_coordinator import ClientError, module, ScriptedSession, new_token


class ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()

    def _async_current_entries(self):
        return []

    def async_create_entry(self, *, title, data):
        return {"title": title, "data": data}

    def async_show_form(self, **kwargs):
        return kwargs

    def _get_reauth_entry(self):
        return self.entry

    def async_update_reload_and_abort(self, entry, *, data_updates):
        entry.data.update(data_updates)
        return {"type": "abort"}

    def async_abort(self, *, reason):
        return {"reason": reason}


package = module(
    "_just_eat_flow",
    __path__=[str(Path(__file__).parents[1] / "custom_components" / "just_eat")],
)
# Reuse the real protocol modules, with HA's presentation interfaces stubbed.
from test_coordinator import coordinator as real_coordinator
with patch.dict(sys.modules, {
    package.__name__: package,
    package.__name__ + ".coordinator": real_coordinator,
    "aiohttp": module("aiohttp", ClientError=ClientError),
    "homeassistant": module("homeassistant"),
    "homeassistant.config_entries": module(
        "homeassistant.config_entries", ConfigFlow=ConfigFlow, ConfigFlowResult=dict,
    ),
    "homeassistant.helpers": module("homeassistant.helpers"),
    "homeassistant.helpers.aiohttp_client": module(
        "homeassistant.helpers.aiohttp_client", async_get_clientsession=lambda hass: hass.session,
    ),
    "homeassistant.helpers.selector": module(
        "homeassistant.helpers.selector", TextSelector=lambda config: config,
        TextSelectorConfig=lambda **kwargs: kwargs, TextSelectorType=types.SimpleNamespace(PASSWORD="password"),
        SelectSelector=lambda config: config, SelectSelectorConfig=lambda **kwargs: kwargs,
        SelectSelectorMode=types.SimpleNamespace(DROPDOWN="dropdown"),
    ),
    "voluptuous": module("voluptuous", Required=lambda key, **kwargs: key, Schema=lambda schema: schema),
}):
    config_flow = importlib.import_module(package.__name__ + ".config_flow")


class ConfigFlowTests(unittest.IsolatedAsyncioTestCase):
    def make_flow(self, *responses):
        flow = config_flow.JustEatConfigFlow()
        flow.hass = types.SimpleNamespace(session=ScriptedSession(*responses))
        return flow

    async def test_selecting_a_country_configures_its_account(self):
        flow = self.make_flow(new_token())
        result = await flow.async_step_user({"country": "at", "refresh_token": "fake-refresh"})
        self.assertEqual(result["title"], "Just Eat")
        self.assertEqual(result["data"]["country"], "at")
        self.assertEqual(result["data"]["refresh_token"], "new-refresh")
        self.assertEqual(flow.hass.session.urls, ["https://auth.lieferando.at/connect/token"])

    async def test_reauth_uses_existing_country_even_if_input_includes_another(self):
        flow = self.make_flow(new_token())
        flow.entry = types.SimpleNamespace(data={"country": "nl"})
        await flow.async_step_reauth_confirm({"country": "de", "refresh_token": "fake-refresh"})
        self.assertEqual(flow.entry.data["country"], "nl")
        self.assertEqual(flow.hass.session.urls, ["https://auth.thuisbezorgd.nl/connect/token"])

    async def test_legacy_reauth_keeps_german_endpoint(self):
        flow = self.make_flow(new_token())
        flow.entry = types.SimpleNamespace(data={})
        await flow.async_step_reauth_confirm({"refresh_token": "fake-refresh"})
        self.assertEqual(flow.hass.session.urls, ["https://auth.lieferando.de/connect/token"])

    async def test_unknown_country_rejected_without_network_request(self):
        flow = self.make_flow()
        result = await flow.async_step_user({"country": "unknown", "refresh_token": "fake"})
        self.assertEqual(result["errors"].get("country"), "invalid_country")
        self.assertEqual(flow.hass.session.urls, [])
