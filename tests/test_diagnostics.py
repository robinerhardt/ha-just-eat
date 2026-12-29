"""Ensure public diagnostics contain only allowlisted technical metadata."""

from datetime import timedelta
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

from test_coordinator import module
from test_models import OrderSnapshot, order


package = module(
    "_just_eat_diagnostics",
    __path__=[str(Path(__file__).parents[1] / "custom_components" / "just_eat")],
    JustEatConfigEntry=object,
)
with patch.dict(sys.modules, {
    package.__name__: package,
    "homeassistant": module("homeassistant"),
    "homeassistant.core": module("homeassistant.core", HomeAssistant=object),
}):
    diagnostics = importlib.import_module(package.__name__ + ".diagnostics")


class DiagnosticsTests(unittest.IsolatedAsyncioTestCase):
    async def test_report_contains_no_credentials_or_order_details(self):
        raw = order("secret-order-id")
        raw["restaurant"]["displayName"] = "secret-restaurant"
        raw["status"]["value"] = "secret-status"
        raw["status"].pop("isDelayed")
        entry = types.SimpleNamespace(
            data={"country": "de", "access_token": "secret-access", "refresh_token": "secret-refresh",
                  "future_sensitive_field": "secret-future"},
            runtime_data=types.SimpleNamespace(
                data=OrderSnapshot.from_api({"orders": [raw]}),
                last_update_success=True, update_interval=timedelta(seconds=30),
            ),
        )
        report = await diagnostics.async_get_config_entry_diagnostics(None, entry)
        self.assertEqual(report, {
            "country": "de", "last_update_success": True, "poll_interval_seconds": 30,
            "active_order_count": 1,
            "available_fields": {"status": 1, "restaurant": 1, "placed_at": 1, "estimated_arrival": 1, "delayed": 0},
        })
        self.assertNotIn("secret", json.dumps(report))
        self.assertNotIn("2026-12-16", json.dumps(report))

    async def test_unloaded_entry_has_no_snapshot(self):
        entry = types.SimpleNamespace(data={"country": "nl", "refresh_token": "secret-refresh"})
        report = await diagnostics.async_get_config_entry_diagnostics(None, entry)
        self.assertEqual(report, {
            "country": "nl", "last_update_success": None, "poll_interval_seconds": None,
            "active_order_count": None, "available_fields": None,
        })

    async def test_unknown_country_and_failed_initial_update_are_safe(self):
        entry = types.SimpleNamespace(
            data={"country": "secret-country"},
            runtime_data=types.SimpleNamespace(data=None, last_update_success=False, update_interval=timedelta(minutes=5)),
        )
        report = await diagnostics.async_get_config_entry_diagnostics(None, entry)
        self.assertEqual(report["country"], "unsupported")
        self.assertFalse(report["last_update_success"])
        self.assertIsNone(report["active_order_count"])
        self.assertNotIn("secret", json.dumps(report))
