"""Read-only client for the regional Just Eat Takeaway consumer API."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
import asyncio
from typing import TYPE_CHECKING

from .const import DEFAULT_COUNTRY, get_market
from .models import OrderSnapshot

if TYPE_CHECKING:
    from aiohttp import ClientSession


class LieferandoError(Exception):
    """Base API error with no credentials or personal information attached."""


class AuthenticationError(LieferandoError):
    """The API did not accept the account access token."""


class RateLimitedError(LieferandoError):
    """The API has throttled this client."""

    def __init__(self, retry_after: timedelta | None = None) -> None:
        super().__init__("Lieferando API rate limit reached")
        self.retry_after = retry_after


def retry_after(value: str | None) -> timedelta | None:
    """Interpret a Retry-After value without logging its contents."""
    if not value:
        return None
    if value.isascii() and value.isdigit() and len(value) < 10:
        return timedelta(seconds=int(value))
    try:
        when = parsedate_to_datetime(value)
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        return max(when - datetime.now(UTC), timedelta())
    except (ValueError, TypeError, OverflowError):
        return None


class LieferandoClient:
    """Fetch an order snapshot using an existing account access token."""

    def __init__(self, session: ClientSession, country: str = DEFAULT_COUNTRY) -> None:
        self._session = session
        self._market = get_market(country)

    async def async_fetch_orders(self, access_token: str) -> OrderSnapshot:
        """Read the most recent order collection without following arbitrary redirects."""
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
            "Accept-Version": "2019-05",
            "X-Jet-Application": "OneWeb",
            "Origin": self._market.origin,
            "Referer": f"{self._market.origin}/",
        }
        try:
            async with asyncio.timeout(20):
                async with self._session.get(
                    self._market.orders_url,
                    params={"ratingsOutOfFive": "true"},
                    headers=headers,
                    allow_redirects=False,
                ) as response:
                    if response.status == 401:
                        raise AuthenticationError("Lieferando account authorization failed")
                    if response.status == 429:
                        raise RateLimitedError(retry_after(response.headers.get("Retry-After")))
                    if response.status != 200:
                        raise LieferandoError(f"Lieferando API returned HTTP {response.status}")
                    try:
                        payload = await response.json()
                        return OrderSnapshot.from_api(payload)
                    except ValueError:
                        raise LieferandoError("Unexpected Lieferando order response") from None
        except TimeoutError:
            raise LieferandoError("Lieferando request timed out") from None
