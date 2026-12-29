"""Exercise the entity values against synthetic order snapshots."""

from dataclasses import dataclass
from datetime import UTC, datetime
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

from test_coordinator import coordinator, module
from test_models import order


@dataclass(frozen=True, kw_only=True)
class SensorEntityDescription:
    key: str
    icon: str | None = None
    device_class: str | None = None
    native_unit_of_measurement: str | None = None
    state_class: str | None = None


class CoordinatorEntity:
    @classmethod
    def __class_getitem__(cls, item):
        return cls

    def __init__(self, coordinator):
        self.coordinator = coordinator


package = module(
    "_just_eat_entities",
    __path__=[str(Path(__file__).parents[1] / "custom_components" / "just_eat")],
    JustEatConfigEntry=object,
)
with patch.dict(sys.modules, {
    package.__name__: package,
    package.__name__ + ".coordinator": coordinator,
    "homeassistant": module("homeassistant"),
    "homeassistant.components": module("homeassistant.components"),
    "homeassistant.components.sensor": module(
        "homeassistant.components.sensor", SensorEntity=type("SensorEntity", (), {}),
        SensorEntityDescription=SensorEntityDescription,
        SensorDeviceClass=types.SimpleNamespace(TIMESTAMP="timestamp", DURATION="duration"),
        SensorStateClass=types.SimpleNamespace(MEASUREMENT="measurement"),
    ),
    "homeassistant.components.binary_sensor": module(
        "homeassistant.components.binary_sensor", BinarySensorEntity=type("BinarySensorEntity", (), {}),
    ),
    "homeassistant.const": module("homeassistant.const", UnitOfTime=types.SimpleNamespace(MINUTES="min")),
    "homeassistant.core": module("homeassistant.core", HomeAssistant=object),
    "homeassistant.helpers": module("homeassistant.helpers"),
    "homeassistant.helpers.device_registry": module(
        "homeassistant.helpers.device_registry", DeviceEntryType=types.SimpleNamespace(SERVICE="service"),
        DeviceInfo=lambda **kwargs: kwargs,
    ),
    "homeassistant.helpers.entity_platform": module("homeassistant.helpers.entity_platform", AddEntitiesCallback=object),
    "homeassistant.helpers.update_coordinator": module(
        "homeassistant.helpers.update_coordinator", CoordinatorEntity=CoordinatorEntity,
    ),
    "homeassistant.util": module(
        "homeassistant.util", dt=types.SimpleNamespace(utcnow=lambda: datetime(2026, 12, 16, 17, 30, tzinfo=UTC)),
    ),
}):
    sensor = importlib.import_module(package.__name__ + ".sensor")
    binary = importlib.import_module(package.__name__ + ".binary_sensor")


class EntityTests(unittest.TestCase):
    def make_coordinator(self, *orders):
        return types.SimpleNamespace(data=sensor.OrderSnapshot.from_api({"orders": list(orders)}))

    def test_order_placed_timestamp_and_arrival_follow_primary_order(self):
        first = order("later", due="2026-12-16T18:00:00Z")
        second = order("earlier", due="2026-12-16T17:45:00Z")
        second["information"]["createdAt"] = "2026-12-16T17:10:00Z"
        state = self.make_coordinator(first, second)
        values = {desc.key: sensor.JustEatSensor(state, "entry", desc).native_value for desc in sensor.SENSORS}
        self.assertEqual(values["placed_at"], datetime(2026, 12, 16, 17, 10, tzinfo=UTC))
        self.assertEqual(values["arrival"], datetime(2026, 12, 16, 17, 45, tzinfo=UTC))
        self.assertEqual(values["minutes_remaining"], 15)
        self.assertEqual(values["active_order_count"], 2)

    def test_idle_state_and_missing_order_time(self):
        state = self.make_coordinator()
        values = {desc.key: sensor.JustEatSensor(state, "entry", desc).native_value for desc in sensor.SENSORS}
        self.assertEqual(values["status"], "idle")
        self.assertEqual(values["active_order_count"], 0)
        self.assertIsNone(values["placed_at"])
        self.assertIsNone(values["arrival"])
        self.assertFalse(binary.ActiveOrderSensor(state, "entry").is_on)
        self.assertFalse(binary.DelayedOrderSensor(state, "entry").is_on)
        active = order()
        active["information"]["createdAt"] = "invalid"
        state = self.make_coordinator(active)
        placed = next(desc for desc in sensor.SENSORS if desc.key == "placed_at")
        self.assertIsNone(sensor.JustEatSensor(state, "entry", placed).native_value)

    def test_minutes_remaining_rounds_up_and_never_goes_negative(self):
        description = next(desc for desc in sensor.SENSORS if desc.key == "minutes_remaining")
        for due, expected in (("2026-12-16T17:30:01Z", 1), ("2026-12-16T17:29:00Z", 0), (None, None)):
            with self.subTest(due=due):
                state = self.make_coordinator(order(due=due))
                self.assertEqual(sensor.JustEatSensor(state, "entry", description).native_value, expected)

    def test_sensor_names_are_translated_and_unique_ids_are_stable(self):
        state = self.make_coordinator()
        keys = {desc.key for desc in sensor.SENSORS}
        self.assertEqual(keys, {"status", "restaurant", "arrival", "minutes_remaining", "active_order_count", "placed_at"})
        for desc in sensor.SENSORS:
            entity = sensor.JustEatSensor(state, "entry", desc)
            self.assertEqual(entity._attr_unique_id, f"entry_{desc.key}")
        base = Path(__file__).parents[1] / "custom_components" / "just_eat"
        for path in (base / "strings.json", *sorted((base / "translations").glob("*.json"))):
            translations = json.loads(path.read_text())["entity"]
            self.assertEqual(set(translations["sensor"]), keys, str(path))
            self.assertEqual(set(translations["binary_sensor"]), {"active_order", "delayed_order"}, str(path))

    def test_delay_reports_true_across_all_active_orders_and_unknown_when_missing(self):
        first = order("first")
        second = order("second")
        second["status"].pop("isDelayed")
        self.assertIsNone(binary.DelayedOrderSensor(self.make_coordinator(first, second), "entry").is_on)
        first["status"]["isDelayed"] = True
        self.assertTrue(binary.DelayedOrderSensor(self.make_coordinator(first, second), "entry").is_on)
