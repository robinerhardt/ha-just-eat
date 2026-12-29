"""OAuth token refresh for an already authenticated regional account."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
import time
from typing import Any, TYPE_CHECKING

from .api import AuthenticationError, JustEatError, RateLimitedError, retry_after
from .const import DEFAULT_COUNTRY, get_market

if TYPE_CHECKING:
    from aiohttp import ClientSession

CLIENT_ID = "consumer_web_je"
TOKEN_REFRESH_MARGIN = 120


def parse_refresh_token(value: str) -> str:
    """Accept a raw token or the JSON response explicitly pasted by the user.

    Never persist or send the pasted response itself, which can contain other
    credentials. Do not try to discover browser cookies or sessions.
    """
    if len(value) > 65536:
        raise ValueError("Invalid refresh token input")
    token = value.strip()
    if token.startswith(("{", '"')):
        try:
            response = json.loads(token)
        except (ValueError, RecursionError):
            raise ValueError("Invalid token response") from None
        token = response.get("refresh_token") if isinstance(response, dict) else response
        if not isinstance(token, str):
            raise ValueError("Missing refresh token")
        token = token.strip()
    if not token or any(
        not 33 <= ord(char) <= 126 or char in '"{}[];' for char in token
    ):
        raise ValueError("Invalid refresh token input")
    return token


@dataclass(frozen=True, slots=True)
class Tokens:
    """Account credentials, deliberately omitted from repr and logs."""

    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_at: float

    @classmethod
    def from_response(cls, data: Any, previous_refresh_token: str) -> Tokens:
        """Handle both rotated refresh tokens and unchanged refresh tokens."""
        if not isinstance(data, dict):
            raise JustEatError("Invalid token endpoint response")
        access = data.get("access_token")
        refresh = data.get("refresh_token", previous_refresh_token)
        expiry = data.get("expires_in")
        if (
            not isinstance(access, str) or not access
            or not isinstance(refresh, str) or not refresh
            or type(expiry) is not int or expiry <= 0
            or str(data.get("token_type", "")).lower() != "bearer"
        ):
            raise JustEatError("Invalid token endpoint response")
        return cls(access, refresh, time.time() + expiry)

    @property
    def expiring(self) -> bool:
        return self.expires_at <= time.time() + TOKEN_REFRESH_MARGIN


async def async_refresh_tokens(
    session: ClientSession, refresh_token: str, country: str = DEFAULT_COUNTRY
) -> Tokens:
    """Exchange a refresh token using the provider's advertised OAuth endpoint."""
    market = get_market(country)
    form = {
        "grant_type": "refresh_token",
        "client_id": CLIENT_ID,
        "refresh_token": refresh_token,
    }
    headers = {
        "Accept": "application/json",
        "Origin": market.origin,
        "Referer": f"{market.origin}/",
    }
    try:
        async with asyncio.timeout(20):
            async with session.post(market.token_url, data=form, headers=headers, allow_redirects=False) as response:
                if response.status == 429:
                    raise RateLimitedError(retry_after(response.headers.get("Retry-After")))
                if response.status not in (200, 400, 401):
                    raise JustEatError(f"Token endpoint returned HTTP {response.status}")
                try:
                    data = await response.json(content_type=None)
                except ValueError:
                    raise JustEatError("Invalid token endpoint response") from None
                if response.status != 200:
                    if isinstance(data, dict) and data.get("error") in {"invalid_grant", "invalid_token"}:
                        raise AuthenticationError("Refresh token is no longer valid")
                    raise JustEatError(f"Token exchange failed (HTTP {response.status})")
                return Tokens.from_response(data, refresh_token)
    except TimeoutError:
        raise JustEatError("Token request timed out") from None
