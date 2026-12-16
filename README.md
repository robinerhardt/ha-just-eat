# Lieferando for Home Assistant

Unofficial, read-only order tracking for Lieferando in Germany. Experimental first version. No affiliation with Lieferando or Just Eat Takeaway.

## Features

- Current order status, restaurant, estimated arrival and minutes remaining
- Active order and delay binary sensors, active order count
- Automatic OAuth token renewal and reauthentication if credentials expire
- Native Home Assistant configuration flow and German/English entity names
- Cloud polling every five minutes when idle and every 30 seconds during an active order
- No separate container or Home Assistant access token required

## Install (custom integration)

1. In Home Assistant's Marketplace or HACS, add `https://github.com/robinerhardt/ha-lieferando` as a custom integration repository and install Lieferando. Alternatively, copy `custom_components/lieferando` to your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.
3. Go to Settings → Devices & services → Add integration → Lieferando.
4. Enter a refresh token from your own Lieferando session (see below).

## One-time login

Lieferando uses an interactive email-code login with a CAPTCHA. This project uses the normal browser login without trying to bypass those checks. For this initial version, a one-time manual refresh token is required:

1. Open Lieferando.de in Chrome. Open DevTools → Network and enable **Preserve log**.
2. Sign in normally with your own email address. Complete all challenges on Lieferando itself.
3. Find the successful `POST https://auth.lieferando.de/connect/token` request and look at the Response tab. Copy only the `refresh_token` value directly into the Home Assistant form. Do not copy it into chat, GitHub, a HAR upload, logs, or public screenshots.
4. Save the integration. A successful authorization should establish the account connection and automatically persist subsequent rotated refresh tokens.

The refresh token is a sensitive account credential. Home Assistant stores it in its configuration entries, including backups; restrict access accordingly. The integration does not need your email, password, login code or cookies. Logging out of or modifying the originating browser session may invalidate the token; if it does, repeat the normal login and reauthenticate in Home Assistant.

## Entities

| Entity | Purpose |
| --- | --- |
| Order status | Provider status for the current active order; `idle` otherwise |
| Restaurant | Current active order's restaurant |
| Estimated arrival | Timestamp supplied by Lieferando, if available |
| Minutes remaining | Rounded-up minutes until that timestamp |
| Active orders | Number of active orders in the returned collection |
| Order active | At least one active order |
| Order delayed | At least one active order marked delayed |

For multiple active orders, the status, restaurant and ETA represent the one with the earliest known ETA. Completed orders are not exposed; after an active delivery disappears from the returned list the integration switches to idle. Status values reflect the provider's raw status names and can be used in automations. Use the actual entity IDs found in your installation.

## Development status

The German consumer order endpoint and browser login were observed returning HTTP 200. The OAuth discovery document advertises refresh-token support, but token renewal outside the browser and the end-to-end Home Assistant setup still need live validation. No active order was available during API discovery, so live ETA and status transitions remain unverified. Only the recent order collection is currently read; pagination and courier GPS tracking are not implemented. See [API research](docs/api-research.md).

Run dependency-free models and API tests with `python -m unittest discover -s tests -v`. The integration itself requires Home Assistant.
