<!-- ha-marketplace:exclude-start -->

<p align="center"><img src="custom_components/just_eat/brand/logo.png" alt="Just Eat" width="300"></p>

# Just Eat for Home Assistant

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/robinerhardt/ha-just-eat)](https://github.com/robinerhardt/ha-just-eat/releases/latest)
[![Tests](https://github.com/robinerhardt/ha-just-eat/actions/workflows/tests.yml/badge.svg)](https://github.com/robinerhardt/ha-just-eat/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue)](LICENSE)

<!-- ha-marketplace:exclude-end -->

Track your Just Eat, Lieferando and Thuisbezorgd orders in Home Assistant. Automate notifications for order status, arrival and delays. No additional server required.

## Supported countries

| Country | Website | Support |
| --- | --- | --- |
| 🇩🇪 Germany | [Lieferando](https://www.lieferando.de/) | Tested |
| 🇦🇹 Austria | [Lieferando](https://www.lieferando.at/) | Experimental |
| 🇳🇱 Netherlands | [Thuisbezorgd](https://www.thuisbezorgd.nl/) | Experimental |

<!-- ha-marketplace:exclude-start -->

## Installation

Requires Home Assistant **2026.11.0 or newer**.

Just Eat is available in the default HACS repository list. No custom repository is required.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=robinerhardt&repository=ha-just-eat&category=integration)
[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=robinerhardt&repository=ha-just-eat&category=integration)

1. Open HACS or Marketplace using the buttons above, install **Just Eat** and restart Home Assistant if prompted.
2. Add the integration under **Settings → Devices & services → Add integration → Just Eat**.

[![Set up integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=just_eat)

<details>
<summary>Manual installation</summary>

Copy the `custom_components/just_eat` folder from the latest release to your Home Assistant `config/custom_components/` directory, then restart Home Assistant and add the integration.

</details>

<!-- ha-marketplace:exclude-end -->

## Connect your account

Connect once with a refresh token. No passwords, email codes or cookies in Home Assistant.

1. Open your country's website (see the table above) in Chrome or Edge. Open DevTools (F12 on Windows/Linux or ⌥⌘I on Mac).
2. Select **Network**, enable **Preserve log** and enter `connect/token` in the filter. Sign in normally, including any email code or CAPTCHA.
3. Find the successful POST request to `/connect/token` (HTTP 200) on your country’s auth host (`auth.lieferando.de`, `auth.lieferando.at` or `auth.thuisbezorgd.nl`). Right-click the request and choose **Copy → Copy response**. Alternatively, copy just the `refresh_token` value from its Response tab.
4. In the Just Eat integration setup, choose your country and paste the copied response into **Refresh token or JSON response**. Submit the form.

Only the refresh token is extracted from the pasted response. Home Assistant renews the access token automatically, even after restarts, and asks you to reconnect if the refresh token expires.

> [!TIP]
> If you are already signed in and no token request appears, sign out and back in **before** copying the response. Do not sign out after copying it, as this may invalidate the token.

> [!IMPORTANT]
> Paste credentials only into your own trusted Home Assistant instance. Never share them in issues, screenshots, HAR files or chat. Tokens are stored in Home Assistant configuration entries and backups. Clear your clipboard after setup.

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

Updates every 5 minutes when idle and every 30 seconds during an active order. If several orders are active, restaurant, status and ETA refer to the order with the earliest known ETA. English, German and Dutch entity names are included.

## Support

Unofficial and read-only. German account setup and order retrieval are verified; Austrian and Dutch accounts, live delivery updates and long-term token validity still need testing. Courier GPS and pagination are not supported.

[Report an issue](https://github.com/robinerhardt/ha-just-eat/issues) · [API research](docs/api-research.md)

Licensed under [Apache 2.0](LICENSE). Not affiliated with Just Eat Takeaway.com. [Just Eat](https://newsroom.justeattakeaway.com/en-GB/assets/227914/) and [Lieferando](https://newsroom.justeattakeaway.com/de-DE/assets/227955/) brand artwork remains the property of its respective owner and is not included in the software license.
