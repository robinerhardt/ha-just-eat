"""Synthetic, privacy-safe fixtures matching the observed response schema."""

from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys
import unittest

# Import without requiring Home Assistant on the development machine.
path = Path(__file__).parents[1] / "custom_components" / "just_eat" / "models.py"
spec = importlib.util.spec_from_file_location("just_eat_models", path)
models = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = models
spec.loader.exec_module(models)
OrderSnapshot = models.OrderSnapshot
InvalidOrderResponse = models.InvalidOrderResponse


def order(order_id="example-1", active=True, due="2026-12-16T18:00:00Z"):
    return {
        "id": order_id,
        "information": {"createdAt": "2026-12-16T17:00:00Z"},
        "restaurant": {"displayName": "Example restaurant"},
        "status": {
            "isActive": active,
            "value": "Accepted" if active else "Completed",
            "currentDueDate": due,
            "isDelayed": False,
        },
    }


class OrderSnapshotTests(unittest.TestCase):
    def test_completed_history_is_ignored(self):
        snapshot = OrderSnapshot.from_api({"orders": [order(active=False)]})
        self.assertEqual(snapshot.active_orders, ())
        self.assertIsNone(snapshot.primary_order)

    def test_incomplete_inactive_history_does_not_break_active_orders(self):
        snapshot = OrderSnapshot.from_api({"orders": [
            {"status": {"isActive": False}}, order("active"),
        ]})
        self.assertEqual(len(snapshot.active_orders), 1)
        self.assertEqual(snapshot.primary_order.id, "active")

    def test_missing_activity_flag_is_not_silently_ignored(self):
        with self.assertRaises(InvalidOrderResponse):
            OrderSnapshot.from_api({"orders": [{"id": "example"}]})

    def test_active_order(self):
        result = OrderSnapshot.from_api({"orders": [order()]}).primary_order
        self.assertEqual(result.status, "Accepted")
        self.assertEqual(result.restaurant, "Example restaurant")
        self.assertEqual(result.estimated_arrival, datetime(2026, 12, 16, 18, tzinfo=UTC))

    def test_empty_collection(self):
        self.assertIsNone(OrderSnapshot.from_api({"orders": []}).primary_order)

    def test_missing_eta(self):
        result = OrderSnapshot.from_api({"orders": [order(due=None)]}).primary_order
        self.assertIsNone(result.estimated_arrival)

    def test_multiple_active_orders(self):
        snapshot = OrderSnapshot.from_api({"orders": [order("a", due=None), order("b"), order("c", due="2026-12-16T17:45:00Z")]})
        self.assertEqual(len(snapshot.active_orders), 3)
        self.assertEqual(snapshot.primary_order.id, "c")

    def test_invalid_response_not_treated_as_idle(self):
        for response in ({}, {"orders": None}, {"orders": [{}]}):
            with self.subTest(response=response), self.assertRaises(InvalidOrderResponse):
                OrderSnapshot.from_api(response)

    def test_ignores_personal_details(self):
        record = order()
        record["consumer"] = {"email": "synthetic@example.invalid"}
        parsed = OrderSnapshot.from_api({"orders": [record]}).primary_order
        self.assertNotIn("email", repr(parsed))


if __name__ == "__main__":
    unittest.main()
