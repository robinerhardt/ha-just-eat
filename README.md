<!-- ha-marketplace:exclude-start -->

<p align="center"><img src="custom_components/lieferando/brand/icon.png" alt="Lieferando" width="72"></p>

<!-- ha-marketplace:exclude-end -->

# Lieferando for Home Assistant

[![Tests](https://github.com/robinerhardt/ha-lieferando/actions/workflows/tests.yml/badge.svg)](https://github.com/robinerhardt/ha-lieferando/actions/workflows/tests.yml)
[![Home Assistant 2026.11+](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-18BCF2?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Hassfest](https://github.com/robinerhardt/ha-lieferando/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/robinerhardt/ha-lieferando/actions/workflows/hassfest.yaml)
[![HACS](https://github.com/robinerhardt/ha-lieferando/actions/workflows/hacs.yaml/badge.svg)](https://github.com/robinerhardt/ha-lieferando/actions/workflows/hacs.yaml)
[![Release](https://img.shields.io/github/v/release/robinerhardt/ha-lieferando)](https://github.com/robinerhardt/ha-lieferando/releases/latest)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

Track your Lieferando orders directly in Home Assistant. See order status, delivery estimates and delays, and use them in your automations.

- Native Home Assistant integration with German and English entity names
- Automatic token refresh and reauthentication when required
- Updates every 5 minutes when idle and every 30 seconds during an active order
- No additional server or container required

<!-- ha-marketplace:exclude-start -->

## Installation

[![Marketplace custom repository](https://img.shields.io/badge/Marketplace-Custom%20repository-blue)](#installation)
[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=robinerhardt&repository=ha-lieferando&category=integration)
[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=robinerhardt&repository=ha-lieferando&category=integration)

1. Add this repository as a custom integration and install **Lieferando**.
2. Restart Home Assistant if prompted.
3. Add the integration using the button below and enter your refresh token.

[![Set up integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=lieferando)

<details>
<summary>Manual installation</summary>

Copy `custom_components/lieferando` to your Home Assistant `config/custom_components/` directory, restart Home Assistant and add the integration.

</details>

<!-- ha-marketplace:exclude-end -->

## Authentication

Lieferando uses email-code authentication and CAPTCHA. For now, you need to obtain a refresh token from your own browser session once.

1. Open [lieferando.de](https://www.lieferando.de/) in Chrome.
2. Open DevTools → **Network**, enable **Preserve log** and sign in normally.
3. Find the successful POST request to `https://auth.lieferando.de/connect/token`.
4. In the **Response** tab, copy the `refresh_token` value directly into Home Assistant.

Home Assistant automatically renews the access token and saves any rotated refresh token. You do not need to keep your browser open. Restarting Home Assistant or being offline for more than an hour does not normally require another login. If Lieferando revokes or expires the refresh token, Home Assistant will ask you to authenticate again.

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

**Requires Home Assistant 2026.11 or newer.** Experimental, unofficial and read-only. Currently supports Lieferando in Germany. Setup and the initial order request have been verified on a real Home Assistant installation. Live delivery transitions and long-term refresh token validity still need testing. Courier GPS tracking and pagination are not implemented.

[Report an issue](https://github.com/robinerhardt/ha-lieferando/issues) · [API research](docs/api-research.md)

The integration's code is licensed under the [Apache License 2.0](LICENSE). Not affiliated with Lieferando or Just Eat Takeaway. Brand images are derived from the [Lieferando press kit](https://newsroom.justeattakeaway.com/de-DE/assets/227955/) and remain the property of their respective owner; they are not licensed under the project's software license.
