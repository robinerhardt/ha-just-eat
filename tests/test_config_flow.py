"""Test regional setup and reauthentication against synthetic OAuth responses."""

import importlib
import json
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

    async def test_setup_and_reauth_show_the_token_guide_link(self):
        flow = self.make_flow()
        guide_url = "https://github.com/robinerhardt/ha-just-eat#connect-your-account"
        setup = await flow.async_step_user()
        self.assertEqual(setup["description_placeholders"]["guide_url"], guide_url)
        flow.entry = types.SimpleNamespace(data={"country": "nl"})
        reauth = await flow.async_step_reauth_confirm()
        self.assertEqual(reauth["description_placeholders"], {
            "guide_url": guide_url, "website": "https://www.thuisbezorgd.nl",
        })

    async def test_paste_token_response_extracts_only_refresh_token(self):
        flow = self.make_flow(new_token())
        pasted = json.dumps({"access_token": "pasted-access", "refresh_token": "fake-refresh",
                             "id_token": "pasted-id", "expires_in": 3600}, indent=2)
        result = await flow.async_step_user({"country": "de", "refresh_token": pasted})
        self.assertEqual(flow.hass.session.requests, [("POST", "fake-refresh")])
        self.assertEqual(result["data"]["refresh_token"], "new-refresh")
        self.assertEqual(result["data"]["access_token"], "new-access")
        self.assertNotIn("id_token", result["data"])
        self.assertNotIn("pasted-access", str(result))

    async def test_raw_token_with_outer_whitespace_is_still_supported(self):
        flow = self.make_flow(new_token())
        await flow.async_step_user({"country": "de", "refresh_token": "  fake-refresh \n"})
        self.assertEqual(flow.hass.session.requests, [("POST", "fake-refresh")])

    async def test_quoted_token_copied_from_response_is_supported(self):
        flow = self.make_flow(new_token())
        await flow.async_step_user({"country": "de", "refresh_token": '"fake-refresh"'})
        self.assertEqual(flow.hass.session.requests, [("POST", "fake-refresh")])

    async def test_reauth_accepts_token_response(self):
        flow = self.make_flow(new_token())
        flow.entry = types.SimpleNamespace(data={"country": "nl"})
        await flow.async_step_reauth_confirm({"refresh_token": '{"refresh_token":"fake-refresh"}'})
        self.assertEqual(flow.hass.session.requests, [("POST", "fake-refresh")])
        self.assertEqual(flow.entry.data["refresh_token"], "new-refresh")
        self.assertEqual(flow.entry.data["country"], "nl")

    async def test_invalid_paste_is_rejected_without_network_request(self):
        for pasted in ("", "{}", '{"access_token":"fake-access"}', '{"refresh_token":null}',
                       '{"refresh_token":123}', '{"refresh_token":""}', '{"refresh_token":',
                       '["fake-refresh"]', 'Cookie: session=fake; other=fake',
                       '{"refresh_token":"fake token"}', 'a' * 65537):
            with self.subTest(pasted=pasted[:80]):
                flow = self.make_flow()
                result = await flow.async_step_user({"country": "de", "refresh_token": pasted})
                self.assertEqual(result["errors"].get("refresh_token"), "invalid_token_format")
                self.assertEqual(flow.hass.session.requests, [])
