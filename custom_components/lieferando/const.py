"""Constants and allowlisted regional endpoints for Just Eat / Lieferando."""

from dataclasses import dataclass
from datetime import timedelta

DOMAIN = "lieferando"
CONF_ACCESS_TOKEN = "access_token"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_EXPIRES_AT = "expires_at"
IDLE_INTERVAL = timedelta(minutes=5)
ACTIVE_INTERVAL = timedelta(seconds=30)


CONF_COUNTRY = "country"
DEFAULT_COUNTRY = "de"
ORDERS_BASE_URL = "https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders"


@dataclass(frozen=True, slots=True)
class Market:
    country: str
    brand: str
    label: str
    origin: str
    token_url: str

    @property
    def orders_url(self) -> str:
        return f"{ORDERS_BASE_URL}/{self.country}"


# Germany has been tested with a real account. Austria and the Netherlands
# share its OAuth issuer, but their order endpoints still need live testing.
MARKETS = {
    "de": Market("de", "Lieferando", "Deutschland · Lieferando",
                 "https://www.lieferando.de", "https://auth.lieferando.de/connect/token"),
    "at": Market("at", "Lieferando", "Österreich · Lieferando (Beta)",
                 "https://www.lieferando.at", "https://auth.lieferando.at/connect/token"),
    "nl": Market("nl", "Thuisbezorgd", "Nederland · Thuisbezorgd (Beta)",
                 "https://www.thuisbezorgd.nl", "https://auth.thuisbezorgd.nl/connect/token"),
}


def get_market(country: str) -> Market:
    """Reject unsupported markets before sending credentials to any endpoint."""
    try:
        return MARKETS[country]
    except (KeyError, TypeError):
        raise ValueError("Unsupported country") from None
