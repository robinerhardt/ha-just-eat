# Just Eat Takeaway consumer API research

## Observed in the logged-in Lieferando web application

- `GET https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders/de?ratingsOutOfFive=true` returned HTTP 200 on 2026-12-16.
- The CORS preflight requested `accept-version`, `authorization`, and `x-jet-application`.
- The application sent `Accept-Version: 2019-05` and `X-Jet-Application: OneWeb`.
- The response includes an `orders` array and pagination metadata. Orders contain `id`, `restaurant.displayName`, `information.createdAt`, `status.isActive`, `status.value`, `status.currentDueDate` and `status.isDelayed`.
- The captured collection contained historical orders with `status.value` equal to `Completed` and `status.isActive` equal to `false`. No active order was available; active-order tracking and ETA changes still require a live order test.
- The publicly served web bundle includes an OpenID Connect client with authorization-code/PKCE and refresh-token support. The German login authority and token exchange were verified later (see below).

## Privacy and implementation

The integration should read orders only. It must not place orders or modify the account. The parser retains only selected fields from active orders. The captured order history, request bodies, account identifiers, and credentials are excluded from this repository. Test fixtures use synthetic data.

## Authentication (observed browser login)

- OpenID configuration: `https://auth.lieferando.de/.well-known/openid-configuration`; issuer is `https://auth.jet-external.com`.
- Browser client `consumer_web_je` uses authorization-code grant with S256 PKCE and scopes `openid profile mobile_scope offline_access`.
- The email submission requires a real CAPTCHA token and CSRF header. The OTP step requires the normal authenticated browser session. The integration does not reproduce or bypass these steps.
- The authorization code exchange at `https://auth.lieferando.de/connect/token` returned HTTP 200 with a bearer access token, a refresh token and `expires_in: 3600`.
- Discovery advertises the refresh-token grant. The initial refresh-token exchange and subsequent order request were verified on a real German Home Assistant installation; long-term rotation and expiry still need live testing. The first release uses a user-supplied refresh token from a normal browser login and never asks for email, password, OTP or cookies.


## Regional discovery (2026-12-16)

The following publicly available OpenID Connect discovery documents were inspected:

| Market | Discovery document | Issuer |
| --- | --- | --- |
| Germany | [Lieferando DE](https://auth.lieferando.de/.well-known/openid-configuration) | `https://auth.jet-external.com` |
| Austria | [Lieferando AT](https://auth.lieferando.at/.well-known/openid-configuration) | `https://auth.jet-external.com` |
| Netherlands | [Thuisbezorgd NL](https://auth.thuisbezorgd.nl/.well-known/openid-configuration) | `https://auth.jet-external.com` |
| United Kingdom | [Just Eat UK](https://auth.just-eat.co.uk/.well-known/openid-configuration) | `https://all-authorizeapi.just-eat.co.uk/identity` |

All four advertise the refresh-token grant. Austria and the Netherlands advertise their own regional `/connect/token` endpoints and the same issuer as Germany. The integration uses an explicit allowlist for these three markets; the country-specific order paths `/at` and `/nl`, the shared API host and the browser client ID are hypotheses until tested with a local account. Synthetic tests verify routing, not provider compatibility. The UK uses a different issuer and is intentionally not exposed as a selectable market yet. No German account credentials were sent to other markets.

## Provider terms

The observed endpoints are part of an unofficial consumer service interface. They are not confirmed to be intended for third-party integrations. The Apache license of this repository does not grant access rights. Review the current regional terms linked in the README and obtain provider clarification if authorization is uncertain. Use only a normally authenticated account you are entitled to use, honor provider errors and rate limits, and do not circumvent access controls.
