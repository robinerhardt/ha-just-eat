<!-- ha-marketplace:exclude-start -->

<p align="center"><img src="custom_components/just_eat/brand/logo.png" alt="Just Eat" width="300"></p>

# Just Eat for Home Assistant

[![Release](https://img.shields.io/github/v/release/robinerhardt/ha-just-eat)](https://github.com/robinerhardt/ha-just-eat/releases/latest)
[![Tests](https://github.com/robinerhardt/ha-just-eat/actions/workflows/tests.yml/badge.svg)](https://github.com/robinerhardt/ha-just-eat/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue)](LICENSE)

<!-- ha-marketplace:exclude-end -->

Track your Just Eat, Lieferando and Thuisbezorgd orders in Home Assistant. Automate notifications for order status, arrival and delays. No additional server required.

## Supported countries

| Country | Website | Support |
| --- | --- | --- |
| 🇩🇪 Germany | [Lieferando](https://www.lieferando.de/) | Supported |
| 🇦🇹 Austria | [Lieferando](https://www.lieferando.at/) | Beta |
| 🇳🇱 Netherlands | [Thuisbezorgd](https://www.thuisbezorgd.nl/) | Beta |

<!-- ha-marketplace:exclude-start -->

## Installation

Requires Home Assistant **2026.11.0 or newer**.

Just Eat is available directly in the Home Assistant Marketplace. No custom repository is required.

[![Open in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=robinerhardt&repository=ha-just-eat&category=integration)

1. Open the Marketplace using the button above, install **Just Eat** and restart Home Assistant if prompted.
2. Add the integration under **Settings → Devices & services → Add integration → Just Eat**.

[![Set up integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=just_eat)

<details>
<summary>Manual installation</summary>

Copy the `custom_components/just_eat` folder from the latest release to your Home Assistant `config/custom_components/` directory, then restart Home Assistant and add the integration.

</details>

<!-- ha-marketplace:exclude-end -->

## Connect your account

Connect once with a refresh token. No passwords, email codes or cookies in Home Assistant.

1. Open your country's website and use your browser's developer tools to open **Network**. Keep the network log across navigations (see browser instructions below).
2. Sign in normally. Look for the successful POST request to `/connect/token` (HTTP 200) and copy its response or the `refresh_token` value. The authentication host is `auth.lieferando.de`, `auth.lieferando.at` or `auth.thuisbezorgd.nl`, depending on your country.
3. Choose your country in the Just Eat integration and paste the token or response into **Refresh token or JSON response**.

<details>
<summary>Chrome / Edge</summary>

- Press F12 (Windows/Linux) or ⌥⌘I (Mac). Open **Network** and enable **Preserve log**.
- Filter for `connect/token`. After login, right-click the successful request and select **Copy → Copy response**.

</details>

<details>
<summary>Firefox</summary>

- Press Ctrl+Shift+E (Windows/Linux) or ⌘⌥E (Mac). In the Network toolbar's settings menu, enable **Persist Logs**.
- Filter for `connect/token`. After login, right-click the successful request and select **Copy → Copy Response**.

</details>

<details>
<summary>Safari (Mac)</summary>

- In **Safari → Settings → Advanced**, enable **Show features for web developers** if needed.
- Press ⌥⌘I, open **Network** and enable **Preserve Log** in the filter menu. Filter for `connect/token`.
- After login, select the successful request. In **Preview → Response** (or the JSON view), copy the `refresh_token` value.

</details>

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
| Order placed | Time the active order was placed |
| Estimated arrival | Expected delivery time |
| Minutes remaining | Minutes until estimated arrival |
| Order delayed | Whether an active order is delayed |

Updates every 5 minutes when idle and every 30 seconds during an active order. If several orders are active, the restaurant, status, order time and ETA refer to the order with the earliest known ETA. English, German and Dutch entity names are included.

## Support

Germany is supported and confirmed working in Home Assistant with a real Lieferando account. Austria and the Netherlands are in beta; feedback from users in those countries is welcome. This integration is read-only and does not provide courier GPS tracking.

If something goes wrong, download diagnostics from the integration menu in Home Assistant and attach them to your issue. The integration exports only technical metadata, not tokens or personal order details.

[Report an issue](https://github.com/robinerhardt/ha-just-eat/issues/new/choose) · [API research](docs/api-research.md)

Licensed under [Apache 2.0](LICENSE). Not affiliated with Just Eat Takeaway.com. [Just Eat](https://newsroom.justeattakeaway.com/en-GB/assets/227914/) and [Lieferando](https://newsroom.justeattakeaway.com/de-DE/assets/227955/) brand artwork remains the property of its respective owner and is not included in the software license.
