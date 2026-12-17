<!-- ha-marketplace:exclude-start -->

<p align="center"><img src="custom_components/just_eat/brand/logo.png" alt="Order tracking for Home Assistant" width="300"></p>

<!-- ha-marketplace:exclude-end -->

# Just Eat for Home Assistant

[![Tests](https://github.com/robinerhardt/ha-just-eat/actions/workflows/tests.yml/badge.svg)](https://github.com/robinerhardt/ha-just-eat/actions/workflows/tests.yml)
[![Home Assistant 2026.11+](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-18BCF2?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Hassfest](https://github.com/robinerhardt/ha-just-eat/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/robinerhardt/ha-just-eat/actions/workflows/hassfest.yaml)
[![HACS](https://github.com/robinerhardt/ha-just-eat/actions/workflows/hacs.yaml/badge.svg)](https://github.com/robinerhardt/ha-just-eat/actions/workflows/hacs.yaml)
[![Release](https://img.shields.io/github/v/release/robinerhardt/ha-just-eat)](https://github.com/robinerhardt/ha-just-eat/releases/latest)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

Track your Just Eat Takeaway orders, including Lieferando and Thuisbezorgd, directly in Home Assistant. See order status, delivery estimates and delays, and use them in your automations.

<!-- ha-marketplace:exclude-start -->

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=robinerhardt&repository=ha-just-eat&category=integration)
[![Set up integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=just_eat)

<!-- ha-marketplace:exclude-end -->

- Native Home Assistant integration with English, German and Dutch entity names
- Automatic token refresh and reauthentication when required
- Updates every 5 minutes when idle and every 30 seconds during an active order
- No additional server or container required

<!-- ha-marketplace:exclude-start -->

## Installation

1. Open the **Marketplace** button above, or add `robinerhardt/ha-just-eat` as an integration under **Settings → Marketplace → Custom repositories**.
2. Install **Just Eat** and restart Home Assistant if prompted.
3. Use **Set up integration** above, choose your country and enter your refresh token.

<details>
<summary>Manual installation</summary>

Copy `custom_components/just_eat` to your Home Assistant `config/custom_components/` directory, restart Home Assistant and add the integration.

</details>

<!-- ha-marketplace:exclude-end -->

## Countries

| Country | Brand | Support |
| --- | --- | --- |
| 🇩🇪 Germany | [Lieferando](https://www.lieferando.de/) | Tested with a real account |
| 🇦🇹 Austria | [Lieferando](https://www.lieferando.at/) | Experimental |
| 🇳🇱 Netherlands | [Thuisbezorgd](https://www.thuisbezorgd.nl/) | Experimental |

The Austrian and Dutch OAuth discovery endpoints share the German issuer. Their actual token exchange and order response still need testing with local accounts. Other Just Eat markets are not yet supported. Help us test by [reporting feedback](https://github.com/robinerhardt/ha-just-eat/issues), without including personal data or credentials.

Only one account can be configured at a time. The integration uses the Home Assistant domain `just_eat`.

## Authentication

The German Lieferando website uses email-code authentication and CAPTCHA. Obtain a refresh token from a normal browser login on the website for your country.

1. Open your country's website from the table above in Chrome.
2. Open DevTools → **Network**, enable **Preserve log** and sign in normally.
3. Find the successful POST request to `/connect/token` on your country's authentication host (e.g. `auth.lieferando.de`, `auth.lieferando.at` or `auth.thuisbezorgd.nl`).
4. In the **Response** tab, copy the `refresh_token` value directly into Home Assistant.

Home Assistant automatically renews the access token and saves any rotated refresh token. You do not need to keep your browser open. Restarting Home Assistant or being offline for more than an hour does not normally require another login. If the provider revokes or expires the refresh token, Home Assistant will ask you to authenticate again.

> [!IMPORTANT]
> Keep the refresh token private. Never share it in issues, screenshots, HAR files or chat. Home Assistant stores it in its configuration entries and backups. Signing out of the original browser session may invalidate it.

## Entities

| Entity | Description |
| --- | --- |
| Order active | Whether an order is active |
| Active orders | Number of active orders |
| Order status | Current provider status or `idle` |
| Restaurant | Restaurant of the active order |
| Estimated arrival | Expected delivery time |
| Minutes remaining | Minutes until estimated arrival |
| Order delayed | Whether an active order is delayed |

For multiple active orders, restaurant, status and ETA refer to the order with the earliest known ETA.

## Status

**Requires Home Assistant 2026.11 or newer.** Experimental, unofficial and read-only. Setup and the initial order request have been verified on a real German Home Assistant installation; Austria and the Netherlands are experimental. Live delivery transitions and long-term refresh token validity still need testing. Courier GPS tracking and pagination are not implemented.

[Report an issue](https://github.com/robinerhardt/ha-just-eat/issues) · [API research](docs/api-research.md)

## License and service terms

The integration code and original neutral artwork are licensed under the [Apache License 2.0](LICENSE).
See [attribution and license notices](custom_components/just_eat/NOTICE). This is
an independent, unofficial integration, not affiliated with or endorsed by Just
Eat Takeaway.com or Home Assistant. Service names identify the supported services;
their trademarks remain with their respective owners.

This integration uses an unofficial consumer API, not an authorized public API
integration. The software license does not confer access rights to the service.
Use only your own authorized account, review the applicable service terms
([Germany](https://www.lieferando.de/terms-and-conditions),
[Austria](https://www.lieferando.at/terms-and-conditions),
[Netherlands](https://www.thuisbezorgd.nl/terms-and-conditions)),
and stop using the integration if your access is disallowed. Provider permission
for automated access has not been independently established.
