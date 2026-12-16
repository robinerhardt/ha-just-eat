# German consumer API research

## Observed in the logged-in Lieferando web application

- `GET https://rest.api.eu-central-1.production.jet-external.com/consumer/me/orders/de?ratingsOutOfFive=true` returned HTTP 200 on 2026-12-16.
- The CORS preflight requested `accept-version`, `authorization`, and `x-jet-application`.
- The application sent `Accept-Version: 2019-05` and `X-Jet-Application: OneWeb`.
- The response includes an `orders` array and pagination metadata. Orders contain `id`, `restaurant.displayName`, `information.createdAt`, `status.isActive`, `status.value`, `status.currentDueDate` and `status.isDelayed`.
- The captured collection contained historical orders with `status.value` equal to `Completed` and `status.isActive` equal to `false`. No active order was available; active-order tracking and ETA changes still require a live order test.
- The publicly served web bundle includes an OpenID Connect client with authorization-code/PKCE and refresh-token support. The German login authority, client configuration and actual refresh behavior remain to be verified.

## Privacy and implementation

The integration should read orders only. It must not place orders or modify the account. The parser retains only selected fields from active orders. The captured order history, request bodies, account identifiers, and credentials are excluded from this repository. Test fixtures use synthetic data.

## Authentication (observed browser login)

- OpenID configuration: `https://auth.lieferando.de/.well-known/openid-configuration`; issuer is `https://auth.jet-external.com`.
- Browser client `consumer_web_je` uses authorization-code grant with S256 PKCE and scopes `openid profile mobile_scope offline_access`.
- The email submission requires a real CAPTCHA token and CSRF header. The OTP step requires the normal authenticated browser session. The integration does not reproduce or bypass these steps.
- The authorization code exchange at `https://auth.lieferando.de/connect/token` returned HTTP 200 with a bearer access token, a refresh token and `expires_in: 3600`.
- Discovery advertises the refresh-token grant. The refresh operation itself has not yet been verified live. The first release uses a user-supplied refresh token from a normal browser login and never asks for email, password, OTP or cookies.
