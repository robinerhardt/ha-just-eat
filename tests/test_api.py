"""Exercise the request contract and credential rotation with synthetic tokens."""

from datetime import timedelta
import importlib
from pathlib import Path
import sys
import types
import unittest

# Isolate the protocol modules without importing Home Assistant's entry point.
package = types.ModuleType("_lieferando_protocol")
package.__path__ = [str(Path(__file__).parents[1] / "custom_components" / "lieferando")]
sys.modules[package.__name__] = package
api = importlib.import_module("_lieferando_protocol.api")
auth = importlib.import_module("_lieferando_protocol.auth")


class Response:
    def __init__(self, status, payload, headers=None):
        self.status = status
        self.payload = payload
        self.headers = headers or {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def json(self, **kwargs):
        return self.payload


class Session:
    def __init__(self, response):
        self.response = response
        self.requests = []

    def get(self, url, **kwargs):
        self.requests.append(("GET", url, kwargs))
        return self.response

    def post(self, url, **kwargs):
        self.requests.append(("POST", url, kwargs))
        return self.response


class OrdersTests(unittest.IsolatedAsyncioTestCase):
    async def test_observed_request_contract(self):
        session = Session(Response(200, {"orders": []}))
        result = await api.LieferandoClient(session).async_fetch_orders("fake-access")
        method, url, kwargs = session.requests[0]
        self.assertEqual(method, "GET")
        self.assertEqual(url, "https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders/de")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer fake-access")
        self.assertEqual(kwargs["headers"]["Accept-Version"], "2019-05")
        self.assertEqual(kwargs["headers"]["X-Jet-Application"], "OneWeb")
        self.assertFalse(kwargs["allow_redirects"])
        self.assertEqual(result.active_orders, ())

    async def test_market_order_requests_use_local_country_and_origin(self):
        for country, origin in [
            ("at", "https://www.lieferando.at"),
            ("nl", "https://www.thuisbezorgd.nl"),
        ]:
            with self.subTest(country=country):
                session = Session(Response(200, {"orders": []}))
                result = await api.LieferandoClient(session, country=country).async_fetch_orders("fake-access")
                method, url, kwargs = session.requests[0]
                self.assertEqual(method, "GET")
                self.assertEqual(url, f"https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders/{country}")
                self.assertEqual(kwargs["headers"]["Origin"], origin)
                self.assertEqual(kwargs["headers"]["Referer"], f"{origin}/")
                self.assertFalse(kwargs["allow_redirects"])
                self.assertEqual(result.active_orders, ())

    async def test_unrecognized_country_cannot_send_access_token(self):
        session = Session(Response(200, {"orders": []}))
        with self.assertRaises(ValueError):
            await api.LieferandoClient(session, country="https://example.com").async_fetch_orders("fake")
        self.assertEqual(session.requests, [])

    async def test_expired_access_token(self):
        with self.assertRaises(api.AuthenticationError):
            await api.LieferandoClient(Session(Response(401, {}))).async_fetch_orders("fake")

    async def test_forbidden_not_treated_as_expired_access_token(self):
        with self.assertRaises(api.LieferandoError) as raised:
            await api.LieferandoClient(Session(Response(403, {}))).async_fetch_orders("fake")
        self.assertNotIsInstance(raised.exception, api.AuthenticationError)

    async def test_rate_limit(self):
        session = Session(Response(429, {}, {"Retry-After": "120"}))
        with self.assertRaises(api.RateLimitedError) as raised:
            await api.LieferandoClient(session).async_fetch_orders("fake")
        self.assertEqual(raised.exception.retry_after, timedelta(seconds=120))

    async def test_invalid_response_not_treated_as_idle(self):
        with self.assertRaises(api.LieferandoError):
            await api.LieferandoClient(Session(Response(200, {}))).async_fetch_orders("fake")


class TokenTests(unittest.IsolatedAsyncioTestCase):
    async def test_refresh_rotates_without_logging_secret(self):
        session = Session(Response(200, {
            "access_token": "fake-new-access", "refresh_token": "fake-new-refresh",
            "expires_in": 3600, "token_type": "Bearer",
        }))
        tokens = await auth.async_refresh_tokens(session, "fake-old-refresh")
        method, url, kwargs = session.requests[0]
        self.assertEqual((method, url), ("POST", "https://auth.lieferando.de/connect/token"))
        self.assertEqual(kwargs["data"], {"grant_type": "refresh_token", "client_id": "consumer_web_je", "refresh_token": "fake-old-refresh"})
        self.assertFalse(kwargs["allow_redirects"])
        self.assertEqual(tokens.refresh_token, "fake-new-refresh")
        self.assertFalse(tokens.expiring)
        self.assertNotIn("fake-new", repr(tokens))

    async def test_market_refresh_uses_regional_auth_host(self):
        for country, url, origin in [
            ("at", "https://auth.lieferando.at/connect/token", "https://www.lieferando.at"),
            ("nl", "https://auth.thuisbezorgd.nl/connect/token", "https://www.thuisbezorgd.nl"),
        ]:
            with self.subTest(country=country):
                session = Session(Response(200, {"access_token": "fake", "expires_in": 3600, "token_type": "Bearer"}))
                tokens = await auth.async_refresh_tokens(session, "fake-refresh", country=country)
                method, actual_url, kwargs = session.requests[0]
                self.assertEqual((method, actual_url), ("POST", url))
                self.assertEqual(kwargs["headers"]["Origin"], origin)
                self.assertEqual(kwargs["headers"]["Referer"], f"{origin}/")
                self.assertEqual(kwargs["data"]["refresh_token"], "fake-refresh")
                self.assertFalse(kwargs["allow_redirects"])
                self.assertEqual(tokens.access_token, "fake")

    async def test_unrecognized_country_cannot_send_refresh_token(self):
        session = Session(Response(200, {}))
        with self.assertRaises(ValueError):
            await auth.async_refresh_tokens(session, "fake-refresh", country="https://example.com")
        self.assertEqual(session.requests, [])

    async def test_unchanged_token_is_retained(self):
        session = Session(Response(200, {"access_token": "fake", "expires_in": 3600, "token_type": "Bearer"}))
        self.assertEqual((await auth.async_refresh_tokens(session, "fake-old")).refresh_token, "fake-old")

    async def test_invalid_grant_requires_reauth(self):
        session = Session(Response(400, {"error": "invalid_grant", "error_description": "sensitive detail"}))
        with self.assertRaises(api.AuthenticationError) as raised:
            await auth.async_refresh_tokens(session, "fake")
        self.assertNotIn("sensitive", str(raised.exception))

    async def test_other_token_error_is_not_an_auth_failure(self):
        session = Session(Response(400, {"error": "invalid_client"}))
        with self.assertRaises(api.LieferandoError) as raised:
            await auth.async_refresh_tokens(session, "fake")
        self.assertNotIsInstance(raised.exception, api.AuthenticationError)

    async def test_invalid_success_response(self):
        session = Session(Response(200, {"access_token": "fake", "expires_in": None, "token_type": "Bearer"}))
        with self.assertRaises(api.LieferandoError):
            await auth.async_refresh_tokens(session, "fake")


if __name__ == "__main__":
    unittest.main()
