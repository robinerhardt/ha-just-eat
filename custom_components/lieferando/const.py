"""Constants for the Lieferando integration."""

from datetime import timedelta

DOMAIN = "lieferando"
CONF_ACCESS_TOKEN = "access_token"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_EXPIRES_AT = "expires_at"
IDLE_INTERVAL = timedelta(minutes=5)
ACTIVE_INTERVAL = timedelta(seconds=30)
