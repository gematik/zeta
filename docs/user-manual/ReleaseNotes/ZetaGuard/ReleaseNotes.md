# Release Notes ZETA Guard Komponenten

## Inhaltsverzeichnis

- [Keycloak Authserver (ZETA PDP)](#keycloak-authserver-zeta-pdp)
- [PEP Proxy (ZETA PEP)](#pep-proxy-zeta-pep)
- [Notification Service](#notification-service)
- [Provisioning Processor](#provisioning-processor)
- [ZETA Guard Helm Charts](#zeta-guard-helm-charts)

## Keycloak Authserver (ZETA PDP)

## Release 1.3.7

### Breaking Changes

- The database has to be dropped and recreated before the upgrade, there is no migration path. With PostgreSQL:
  ```sql
  DROP SCHEMA public CASCADE;
  CREATE SCHEMA public AUTHORIZATION "zeta-guard";
  ```
  Afterwards the realm has to be configured again with Terraform.

### changed:

- Upgrade to Keycloak 26.8.3
- BouncyCastle dependencies for Keycloak bumped to version 1.87 via override of Jar-Files in the OCI image
- The Spree Integrity Provider (SIP) has been updated to 2.0.13. This includes adaptions to KC 26.8.3 and more protected resources
- SekIDP federation trust: Auth Server now only accepts an `idp_iss` the Federation Master lists as a
  sectoral identity provider, and only in that role. The issuer must appear in the Federation Master's signed
  IdP list, and its entity statement must describe an IDP. In particular, it must state the IDP role, and be
  self-signed with the keys that the FM vouches for. If any of these requirements are not met, the Guard rejects
  the issuer.
- Loading the truststores (TPM, SMC-B, OCSP) no longer runs BouncyCastle's Miller-Rabin primality test over the
  RSA modulus of every certificate. BouncyCastle's PKCS12 implementation derives a subject key identifier for
  each entry, which triggered that test once per certificate — the dominant cost when loading the TPM truststore
  with its ~2000 certificates, and it blocked readiness at startup. The check is switched off only for the thread
  performing the load and only for this provisioning material; certificates supplied by clients are still
  validated in full. As a side effect the load no longer draws roughly 360 bytes of randomness per certificate
  from the configured `securerandom.source`
- The SAML login protocol is disabled in the Keycloak image (`KC_SPI_LOGIN_PROTOCOL__SAML__ENABLED=false`), so
  `/realms/{realm}/protocol/saml` returns 404. ZETA does not use SAML; the endpoint parsed unauthenticated SAML
  documents and allowed an anonymous denial of service.

### Release 1.3.5

#### changed:

- OpenJDK of the hardened Keycloak image updated to 21.0.13.1 (`java-21-openjdk-headless-21.0.13.1.2-1.2.el9`)
  because of CVE-2026-114938 ("java4shell", heap out-of-bounds write in the AVX-512 Base64 decoder of HotSpot on x86-64) and other CVEs

### Release 1.3.4

#### added:
- Entity statement: `metadata.openid_relying_party` carries `ti_features_supported`, `client_name`, `organization_name`,
  `keywords`, `contacts` and `default_acr_values` (A_23034-02), plus a `metadata.federation_entity` block; set through
  `ENTITY_STATEMENT_CLIENT_NAME`, `_ORGANIZATION_NAME`, `_CONTACT_EMAIL` and `_ID_TOKEN_VERSION`
- `ENTITY_STATEMENT_REDIRECT_URIS` (comma-separated) sets the published `redirect_uris`; unset, those of all realm clients

#### fixed:
- Mobile flow: the authserver issues KVNR tokens only within a request that passed the policy engine decision for that
  client (or for the reduced e-mail-binding token). Other grants on a SekIDP session no longer yield such tokens
- Keycloak's standard token exchange is disabled in the image; exchanges the 𝝵-Guard providers decline get HTTP 400
- The e-mail-binding token exchange requires a DPoP proof of the key its subject token is bound to
- The well-known configuration announces `response_types_supported` `code` only
- TPM attestation is disabled until the expected protocol update.
- The entity statement at `.well-known/openid-federation` is served with Content-Type `application/entity-statement+jwt`
  as OpenID Federation requires, instead of `application/jwt`. Requests with `Accept: application/entity-statement+jwt`
  no longer fail with 406, so a federation master can fetch it. Resolves ANFTI2-1074
- Removed the compromised emSign/eMudhra root CAs (CVE-2026-114406 / CVE-2026-91403) from the hardened Keycloak image's
    Java truststore (cacerts) and OS trust bundles
- The client expiration job no longer removes all expired clients in a single transaction. After a load test with
  hundreds of thousands of clients that transaction exceeded the transaction timeout and was rolled back on every run,
  while memory grew until the container was killed (`OOMKilled`). A run now removes at most
  `CLIENT_REGISTRATION_EXPIRATION_BATCH_SIZE` (default `500`) entries, oldest first, and leaves the rest to the next
  run. With a large backlog, shorten `CLIENT_REGISTRATION_SCHEDULER_INTERVAL` or raise the batch size
- The client expiration job also removes the data of an expired user whose Keycloak user no longer exists (e.g. deleted in
  the admin console). Before, the removal failed every time
- The maximum number of clients per user (`SMCB_USER_MAX_CLIENTS`, A_25748-02) now also holds for concurrent token
  exchanges, across all Keycloak instances: binding a new client locks the user's row in `ZETA_USER_DATA` and evicts the
  oldest clients until the limit is kept. Resolves ANFTI2-1031
- The refresh token's `exp` (and `refresh_expires_in`) is capped at the session end, and rotation no longer extends the
  session: clients must re-authenticate by token exchange after the first refresh token's TTL (A_25662)
  Resolves ANFTI2-1013, ANFTI2-727
- Client Registration: Implemented check that `jwks`, `grant_types`, `client_name` and `token_endpoint_auth_method` are set
  Resolves ANFTI2-1019
- Client Registration: Strip several URI values to prevent Keycloak making requests to attacker controlled targets

#### changed:
- The SekIDP mTLS client (PAR and token requests, FedMaster, Entity-Statement and JWKS), OPA HTTP client and the OCSP HTTP client use now `connections-http-client` providers
of their own, not the `default` HTTP provider. However, they all share the same configuration.
- Netty dependencies for Keycloak bumped to version 4.1.139 via override of Jar-Files in the OCI image
- BouncyCastle dependencies for Keycloak bumped to version 1.86 via override of Jar-Files in the OCI image
- **BREAKING** Hardening: Keycloak features not used by 𝝵-Guard are disabled in the image (`KC_FEATURES_DISABLED`):
  `account`, `account-api`, `ciba`, `device-flow`, `jwt-authorization-grant`, `authorization`,
  `admin-fine-grained-authz`, `impersonation`, `workflows`, `identity-brokering-api`, `twitter-broker`, and the
  `.well-known/uma2-configuration` endpoint. Their endpoints (e.g. `/realms/{realm}/account`, device and CIBA
  endpoints) return 404, their grant types are rejected with `unsupported_grant_type`. Features set via
  `KC_FEATURES_DISABLED` are added to this set
- MariaDB JDBC driver for Keycloak bumped to version 3.5.9 via override of Jar-Files in the OCI image (CVE-2026-55856, CVE-2026-55857, CVE-2026-55858)
- Jackson dependencies (`jackson-core`, `jackson-databind`) for Keycloak bumped to version 2.21.7 via override of Jar-Files in the OCI image (CVE-2026-68494, CVE-2026-68497, CVE-2026-89425, CVE-2026-91776, CVE-2026-91777, CVE-2026-89407, CVE-2026-19032, CVE-2026-77310, CVE-2026-83557)

### Release 1.3.3

#### changed:
- **Hardened Dynamic Client Registration against privilege escalation (CVE-2026-15572).**
  Keycloak's native client-registration endpoints (`default`, `install`,
  `saml2-entity-descriptor`) are disabled, and the RFC 7592 update/delete operations
  (`PUT`/`DELETE`) are removed from the OIDC registration — only `POST`/`GET` on
  `/clients-registrations/openid-connect` remain. This closes the mapper type-swap on
  update (an allowed mapper type could be swapped to a disallowed one such as
  `oidc-hardcoded-role-mapper` via the update endpoint, injecting privileged roles) and
  the broad `ClientRepresentation` registration surface it relied on.

### Release 1.3.2

#### changed:
- bumps the BouncyCastle dependencies shipped with Keycloak
- return HTTP 400 instead of 403 for a malformed/invalid client assertion claim, e.g.
  `client_statement` sent as a JSON string instead of an object (A_26661)
- disable Keycloak HTTP-server metrics binder — arbitrary HTTP methods could grow
  `http_server_requests` unbounded → OOM (CVE-2026-40984)
- **BREAKING** fixed inconsistent upper-/lowercase table and column references in the
  `ZETA_USER_DATA`/`ZETA_CLIENT_DATA` Liquibase migration (`jpa-changelog-26.6.3.xml`),
  which broke on case-sensitive databases (MariaDB). Editing the already-applied
  changesets in place changes their Liquibase checksums — **existing deployments must,
  before upgrading, drop the `ZETA_USER_DATA`/`ZETA_CLIENT_DATA` tables AND delete the
  file's Liquibase bookkeeping** — the plugin migrations track state in their own
  `databasechangelog_zeta_guard` table, and dropping the tables alone is not enough (the
  stored checksums still fail validation):
  ```sql
  DROP TABLE IF EXISTS zeta_client_data, zeta_user_data CASCADE;
  DELETE FROM databasechangelog_zeta_guard WHERE filename LIKE '%jpa-changelog-26.6.3%';
  ```
  On startup this release then re-runs the whole changelog and recreates both tables.
  Registered DCR clients are lost by the drop and have to re-register. Step-by-step
  procedure: [Pflichtschritt: Update von 1.3.0/1.3.1 auf 1.3.2](../../Anleitungen/Wie_Sie_ZETA_Guard_aktualisieren.md#pflichtschritt-update-von-130131-auf-132).

### Release 1.3.1

#### changed:
- bump version of spree-integrity-provider (SPI) to 2.0.5

### Release 1.3.0

#### added:
- OPA input `device_info` (os, os_version, device_model) filled from the attested client statement
- Extend OPA input by amr and acr
- Session revocation: new realm resource at
  `.../realms/{realm}/zeta-guard-revocation`. `POST` an access token (`text/plain`) to
  report it as compromised — it is decoded against the realm's keys, so a foreign or
  unsigned token cannot revoke anything; the session id is blocked until the token's own
  `exp` and the session is ended through Keycloak. `GET` subscribes to the block list as
  server-sent events: the connect delivers a snapshot before deltas, so a reconnect
  doubles as reconciliation and no catch-up endpoint is needed.
  Blocks live in a `zetaGuardRevocations` Infinispan cache keyed by session id. Embedded
  mode declares the cache at startup; dedicated-Infinispan (`clusterless`) deployments
  must provide it themselves, and the provider probes the cache on boot so a missing one
  fails startup instead of answering 500s to reports nobody receives.
  **The realm must list `zeta-guard-revocation-events` in `eventsListeners`** — without
  it only the report endpoint produces blocks, and logouts, grant revocations and admin
  session deletions go unnoticed.
  Sessions that merely reach the end of their own lifetime produce no block: nothing
  withdrew trust ahead of schedule and the remaining exposure is bounded by the `exp`
  that enforcement points already check.
  Blocks derived from an event (logout, grant revocation, admin session deletion) are
  held for a flat hour (assuming no policy grants tokens for longer than that), rather
  than the token's own lifetime: the access token TTL is decided per exchange by the OPA
  policy (`access_ttl`) and kept in a session note that dies with the session, so it is
  not knowable once the session is gone.
- the SMC-B, TPM and OCSP truststores and their meta files are checked every `TRUSTSTORE_RELOAD_INTERVAL`
  (default `PT1H`) and adopted without a restart when the files changed.
- security event `authn_client_deleted` when a client registration is deleted because the
  maximum number of clients per SMC-B user was exceeded (see [Security-Events](../../Referenzen/Security-Events.md#event-authn_client_deletedclientid))
- require certificate meta files, support expired CAs, enforce TSP binding
- OTel integration for fraud detection
- added security event logging for client registration and token exchange
- configurable OCSP request timeout and optional fail-closed mode (`ocspFailClosed`, default off) for the SMC-B revocation check
- Netty dependencies for Keycloak bumped to version 4.1.136 via override of Jar-Files in the OCI image
- ENV-VAR `ZETA_OIDC_FLOW_ENABLED` (default `false`) — master switch for the OIDC client flow; off by default, so existing deployments behave as before
- identity provider `zeta-sekidp-oidc`: the sectoral IDP is chosen per request via `idp_iss`, its PAR, authorization
  and token endpoints are taken from the IDP's entity statement, and the trust chain is resolved through the
  Federation Master.
- the guard's entity statement at `/realms/{realm}/.well-known/openid-federation`, a compact JWS signed with the
  realm's active ES256 key and typed `entity-statement+jwt`, carries these fields:
  - `iss`/`sub` (realm URL), `iat`/`exp` , `authority_hints` (Federation Master)
  - `jwks` — only the key that self-signs the statement
  - `metadata.openid_relying_party` with `redirect_uris`, `response_types=code`, `grant_types=authorization_code`,
    `client_registration_types=automatic`, `require_pushed_authorization_requests=true`,
    `token_endpoint_auth_method=self_signed_tls_client_auth`, `id_token_signed_response_alg=ES256`,
    `id_token_encrypted_response_alg=ECDH-ES`, `id_token_encrypted_response_enc=A256GCM`, `scope` (the SekIDP
    validates the PAR scopes against it, A_29660) and `jwks` with the ECDH-ES key for the encrypted ID token
- `authorization_code` grant for mobile clients: OPA authorizes the token issuance, and a client whose e-mail binding
  is not yet confirmed receives a reduced e-mail-binding token instead of the full token set — 300 s lifetime, no
  refresh token, `binding_mode=collect_email|verify_otp` in the token response, plus `email_hint` for `verify_otp`
- e-mail binding endpoints `POST /realms/{realm}/zeta/identity/bind-email`, `.../bind-email/resend` and
  `.../bind-email/verify`, reachable with the reduced token: a 6-digit OTP valid for 300 s is mailed to the submitted
  address (`collect_email`) or to the address already bound to the identity (`verify_otp`)
- token exchange `zeta-email-binding-token-exchange`: swaps the reduced binding token for the full token set once the
  binding is confirmed, restoring the scopes originally requested via PAR
- identity-scoped e-mail change `POST /realms/{realm}/zeta/identity/email`, authorized by a `Client-Assertion` header
  bound to the request method and URI (A_29911, A_30101); the previous address is notified about the change (A_25750)
  and sibling registrations of the same identity with an open OTP challenge are removed
- `GET /realms/{realm}/zeta/userinfo/email` — stub answering every identifier with a static address
- provisioning of the browser flow `zeta-mobile` (enforced SekIDP redirect, no login screen), the headless
  `zeta-mobile-first-login` flow and the client `zeta-guard-as`, the audience of the reduced binding token

#### changed:
- TLS 1.3 named groups restricted to secp256r1/secp384r1 — secp521r1 is no longer negotiated
- reaching the maximum number of client registrations per SMC-B user (`SMCB_USER_MAX_CLIENTS`,
  default 256) no longer rejects the new registration: the least-recently-used registration of
  that user is deleted instead, so the current registration can proceed (A_25748-02)
- the DPoP reference/test token generator now embeds a minimal JWK (`kty`/`crv`/`x`/`y` only),
  dropping the optional `alg`/`kid`/`use` members so the proof matches the DPoP schema
- updated Keycloak to 26.6.4
- the SMC-B reference/test token generator no longer emits `header.kid` or the `payload.typ`
  (`Bearer`) claim, so the subject token matches subject-token-smb.yaml
- the OPA gate now also covers the `authorization_code` grant; mobile sessions carry their own OPA context, which the
  refresh-token grant replays and the access-token mapper reads for the PDP TTLs (A_28527)
- the policy input of the refresh-token grant now carries `posture_type`, which so far only reached OPA on the
  token-exchange path
- the `zeta-guard` realm provisions an `ecdsa-generated` (P-256) and an `ecdh-generated` (ECDH-ES) key provider —
  required for signing the entity statement and for decrypting the SekIDP's ID token
- the access-token mapper serves both SMC-B and mobile sessions; for mobile sessions the KVNR becomes the token
  subject and the client statement supplies the product claims
- dynamic client registration: a client registering with redirect URIs is set up as a mobile client — mobile browser
  flow override, e-mail-binding client scopes and standard token exchange. NOTE: its attestation is not evaluated yet,
  every mobile registration passes and receives a mocked client statement
- `ZETA_CLIENT_DATA` gains the columns `CLIENT_AUTH_METHOD` (default `SMC_B`) and `CLIENT_REGISTRATION_STATUS`;
  the migration is additive and safe for a rolling upgrade
- the `VERIFY_PROFILE` required action is disabled in the `zeta-guard` realm
- updated spree integrity provider (SPI) to version 2.0.3
- bump BouncyCastle to 1.85

### Release 1.2.3

#### changed:
- token exchange now enforces the SMC-B-signed `client_key`/`dpop_key` bindings; mismatched keys are rejected with `invalid_token`
- bump integrity provider to 1.3.3

### Release 1.2.2

#### changed:
- fix crash when restart with dbEnc enabled

### Release 1.2.1

#### changed:
- bump integrity provider to the public release version
- updated to new policy api schema

### Release 1.2.0

#### added:
- HSM token signing: refuse software-key fallback when HSM is enabled but unreachable (SPI option `failClosed`, default true);
  token-exchange returns `503 temporarily_unavailable` with `Retry-After: 30`
- OPA policy enforcement on the refresh-token grant: each refresh authorizes via OPA before issuing a new token set;
  OPA-unreachable returns `503 temporarily_unavailable` with `Retry-After: 30`
- Client assertion JWT `typ` header validation (`typ=JWT` required per A_25338-01); invalid values are rejected with `400 invalid_request` during client authentication
- SMC-B certs are now subject to OCSP checks


#### changed:
- Keycloak upgraded to 26.6.3
- HSM JCA provider registration moved from runtime (`KeyProviderFactory.postInit()`) to JVM init via
  `-Xbootclasspath/a:` set up in `startup.sh`. Required by Quarkus 3.33's TLS Registry, which resolves `HSMPROXY` before
  any Keycloak SPI initializes.
- Fixed: platform product id in client statement is now optional for Software and TPM attestation
- Fixed: audience parameter is now required on token exchange
- Fixed: audience claim of smc-b tokens is now required to equal the URL of the token endpoint
- Fixed: typ claim of smc-b tokens is now not required to be "Bearer" anymore
- Fixed: "urn:telematik:client-self-assessment" is not required anymore in client assertion jwt
- Fixed: oauth-authorization-server Well-Known document now conforming to schema. Especialle the registration endoint is
  now present.
- Fixed: DPoP is now required for refresh tokens.
- Fixed: OPA-Simulation call is not blocking anymore.
- No-HSM startup mode restored — `startup.sh` no longer aborts when HSM env vars are unset (Scenario 1 in `runtime/compose.yaml`).
- Aligned policy input with schema policy-engine-client-data.yaml v1.3.0

#### removed:

- OPA: `opaEnabled` and `failClosed` config keys — enforcement is always on and fail-closed

### Release 1.0.1-dbEnc

#### added:
- database encryption added in this release (for VAU only)
- database integrity check added in this release, but disabled by default (for VAU only)

### Release 1.0.1

#### added:
- security hotfixes and CVE tracking

#### changed:
- improved CI structure for security hotfixes


### Release 1.0.0

#### added:
- HSM-backed token signing (`hsm-token-signing` plugin) — access tokens, ID tokens, and refresh tokens signed with ES256 via HSM
- HSM KeyProvider configurable via Admin UI (Realm Settings → Keys → Providers → zeta-hsm-token-signing)
- `productID` and `productVersion` from the client attestation are now forwarded to OPA and verified against the `allowed_products` policy data

#### changed:
- OPA simulation calls run asynchronously (bounded fire-and-forget executor) — shadow evaluations no longer block the active OPA decision path

### Release 0.5.1

#### added:
- Integration of `java-hsm-proxy-provider` (`hsm-proxy-provider` plugin)
- TLS via HSM support (Quarkus/Keycloak configuration)

#### changed:
- Keycloak upgraded to 26.5.7

### Release 0.5.0

#### changed:
- Parse Forwarded headers for impossible travel detection

### Release 0.4.1

#### changed:
- Keycloak upgraded to 26.5.6
- Improved OPA decision client logging and error handling
- Improve certificate lookup performance

### Release 0.4.0

#### added:
- TPM attestation validation
- refresh token grant type `grant_type=refresh_token`
- extended access token claims
- OPA simulation instance support
- ENV-VARs
  - `SMCB_HASHING_PEPPER` — **required**; pepper for Telematik-ID hashing
  - `OPA_SIMULATION_BASE_URL` — **optional**; URL of the shadow OPA instance

#### changed:
- **BREAKING** Telematik-ID no longer stored as username
- Keycloak upgraded to 26.5.5 (official release)
- authorization failures return `403` instead of `400`
- audience claim (`aud`) handling corrected

#### removed:
- `CHECK_CLIENT_ATTESTATION_ENABLED` for client software attestation has been removed. Attestation verification is now always enforced.

### Release 0.3.2

#### changed:
- update release notes

### Release 0.3.1

#### changed:
- update release notes

### Release 0.3.0

#### added:
- verification of client's software attestation (currently behind environment variable-based toggle CHECK_CLIENT_ATTESTATION_ENABLED -> do not touch for production, this toggle will be removed in the future)
- client-statement is read from client assertion JWT
- refresh token expiry is now determined by opa policies

#### changed:
- more lenient OID verification for SMCB, so that all SMCBs can be used
- improved test coverage measurement

### Release 0.2.4

#### added:
- mapping userdata and clientdata into access token
- more consistent license headers via maven plugin

#### changed:
- minor updates and improvements

### Release 0.2.3

#### changed:
- minor compliance-specific code formatting changes

### Release 0.2.2

#### added:
- SBOM generation

### Release 0.2.1

#### changed:
- refactoring smc-b keystore for unit tests

### Release 0.2.0

#### added:
- SMC-B token exchange
- storage of user and client data
- client registration according to spec
- nonce endpoint
- ZETA-specific discovery endpoint
- OPA integration for access tokens in token exchange

### Release 0.1.2

#### added:
- Prototype of the ZETA PDP added

## PEP Proxy (ZETA PEP)

## Release 1.3.8

### fixed

- **BREAKING** ASL: an inner request is refused if it announces a body other than the one it
  carries. With a `Transfer-Encoding` header the answer is status 501 with the new ASL error
  code 105 ("not implemented"); the PEP does not decode inner bodies, and such a body used to
  reach the upstream still encoded. With a `Content-Length` that is not the length of the bytes
  after the inner head, the answer is status 400 with ASL error code 101 ("bad request"); the
  header used to be dropped and the request forwarded. Clients must send the inner body
  unencoded and either state its exact length or omit `Content-Length`.
- **BREAKING** PoPP: the `signed_jwks_uri` of the entity statement must be on the origin
  (scheme, host, port) of `pep_popp_issuer`, otherwise the key set is not fetched and a PoPP
  token is answered with status 403. Move the key set to the issuer's host or point
  `pep_popp_issuer` at its host. Redirects are no longer followed for the entity statement
  and the key set, so `pep_popp_issuer` must be the final address. (CWE-918)
- PoPP: an error for an entity statement or key set that is not a signed document no longer
  contains the response body, only its size, and neither do the `kid` of a key set nor the
  message of a header that cannot be parsed. An empty `signed_jwks_uri` is refused.
- An empty PoPP response, and a PoPP or PDP key set with a key without `kid`, are errors now
  instead of crashing the worker.
- PoPP: the cached entity statement and signed JWKS are no longer used past their signed `exp`
  (previously up to `pep_jwks_max_lifetime` plus grace).
- ASL: an OCSP response is stapled only if its signature and validity period verify; it was
  cached and stapled unchecked, so one substituted response broke the handshakes of verifying
  clients for up to `pep_asl_ocsp_ttl`. The responder must sign with the CA from
  `pep_asl_ca_cert` or a certificate that CA issued for OCSP signing; any other responder
  certificate must be listed in the new directive `pep_asl_ocsp_signer_cert` (CWE-347).
- ASL: the inner response no longer carries the framing of the PEP-internal hop it was read
  from. A response of unknown length (e.g. a chunked answer of the upstream) was returned with
  `Transfer-Encoding: chunked` and `Connection: keep-alive` although its body is not
  chunk-encoded, so clients that honour the header failed to read it. The inner response now
  states its body length in exactly one `Content-Length` and omits the hop-by-hop headers
  `Connection`, `Keep-Alive`, `Proxy-Connection`, `TE`, `Trailer`, `Transfer-Encoding` and
  `Upgrade`. Responses without a body (HEAD, 1xx, 204, 304) keep the length they came with.
- ASL: the hop-by-hop headers `Connection`, `Keep-Alive`, `Proxy-Connection`, `TE`, `Trailer`,
  `Upgrade` and `Expect` of an inner request are no longer forwarded. An inner
  `Connection: close` made the PEP open a new internal connection for every request.
- The ASL handshake no longer draws its server-side randomness (ephemeral ECDH key, ML-KEM
  encapsulation randomness, handshake IV) from a generator whose state nginx workers inherited
  from the master. All workers, including those restarted after a crash or reload, previously
  replayed the same random stream; the randomness now comes from the operating system.
- The legacy WebSocket headers `Sec-WebSocket-Key1` and `Sec-WebSocket-Key2` (Hixie-76) are
  no longer forwarded to upstreams, neither from direct nor from ASL inner requests. An upstream
  on Netty read an 8-byte body for them that the request did not have and took it from the next
  client's request on the pooled connection, which then failed (CWE-444).
- `ossl_hsm`: a signature from the HSM proxy is used only if it is exactly two components of
  the key's field size, each below the curve order, and fits the buffer OpenSSL provided.
  An oversized signature was copied past that buffer and corrupted the nginx worker's memory.
- A WebSocket location forwarded every `Upgrade` request, not only `websocket`. With an upstream
  that accepts another protocol (for example `h2c` on Jetty or Undertow), a client with a valid
  token got a tunnel to the upstream on which the PEP checks nothing.
  - The `$connection_upgrade` map in `http_common.conf` yields `upgrade` only for
    `Upgrade: websocket`, so no other upgrade is offered to the upstream.
  - `proxy_headers.conf` no longer forwards `HTTP2-Settings`.
  - Configurations with their own WebSocket locations should also reject other protocols there,
    see the example in `misc/docker/nginx.conf`:
    `if ($http_upgrade !~* "^(websocket)?$") { return 400; }`
- Log records on stdout and the `attackDetection.detail` of the attack-detection record escape
  control characters and Unicode line separators (`\n`, `\r`, `\u{1b}`, `\u{2028}` …). A
  client could put a line break into a value that reaches an error text, such as the unsigned
  `kid` of an access token, and so add log records of its own wording (CWE-117).
- DPoP: a `Forwarded` or `Host` value with a path and `#:<port>` made the PEP compare the proof's
  `htu` with another address than the request's, so a proof for one path was accepted for others.
  The address is built from its parts now; a host or scheme that cannot be part of an address is
  refused (nginx's 500 page), and paths written differently (`|` or `%7C`) compare equal.

### changed

- Bumps:
  - nginx 1.31.11
  - nginx-ingress 5.8.2

### Release 1.3.6

#### fixed

- ASL (CWE-444, HTTP request smuggling): the relay no longer copies the
  `Content-Length` and `Transfer-Encoding` of an inner request to the loopback hop but frames it
  from the body it sends. An inner request announcing a body it doesn't carry used to go out
  with a length and no body, and nginx took the announced bytes from the next request on the
  pooled connection.
- Bumps:
  - rust 1.100.0
  - nginx 1.31.9 (NOTE: image ref changes from nginxinc/nginx-unprivileged to
    nginx/nginx-unprivileged due to an upstream naming scheme change)
  - nginx-ingress 5.8.0
  - headers-more-nginx-module v0.42

### Release 1.3.5

#### fixed

- ASL: don't panic on short M3
- ASL: session requests shorter than the session overhead are rejected (`BadFormat`)
  instead of underflowing. Resolves ANFTI2-968
- response with 403 instead of 500 on requests with missing actorId
- ASL: a full session cache no longer answers new handshakes with HTTP 500 (`ngx_slab_alloc()
  failed: no memory`). Unfinished handshakes now expire (`pep_asl_handshake_ttl`, default 5m,
  previously never), expired entries are cleaned up at least every 10s without holding the
  write lock for a full scan, and a failing insert drops expired entries, tops up with the
  oldest live ones (handshakes before sessions) and retries. The scan for that runs under the
  read lock, removal happens in small chunks.
- ASL: an M3 carrying the cid of an established session no longer deletes that session.
- DSA-6572-1: the compromised emSign (eMudhra) root CAs are now explicitly
  distrusted in the `pep` and `nginx-ingress` runtime images (ca-certificates is
  upgraded and the emSign roots are removed from the system trust store)
- **BREAKING** `ossl_hsm`: the provider honours the scheme of `HSM_PROXY_ADDR`. Previously
  every address was dialed in plaintext, `https://` included. `https://` now connects with
  TLS and verifies the proxy's certificate against the configured host name, using the system
  trust store or the CA file named by the new `HSM_PROXY_CA`. `http://` (or no scheme) is only
  accepted for a loopback address; for any other address the provider fails to initialise and
  nginx, when configured with a `store:hsm:` key, does not start.
  `HSM_PROXY_ALLOW_PLAINTEXT=1` restores plaintext to a remote address, for local testing or
  when the link is secured by other means such as a service mesh, and logs a warning at every
  start. A `SignResponse` whose `key_id` is empty or differs from the requested one is
  rejected; HSM proxy implementations must return the `key_id` they signed with. Deployments that configured `https://` need a proxy that
  actually serves TLS; deployments that configured `http://host` must switch to `https://`
  (with thanks to Machine Spirits UG)
- PDP/PoPP key cache: fetched keys and discovery documents are used for at most
  `pep_jwks_max_lifetime` (default `24h`) before they are fetched again in full, without
  `If-None-Match`/`If-Modified-Since`. Previously the response's `Cache-Control: max-age`
  alone decided, and every `304` renewed it, so a key set accepted once with a long `max-age`
  and the server's current `ETag` stayed in use until the next restart. Cached keys are also
  dropped when discovery names a different `jwks_uri` than the one they were fetched from, a
  `304` to an unconditional request is treated as a failed fetch, and an oversized `max-age`
  can no longer overflow the grace-period calculation. The cache is held per worker
  process; `nginx -s reload` replaces the workers and thereby purges it

#### added

- `pep_pdp_url`: optional internal base URL for OIDC discovery and the JWKS fetch.
  `pep_pdp_issuer` stays the trust identity (the expected `iss`), so the PDP can be
  reached over an in-cluster address while tokens keep carrying the public issuer.
  The `jwks_uri` advertised by discovery is rewritten from the issuer prefix onto
  `pep_pdp_url`; a `jwks_uri` outside the issuer is fetched as advertised and logged.
  Unset (default) keeps the previous behaviour. Resolves ANFTI2-477
- directives `pep_asl_session_cache_size` (default 100m, min 1m, max 16g), `pep_asl_session_ttl`
  (default 24h, capped at the 24h of the ASL protocol) and `pep_asl_handshake_ttl` (default 5m).
  The cache is per pod. TTL changes apply on reload. The ASL certificates, roots and testing
  flag are read when the zone is created: a reload keeps the zone, its sessions and these
  settings, unless the size changed, in which case it starts over with an empty cache.
- metrics `zeta.asl.sessions.handshaking` (part of `sessions.active`),
  `zeta.asl.session_cache.used`/`.size` (bytes), `zeta.asl.session_cache.alloc_failures` and
  `.evictions`; alert on any increase of `alloc_failures`.

#### changed

- A_29850: PoPP errors (`PoPPMissing` 400, `PoPP` and `PoPPInvalidActor` 403) no longer carry
  the header `zeta-error-origin: pep`. They are addressed to the caller, who supplies the PoPP
  token, so the ZETA-Client hands them on instead of re-authenticating. Resolves ANFTI2-891
- ASL: a request for a cid that is not (or no longer) in the session cache, e.g. after cleanup
  or eviction, is answered with `403`/error code 9 `unknown CID` (gemSpec_Krypt A_26924)
  instead of `500`/102 `internal error: missing`, so clients know to run a new handshake. This
  applies to established sessions as well as to the handshake (M3); an expired handshake is
  answered the same way. Clients matching on error code 102 for this case need to be adapted.
- metric `zeta.asl.sessions.active` keeps its meaning (handshakes + sessions), but is an O(1)
  counter now.
- Before performance runs, restart the PEP pod to start with an empty session cache.
- Bumps nginx version to 1.31.7
- Bumps nginx-ingress version to 5.7.0
- Bumps rust version to 1.99.1
- `hsm_sim`: optional TLS. `--tls-cert`/`--tls-key` serve TLS on `--listen`,
  `--tls-client-ca` additionally demands a client certificate (mTLS), and `--plaintext-listen`
  opens a second, plaintext listener for clients without TLS support. All four can be set
  through `HSM_SIM_TLS_CERT`, `HSM_SIM_TLS_KEY`, `HSM_SIM_TLS_CLIENT_CA` and
  `HSM_SIM_PLAINTEXT_LISTEN`. Without them the simulator serves plaintext as before.
- `ossl_hsm`: the provider can authenticate to the HSM proxy with a client certificate
  (mTLS, A_28830). `HSM_PROXY_CLIENT_CERT` and `HSM_PROXY_CLIENT_KEY` name PEM files with the
  certificate (chain) and its private key; they are read once at start and require an
  `https://` address.

### Release 1.3.4

#### fixed

- ASL: redirects on inner responses are never followed, but passed to the client as-is
- ASL: the inner request's `Host` header is no longer forwarded on the loopback hop; the outer
  request's `Host` is used instead (with thanks to Machine Spirits UG)
- ASL: inner request targets are only accepted in origin-form (`/path?query`) and always stay on
  the PEP's own listener; a path like `/http://host/…` no longer redirects the inner request to
  that host (with thanks to Machine Spirits UG)

### Release 1.3.3

#### fixed
- harden ASL subrequest target URL handling
  (with thanks to Machine Spirits UG)

### Release 1.3.2

#### added
- `ZETA-User-Info` carries a `birthdate` field for insurant tokens (ANFTI2-922 / A_27558):
  DiPag rejects insurant requests without it, but no PDP claim carries a birthdate yet.
  **Interim solution** — for tokens with professionOID `1.2.276.0.76.4.49` (Versicherte) the
  PEP emits the fixed date `1900-01-01`, overridable per environment with
  `pep_user_info_birthdate <YYYY-MM-DD>;` (http level); other client types (SMC-B/LEI) get
  no `birthdate`. An invalid value aborts the nginx start. To be replaced by the real claim
  once the authorization server forwards the sectoral IDP's `birthdate`.

#### changed
- Configuration errors now name the offending directive: `conf_handler!` printed the literal
  `` `$name` `` instead of substituting it, so every misconfiguration logged
  ``nginx: [emerg] `$name`: …``. The `on`/`off` and seconds-valued directives now report a
  consistent ``expected `on` or `off`, got "maybe"`` / `invalid seconds value "abc"`.
- `pep_asl_ocsp` with an unparseable responder URL used to panic (`unparseable pep_asl_ocsp`)
  and abort the nginx start; it now fails as a regular `[emerg]` naming the directive.

### Release 1.3.0

#### fixed
- DPoP proofs whose embedded `jwk` omits the optional `alg`/`kid`/`use` members are now accepted;
  previously a missing `jwk` `alg` was rejected with HTTP 401. An explicit `jwk` `alg` other than
  `ES256` is still rejected.
- ASL subrequest now sets `Forwarded.for`; the client ip is determined by the same
  mechanism as elsewhere (forwarded → x-forwarded-for → x-real-ip → socket addr)

#### added
- Session revocation: with `pep_revocation_url` set, the PEP reports the
  offending access token to the PDP when it detects an impossible-travel violation
  (`ip_address` claim != client ip), and subscribes to the PDP's block list as
  server-sent events — the connect delivers a snapshot, so a reconnect is also the
  reconciliation. Blocked session ids live in a shared memory zone, so every worker
  enforces what one of them learned; requests presenting a blocked `sid` are rejected
  with `401` / `RevokedSession`.
- Metrics for the above: `zeta.session.blocked_count` (sessions added to the block
  list — **replicated across pods, query with `max`, never `sum`**),
  `zeta.blocked_request_count` and `zeta.impossible_travel_count` (both per-request,
  so `sum` is correct).
- Implement otel traces,logs,metrics.
  W3C context is used to re-parent inner ASL requests, and forward tracecontext upstream.
  Metrics only cover items that could not be determined from spanmetrics already (e.g.
  upstream time histogram, /ASL→inner timings, etc.).
- if the validation fails, then a header zeta-error-origin: pep is returned.
  A missing header does not imply an error in the service (Fachdienst).
- logging indications of possible attacks. This logs are enriched with capec categorization. (A_25404)

#### changed
- Bumps nginx version to 1.31.3
- Bumps nginx-ingress version to 5.5.4
- Bumps rust version to 1.97.1
- Bumps headers more to 0.40
- To fulfill A_25669-01 the authorization, dpop and popp headers are forwarded
  to the upstream and not overridden by PEP. In future versions this will be configurable.

### Release 1.2.0

#### added

- zeta-cause: proxy handling

#### changed

- Invalid access token headers (unparseable JWT) now return HTTP 401 instead of HTTP 500
- Missing or unsupported `kid`/`alg` in access token header now consistently return HTTP 401
- Bumps nginx version to 1.31.2
- Bumps nginx-ingress version to 5.5
- Bumps rust version to 1.95

#### fixed

- PEP now strips all client-supplied ZETA-* request headers it controls (`ZETA-User-Info`, `ZETA-Client-Data`,
  `ZETA-PoPP-Token-Content`, `ZETA-API-Version`) and overwrites them with its own values, instead of aborting with
  HTTP 500 on a conflicting value (A_25669-01)
- PEP now updates the `Forwarded` header (RFC 7239) on the upstream request with its own element
  (`by=_zetapep`/`for`/`host`/`proto`; `host` and `for` emitted as quoted-strings as required). On the plain
  proxy path any existing value is preserved and the element appended; on the ASL path a fresh element is set
  (the inner request's untrusted `Forwarded`/`X-Forwarded-*` are dropped). `for` carries the observed client IP
  (A_28440). (A_28439)

### Release 1.0.1

#### added

- pep_forward_client_data config to set, default off. "zeta-client-data" upstream
  header was always set previously (A_26492-02)

#### fixed

- rare deadlock and u-a-f under load-test conditions (ngx-tickle 0.2.4)

#### changed

- low-level performance optimizations regarding ASL session locks, client body reading,
  tickle coaslescing (ngx-tickle)
- increased max. ASL session cache size to 100MiB

#### removed

- pipelining and keep-alive in the internal http client. This hurt performance because
  it introduced locking overhead; it is faster to establish new connections in the
  ASL→internal use-case, and JWK cache didn't need it

### Release 1.0.0

#### added:

- nginx-ingress build that has ossl_hsm and can use it to externalize TLS to an HSM
- popp:
    - validate actorId == access_token.sub
    - quarter-based validity can now be configured, relative validity now also takes
      duration strings like "10d"
- hsm_sim:
    - Enable brainpool curves, and remove p521. supported now:
        - Nid::X9_62_PRIME256V1 (key id suffix .p256)
        - Nid::SECP384R1 (.p384)
        - Nid::BRAINPOOL_P256R1 (.bp256)
        - Nid::BRAINPOOL_P384R1 (.bp384)
        - Nid::BRAINPOOL_P512R1 (.bp512)
- ossl_hsm:
    - support all aforementioned curves
- asl:
    - switch to openssl in ASL key generation, to enable HSM signatures via ossl_hsm
- jwk_cache:
    - can do conditional requests when the JWKS server responds with etag or
      last-modified, and respects cache-control max-age to postpone the next refresh
    - will retry once when JWKS refresh fails before removing the JWKS from the cache

#### fixed

- hsm_sim:
    - shutdown hang with dead clients
- ossl_hsm:
    - reconnection issue on gRPC connection reset
- popp:
    - missing PoPP token (when required) now returns 400 Bad Request

#### changed:

- dependency upgrades:
    - nginx: 1.29.8
    - ngx-tickle: 0.2.1
- jwk_cache:
    - now sets x-forwarded-for to the client IP when JWKS refreshes are triggered by
      unknown kids, to enable ip-based rate-limiting in the remote server

### Release 0.5.1

#### added:

- ossl_hsm — an openssl provider that can do TLS on a HSM

### Release 0.5.0

#### added:

- provide OCSP stapling for ASL
- implement no-travel enforcement
- support entity statement and signed JWKS for PoPP

#### changed:

- updated to latest libcrux version for ASL crypto
- slimmed down the container image some more to decrease attack surface

#### fixed:

- case-independent handling of authorization schemes

### Release 0.4.0

#### added:

- openvex-based CVE management
- structured errors:
    - ZETA/high-level errors as application/json (schema: zeta-error.yaml)
    - embedded html error pages for long-form descriptions
    - pass errors on the ASL channel as application/cbor to the caller (type: ErrorResponse)
- ASL
    - certificate config (`pep_asl_*` options)
    - /CertData endpoint

#### changed:

- switch to custom nginx build to not be constrained by ngx/vendored and to allow usage
  of nginxinc/nginx-unprivileged base images
- dependency upgrades, notable:
    - Rust 1.94.0
    - nginx 1.29.5
    - ngx-tickle 0.2.0
- sync JSON schemas from gematik/zeta for VSDM2-interop
    - client-data.yaml: ZETA-Client-Data upstream header
    - zeta-user-info.yaml: ZETA-User-Info upstream header
- trim unneeded dependencies from prod. images as part of ongoing CVE mitigations

### Release 0.3.0

#### added:

- Implement integration test harness with code coverage measurements
  This re-uses client functionality of the purl utility, which has been extracted to the
  new client module. purl is now a subpackage in the workspace due to crate type
  requirements.

#### changed:

- Ensure ZETA-API-Version header is set early, so it is always emitted in error cases
- Added default ports for ws (80) and wss (443) for url normalization (relevant for DPoP
  token verification)
- Compile against nginx 1.28.1, upgrade rust to 1.92, and use trixie-based nginx image
  (from bookworm)
- Update client code to extract AdmissionSyntax from SMC-B certificate, pass telematik-id
  to token exchange and provide client-self-assessment, client_statement, and attestation
  challenge (IT, purl)

### Release 0.2.5

#### changed:

- full implementation of ASL test mode (see A_26942 and A_26943)

### Release 0.2.4

#### added:

- url normalization for htu verification
- added htu verification again
- extracting userdata and clientdata from access token and passing it on to the Fachdienst

#### changed:

- minor build and CI changes

### Release 0.2.3

#### changed:

- removed htu verification due to problems with the test setup

### Release 0.2.2

#### added:

- PoPP token verification

### Release 0.2.1

#### added:

- DPoP Verification and enforcement

### Release 0.2.0

#### added:

- token verification as per spec
- Passing user and client information onto the Fachdienst via headers
    - **warning** still contains some mock data
- ASL implementation
    - **warning** not ready for production use yet

### Release 0.1.3

#### added:

- Prototype of the ZETA PEP added

## Notification Service

### Release 1.3.2

#### added
- Support for every database Keycloak supports — PostgreSQL, MariaDB, MySQL, Microsoft SQL Server
  and Oracle. A single image carries all five drivers, and the engine is selected at deploy time by
  the JDBC url alone: `QUARKUS_DATASOURCE_JDBC_URL` / `_USERNAME` / `_PASSWORD` as before, with the
  engine taken from the url's prefix. Only an ambiguous url needs
  `NOTIFICATION_DATASOURCE_DB_KIND` (`postgresql`, `mariadb`, `mysql`, `mssql`, `oracle`) — a
  MariaDB server reached through a `jdbc:mysql:` url, above all.

#### changed
- An existing PostgreSQL deployment needs no configuration change: its
  `QUARKUS_DATASOURCE_JDBC_URL` / `_USERNAME` / `_PASSWORD` keep working unchanged, and
  `jdbc:postgresql:` identifies the engine on its own. Schema migration `V2` converts the table in
  place on first start. The per-engine keys (`QUARKUS_DATASOURCE_POSTGRESQL_*`) are also accepted
  and take precedence, should a deployment prefer to be explicit.
- The scheduled purge now claims a lease with an ordinary compare-and-set write instead of taking a
  PostgreSQL advisory lock. Running several instances remains safe.

### Release 1.3.0

Initial release of the ZETA Notification Service.

#### added
- RS-facing API: resource servers can submit push notifications for delivery.
- FdV-facing channel management API: registration and management of push channels.
- Dispatch (Versand) engine: forwards notifications to the push gateway (APNs/FCM), with exponential backoff for failed push gateway connections.
- Cleanup of sent push notifications, their idempotency data, and invalid pushers.
- Persistent storage on PostgreSQL for notifications, delivery history and idempotency, with Flyway-managed schema migrations.
- Split run modes selectable at build time (both APIs, RS-only, FdV-only) via `notification.api.rs.enabled` / `notification.api.fdv.enabled`.
- Support for configuring additional trusted root CAs and PEM certs for use in mTLS towards the push gateway.
- Health endpoints via SmallRye Health.
- Acceptance test coverage based on the gematik acceptance criteria (AFOs).
- Local development setup with Docker Compose and a mocked push gateway.
- Tagged release pipeline: native-image container images are built, scanned (Trivy) and signed on tag push.

### Release 1.3.0-rc1

#### added
- Support for configuring PEM certs for use in mTLS towards the push gateway
- Exponential backoff for failed push gateway connections

#### fixed
- Cleanup of sent push notifications and their idempotency data
- Remove invalid pushers

### Release 0.1.1

#### added
- Support for configuring additional trusted root CAs.

#### fixed
- Correct decoding of the `zeta-user-info` header.

#### removed
- Dropped the `pg_cron` dependency.

### Release 0.1.0

Initial release of the ZETA Notification Service.

#### added
- RS-facing API: resource servers can submit push notifications for delivery.
- FdV-facing channel management API: registration and management of push channels.
- Dispatch (Versand) engine: forwards notifications to the push gateway (APNs/FCM).
- Persistent storage on PostgreSQL for notifications, delivery history and idempotency, with Flyway-managed schema migrations.
- Split run modes selectable at build time (both APIs, RS-only, FdV-only) via `notification.api.rs.enabled` / `notification.api.fdv.enabled`.
- Health endpoints via SmallRye Health.
- Local development setup with Docker Compose and a mocked push gateway.
- Tagged release pipeline: native-image container images are built, scanned (Trivy) and signed on tag push.

## Provisioning Processor

### Release 1.3.2

#### fixed:

- `cosign login` was called with `--registry-cacert`, a flag it does not support, so the
  provisioning container could not be fetched from a registry that requires both credentials
  and a private CA (`Error: unknown flag: --registry-cacert`). The registry CA is only needed
  by `cosign save`, which still receives it. (ANFTI2-912)

### Release 1.3.0

#### added:

- option to authenticate against the provisioning container registry (non-anonymous access) via
  `PROVISIONING_CONTAINER_REGISTRY_USERNAME` and `PROVISIONING_CONTAINER_REGISTRY_TOKEN` (used for
  `cosign login` before fetching the image)
- meta file `smcb-trust-roots-meta.json` mapping each SMB CA `friendlyName` to its `tspName` and, for
  revoked CAs, the `revokedSince` date
- meta file `ocsp-signers-meta.json` mapping each OCSP signer `friendlyName` to its `tspName`
- optional `SCHEDULE_TIME` (format `HH:MM`) to keep the container resident and re-run the
  provisioning cycle daily at that time instead of exiting after a single run; invalid values are
  rejected immediately at startup. Evaluated in the timezone set via `TZ` (image now includes
  `tzdata`, so named zones like `Europe/Berlin` work; defaults to UTC if unset)
- `kubectl` added to the image, unrelated to this tool's own job — reused by `zeta-guard-helm`
  elsewhere as a minimal, non-root-by-default alternative to a generic CI tooling image

#### changed:

- revoked SMB CAs of the TSL are now included in the `smcb-trust-roots.p12` truststore (certificates
  issued before the revocation date remain valid; the revocation date is provided in the meta file)
- all processors now write their result file atomically (temp file + `mv`) so a concurrent reader
  never observes a partially written file during a scheduled re-run

### Release 1.2.0

#### added:

- processing of the OCSP signers of the TSL

### Release 1.0.0

#### added:

- processing of `roots.json`
- option to provide the CA of the registry from which the provisioning container is fetched (for TLS) via
  `PROVISIONING_CONTAINER_REGISTRY_CA_FILE`

### Release 0.5.0

#### added:

- processing of the smb CAs of the TSL
- processing of TPM CAs
- processing of policy signer certs

## ZETA Guard Helm Charts

## Release 1.3.9

### added:

### fixed:

- WebSocket locations generated from `pepproxy.nginxConf.proxyLocations` (`websocket: true`) answer a request whose
  `Upgrade` header names another protocol than `websocket` with HTTP 400. Before, every `Upgrade` was forwarded: with an
  upstream that accepts another protocol (for example `h2c` on Jetty or Undertow), a client with a valid token got a
  tunnel to the upstream on which the PEP checks nothing. WebSocket locations written by hand in
  `pepproxy.nginxConf.locations` need the same line, see `values.yaml`:
  `if ($http_upgrade !~* "^(websocket)?$") { return 400; }`
- The ingress clears client-supplied `Sec-WebSocket-Key1` and `Sec-WebSocket-Key2` headers. Before, one anonymous
  request carrying both left a pooled connection to the authserver waiting for an 8-byte body, so the next client's
  request on it failed with 400. Operators with their own ingress must clear both headers there as well.
- Terraform disables all required actions of the `zeta-guard` realm, ZETA Guard uses none of them. Before, a client
  could start e.g. `UPDATE_PASSWORD` via `kc_action` and give a SekIDP identity a local password.
- The Secrets `ti-sim-token` and `ti-siem-token` are rendered without `data`, like `opa-gcp-token` (ANFTI2-1069): the
  chart no longer writes `data.token`, the new Job `token-renewer-initial-<revision>` fills the Secrets after every
  install and upgrade. An Argo CD `ignoreDifferences` entry for these Secrets is no longer needed.
- `pepproxyMetricsExporterImage` defaults to the gematik registry again. Resolves ANFTI2-1122

### changed
- **BREAKING** No upgrade of an existing installation: the authserver 1.3.9 (Keycloak 26.8) cannot migrate the
    Keycloak database of an earlier version. Install this release with an empty Keycloak database and an empty
    notification-service database, delete the Terraform state and apply the Terraform configuration again.
- Bumps
  - pep and nginx-ingress-controller to 1.3.8
  - nginx-ingress-controller chart to 2.9.2
  - authserver to 1.3.7
  - keychain-generator to 2.0.13
  - PostgreSQL-Image to postgresql:17.12-standard-trixie
- Add IngressMinionAnnotations to ingress-auth.yaml
- Bouncy Castle Upgrade auf 1.87 - CVE-2026-103611

### Release 1.3.7

#### changed:

- authserver image `1.3.5`: OpenJDK 21.0.13.1 (CVE-2026-114938)
- pepproxy image `1.3.6`: ASL HTTP request smuggling fix (CWE-444), nginx 1.31.9
- nginx-ingress image `1.3.6` (NIC 5.8.0)
- keychain-generator image `2.0.4-1`: OpenJDK 27.0.1.1 (CVE-2026-114938)
- updates nginx-ingress chart to 2.9.0 (NIC 5.8.0)

### Release 1.3.6

#### added:

- `pepproxy.nginxConf.pepInternalUrl`: cluster-internal authserver address for
  OIDC discovery and the JWKS fetch only; `pepIssuer` stays the expected `iss`.
  Off by default, needs a PEP image newer than 1.3.4. See
  [How to configure the authserver](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_configure_authserver.md).
  Resolves ANFTI2-477
- `pepproxy.hostAliases`: extra `/etc/hosts` entries for the PEP pod, merged
  with the `global.enableDNSRedirect` entries.
- `pepproxy.nginxConf.pepRevocationUrl`: session revocation endpoint of the
  authserver, previously hardcoded. Defaults to the `authserver` Service plus
  `/zeta-guard-revocation` (the previous fixed value).
- `authserver.config.entityStatement` with `clientName`, `organizationName`,
  `contactEmail` and `redirectUris`, rendered as `ENTITY_STATEMENT_*`
  environment variables (authserver 1.3.4 or newer). Only used with
  `authserver.config.oidcFlowEnabled: true`; unset fields keep the authserver's
  defaults. `redirectUris` replaces the `redirect_uris` otherwise derived from
  the realm clients.
- new terraform vars `smtp_starttls`, `smtp_ssl`, `smtp_auth_username` and
  `smtp_auth_password` to configure STARTTLS, SSL and auth for the SMTP server.
  Resolves ANFTI2-1040

#### changed:

- **BREAKING** `pepproxy.hsmProxyAddr`: the PEP's `ossl_hsm` provider now honours the scheme of
  the address. `https://` connects with TLS and verifies the HSM Proxy's certificate; `http://`
  or an address without a scheme is only accepted for a loopback address. With a plain-text
  address to another host the PEP does not start. The new
  `pepproxy.hsmProxyPlainTextAccepted: true` (`HSM_PROXY_ALLOW_PLAINTEXT=1`, default `false`)
  restores the previous plain-text behaviour; set it only where the network itself protects the
  channel, e.g. `hsm-sim` in a test cluster.
- ⚠️ `authserver.provider.smcB.ocspFailClosed` now defaults to `true`: the SMC-B
  token exchange is also denied when the OCSP status cannot be determined. Set
  `false` for the previous fail-open behaviour, see
  [SMC-B OCSP revocation check](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_configure_authserver.md#smc-b-ocsp-revocation-check).
- Terraform can add new realm optional scopes (`pdp_scopes`, notification scopes)
  to clients already registered via DCR. Off by default
  (`sync_existing_client_scopes`): the sync reads every client of the realm, so
  enable it only for realms with few clients (limit: `sync_existing_client_scopes_max_clients`)
- ⚠️ `opa.simulation.bundle.resource` is now required with bundle mode and
  simulation enabled. The `-sim` tag suffix appended to `opa.bundle.resource` is
  gone:
  gematik names simulation bundles differently per environment, so the derived
  reference 404ed. See [OPA](https://github.com/gematik/zeta-guard-helm/blob/main/docs/reference/OPA.md#simulation-settings).
  Resolves ANFTI2-983
- authserver image `1.3.4`, pepproxy image `1.3.5`, nginx-ingress image `1.3.5` (NIC 5.7.0)
- testdriver and nativedriver image `1.3.4`
- updates nginx-ingress chart to 2.8.0 (NIC 5.7.0)
- updates OPA-Image to 1.21.3-static
- updates nginx/nginx-prometheus-exporter to 1.5.3. Resolves ANFTI2-673
- updates telemetry-gateway to "v0.157.1". Resolves ANFTI2-951
- `opa-rollout-restart-cronjob`: memory limit 256Mi (was 64Mi), no overlapping runs and a 5-minute
  `activeDeadlineSeconds`; token-renewer CronJobs get the same guards
- pepproxy gets a default `containerSecurityContext` (nginx and metrics sidecar), overridable.
  Resolves ANFTI2-969
- the client policy profile `zeta_client_policy_profile` gets the executor
  `reject-implicit-grant`: implicit and hybrid authorization requests are
  rejected, registrations with `response_types` `token` get the implicit flow
  switched off. See
  [How to upgrade ZETA Guard](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_upgrade_ZETA_Guard.md)
- authserver JVM runs with `-XX:-UseBASE64Intrinsics` (added to `JAVA_OPTS_APPEND`)
  as mitigation for the OpenJDK vulnerability advisory of 2026-11-17
  (CVE-2026-114938). If you
  set `JAVA_TOOL_OPTIONS` on the authserver manually via `kubectl`, you can
  remove the variable after the upgrade.
- ⚠️ with `authserver.adminHostname` set, `/auth/realms/master` on the public
  hostname now answers `403`; `terraform apply` pins the master realm's
  `frontendUrl` to the admin hostname so the Admin Console login keeps working —
  run it before the Helm upgrade. See
  [How to configure authserver](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_configure_authserver.md).
  Resolves ANFTI2-908
- PEP proxy access log: with `pepproxyTracingEnabled: true`, each line now ends
  with `trace_id=<id> span_id=<id>` (OpenTelemetry trace context). Untraced
  requests log empty IDs. With tracing disabled the format is unchanged. The
  telemetry gateway copies them into the OTLP log record's `TraceId`/`SpanId`.
- authserver init container `keycloak-build` is now `keycloak-copy` and only
  copies `/opt/keycloak`; `startup.sh` runs `kc.sh build` once instead of twice.
  Default `authserver.initContainer.resources` reduced, values keys unchanged.
  Resolves ANFTI2-976
- The Terraform variable `keycloak_namespace` is only required when
  `use_kubernetes = true`. Local mode reads it nowhere, yet it still made
  `terraform plan` fail with `The argument "keycloak_namespace" is required`.
  See
  [How to configure the authserver](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_configure_authserver.md).
  Resolves ANFTI2-863
- authserver survives a database failover. Resolves ANFTI2-881. New values
  `authserver.db.urlProperties` (pgjdbc parameters appended to `KC_DB_URL`,
  default `socketTimeout: 120`, `tcpKeepAlive: true`) and
  `authserver.dbPool.{maxLifetime,validationQueryTimeout,backgroundValidationInterval,foregroundValidationInterval,idleRemovalInterval}`.
  See
  [How to configure authserver](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_configure_authserver.md#connection-resilience-and-database-failover)
- ⚠️ authserver probe defaults changed: liveness/readiness `periodSeconds` 10
  (was 5), liveness `failureThreshold` 3 (was 5), startup `failureThreshold` 60
  (was 20, i.e. up to 300s). `timeoutSeconds: 5` is set on all three probes and
  required by `values.schema.json`; the liveness probe stays on `/health/live`.
- ⚠️ `authserver.db.urlProperties.socketTimeout` bounds every statement,
  Liquibase DDL included. Raise it before an upgrade with a heavy schema
  migration, otherwise the Liquibase lock stays held.
- with `pepproxy.hsmProxyAddr` set (ASL via HSM), the PEP TLS listener on 8443 is
  only rendered if `pepproxy.hsmTlsCert` and `pepproxy.hsmTlsKeyId` are set. Both
  have defaults, so it is only dropped when both are explicitly emptied.
  Resolves ANFTI2-959
- new terraform vars `sso_session_idle_timeout` and `sso_session_max_lifespan` (default `24h`, previously Keycloak's
  30m/10h) keep the authserver session alive as long as the refresh token; effective after `terraform apply`.
  Resolves ANFTI2-1013, ANFTI2-727
- docs: the egress categories `ocspCabForum`, `ocspSmcbTsp` and `ocspTiPki` are described in
  [How to configure NetworkPolicies](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_configure_NetworkPolicies.md).
  Resolves ANFTI2-884

#### fixed:

- `terraform/authserver/scripts/kc-admin-env.sh` printed Keycloak admin
  credentials with non-ASCII characters (`£`, `€`, …) as `$'…'`, which `dash`
  (`/bin/sh` on Debian/Ubuntu) cannot `eval`; it now prints POSIX single quotes.
  Resolves ANFTI2-1011, ANFTI2-862

### Release 1.3.5

#### changed:

- bumped pep version to `1.3.4` to include important security hotfix.

### Release 1.3.4

#### changed:

- bumped authserver version to `1.3.3` to include important security hotfix.

### Release 1.3.3

#### changed:

- pepproxy image `1.3.3` (hardened ASL subrequest target URL handling)

### Release 1.3.2

#### ⚠️ breaking — read before upgrading from 1.3.0/1.3.1:

- keycloak-zeta 1.3.2 fixes the identifier casing in the `ZETA_USER_DATA`/
  `ZETA_CLIENT_DATA` Liquibase migration. The already-applied changesets were edited in
  place, so their checksums changed: **every stage installed with 1.3.0/1.3.1 must, before
  upgrading, drop the `ZETA_USER_DATA`/`ZETA_CLIENT_DATA` tables AND delete the file's
  Liquibase bookkeeping** in the plugin's own `databasechangelog_zeta_guard` table — dropping
  alone is not enough, the stored checksums still fail validation and the authserver does not
  start:
  ```sql
  DROP TABLE IF EXISTS zeta_client_data, zeta_user_data CASCADE;
  DELETE FROM databasechangelog_zeta_guard WHERE filename LIKE '%jpa-changelog-26.6.3%';
  ```
  On startup the migration then re-runs and recreates both tables. Registered DCR clients
  are lost by the drop and have to re-register. Step-by-step procedure:
  [Pflichtschritt: Update von 1.3.0/1.3.1 auf 1.3.2](../../Anleitungen/Wie_Sie_ZETA_Guard_aktualisieren.md#pflichtschritt-update-von-130131-auf-132).

#### added:

- `telemetryGatewaySendingQueuePVCAccessModes` (default `[ReadWriteOnce]`) and
  `telemetryGatewaySendingQueuePVCStorageClass` (default `""`, i.e. the cluster's default
  class) make the telemetry-gateway's sending-queue PVC match your storage system —
  `ReadWriteMany` for shared filesystems.
- Documented how to run the telemetry-gateway on OpenShift: it is the only component pinning
  `runAsUser`/`fsGroup` and both must be handed to the SCC with an explicit `null` — omitting
  the keys silently inherits the chart default because Helm merges maps.
- `notificationService.db.kind`: database kind for the notification-service
  (`NOTIFICATION_DATASOURCE_DB_KIND`, required by images >= 1.3.2), default `postgresql`;
  cloudnative mode accepts only `postgresql`.
- [How to upgrade ZETA Guard](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_upgrade_ZETA_Guard.md): the
  supported upgrade path (`helm upgrade` + `make config`), what protects the Terraform state,
  and how to adopt an existing realm when the state was lost. Every step is given as both the
  `make` target and the plain `terraform` command.

#### changed:

- updates keycloak-zeta, ngx_pep, notification-service, provisioning-processor, testdriver and
  nativedriver to 1.3.2
- updates zeta-telemetry-gateway to v0.156.0
- updates OPA image to 1.19.1-static
- The Keycloak admin credentials no longer reach the Terraform state. Terraform no longer reads
  the `authserver-admin` Secret at all — the new `terraform/authserver/scripts/kc-admin-env.sh`
  fills `TF_VAR_keycloak_username`/`TF_VAR_keycloak_password` from it, and both are now
  `ephemeral` and required in either mode. The SMC-B identity provider secret moved to the
  provider's write-only argument; bump the new `smc_b_client_secret_version` to push a rotated
  value. **Terraform 1.11 or newer is required.**
- The Terraform variable `audience_scope_name` has no default any more and must be set in every
  stage tfvars. It names the only scope carrying the access-token claims the PEP validates, so a
  silent `zero:audience` fallback hid misconfiguration.
- `terraform/authserver/environments/demo.tfvars` now documents every accepted Terraform
  variable with its default and works as a copy-paste template.
- `enable_sekidp = true` now requires `use_kubernetes = true` and fails the plan otherwise.
- `values-demo.yaml` brought back in sync with `values.yaml`.
- the pre-1.3.0 flat `gematik.idTokenAudience` / `gematik.serviceAccountEmailAddress` are gone
  for good. Setting either value now fails the render with a pointer to `gematik.tiSim.*` /
  `gematik.tiSiem.*` instead of silently renewing a token for an empty service account.
- `gematik.tiSiem` is now also declared in `values.schema.json`.
- Logs, metrics and span attributes that serve solely security purposes are no longer
  available to Dienstherstellers (`filter/dienst_hersteller`, `transform/dienst_hersteller`).
- OPA decision logs are no longer written to console (`opa.logDecisions` default `false`).

#### fixed:

- `notificationService.<rs|fdv>.image.tag` had no effect: the documented per-variant tag
  override was ignored by the image helper (only `image.digest` was honored).
- `terraform import` against an existing realm aborted with `Invalid for_each argument` before
  importing anything; both notification mapper resources now key their `for_each` off a local,
  instance keys are unchanged, so an applied stage plans no changes.
- `make config-import` imported `keycloak_realm.pdp_realm`, an address renamed before 0.2.0,
  and its error fallback swallowed the failure. It now imports `keycloak_realm.zeta_realm`,
  skips a realm already in the state and fails loudly otherwise.
- rendering the chart with a disabled telemetry pipeline
  (`telemetry-gateway.config.service.pipelines.<name>: null`) aborted with
  `index of untyped nil`; the opentelemetry-collector chart's deprecated-name auto-rewrite is
  now off (`telemetry-gateway.rewriteDeprecatedComponentNames: false`), rendered output is
  unchanged.
- With `use_kubernetes = false` the Kubernetes provider is no longer a provider requirement —
  `terraform init` no longer downloads it.
- `authserver.provider.smcB.ocspFailClosed` had no effect: the value was accepted and
  documented, but the authserver deployment never rendered the corresponding env var.
- `global.noProxy`: a leading dot on the **first** entry (e.g. `".cluster.local,…"`, exactly
  what the forward-proxy guide recommends) was not converted to `*.` for
  `http.nonProxyHosts` — Java ignores `.cluster.local`, so Keycloak sent cluster-internal
  traffic through the forward proxy.

#### removed

- The fixed client scopes `zero:register` and `zero:manage` and their authorization-server
  audience mapper. A terraform apply deletes them from existing realms; clients still
  requesting either scope must drop it.

### Release 1.3.1

#### changed:

- Raise tag versions

### Release 1.3.0

#### known issues:

- Database encryption and integrity for VAU: The readiness endpoint becomes
  "ready" prematurely. Under load this leads to bad keycloak instances that
  yield error 500 on most requests.
    - This is **no Problem for VSDM** and other services that don't use the VAU
      dbEnc feature.
    - **Workaround**: Set the `authserver.probes.readiness.initialDelaySeconds`
      in the kubernetes readiness Probe to a high value, so that spree integrity
      provider is ready in that time. A value like `240` should be a safe
      starting point for this.

#### added:

- **ZETA Stufe 2 — OIDC mobile-client flow** (
  `authserver.config.oidcFlowEnabled`,
  default `false`): mobile clients authenticate via a federated sektoraler
  Identity Provider (SekIdP) instead of an SMC-B token exchange.
- **Notification Service** as a bundled, opt-in zeta-guard component
  (`notificationService.enabled`, default `false`) — the ZETA Stufe 2 push
  notification management and forwarding service, with its own PEP routes,
  discovery document, and database.
- Test-support subcharts for exercising the ZETA Stufe 2 flows locally
  (`push-gateway`, `sekidp`, `mailcatcher`, `nativedriver`) — not part of ZETA
  Guard, all disabled by default.
- `authserver.truststoreReload` (`enabled`, `interval`) lets the authserver pick
  up refreshed SMC-B, TPM and OCSP trust anchors while it runs, without a
  restart and without dropping requests. Needs an authserver image > 1.2.3.
- `provisioningProcessor.schedule` (`enabled`, `time`, `timezone`) keeps the
  provisioning processor resident as a native sidecar of the authserver and
  re-runs it daily. Enabled by default; needs Kubernetes >= 1.32 (OpenShift
  4.19) and a
  provisioning-processor image that supports `SCHEDULE_TIME`.
- `spree.config.realm.enabled` is now set to true at the very end in the
  bootstrap process of keycloak by terraform
- `telemetryGatewayHost` — sets the fully-qualified hostname the
  telemetry-gateway
  is reached at, for clusters where its bare service name does not resolve.
- `opa.simulation.bundle.verification` to override bundle signature
  verification for the simulation OPA instance only.
- `pepproxy.hsmTlsKeyId` / `hsmTlsCert` to configure the PEP TLS HSM key ID and
  certificate file (defaults unchanged: `tls.p256` / `tls.p256.pem`).
- `pepproxy.asl_hsm_key` — HSM-backed ASL signer key as `store:hsm:<key-id>`
  URI; replaces the file-based signer key from the `asl-identity` secret and
  drops its mount. Requires `pepproxy.hsmProxyAddr`.
- Session revocation support: `zetaGuardRevocations` cache in the Infinispan
  server config (dedicated-Infinispan deployments only — the authserver refuses
  to start
  without it), `zeta-guard-revocation-events` in the realm's `eventsListeners`
  (`terraform/authserver/events.tf`, which declares the complete list — check
  the plan
  before applying to an existing realm), and `pep_revocation_url` pointing at
  the
  authserver's in-cluster Service. That endpoint is intra-cluster only and
  cannot work
  through an ingress; with NIC it is denied on every exposed hostname.
- `authserver.provider.smcB.ocspConnectTimeoutMs` / `ocspReadTimeoutMs` /
  `ocspFailClosed` (default `false`, fail-open) for the SMC-B OCSP revocation
  check.
- `nginxIngressLbMethod` toggle for the sticky-session lb-method on the minion
  ingress.
- `cloudnativePg.enablePDB` and `cloudnativePg.storage.pvcTemplate` to
  parameterize the CNPG PDB and storage class.
- `cloudnativePg` config surface for `imagePullPolicy`, `affinity`,
  `monitoring`, `pooler`, and `backup` (pooler and backup disabled by default).
- `networkPolicy.dns` — make the DNS egress peer of the egress NetworkPolicies
  configurable (`namespaceSelector`, `podSelector`, `ports`, or a raw `to:`
  override). Defaults to the upstream `kube-system` / `k8s-app: kube-dns` /
  port 53 peer, so existing deployments are unchanged. For OpenShift, set the
  `openshift-dns` selector (`dns.operator.openshift.io/daemonset-dns: default`)
  and port 5353 — DNS runs in the `openshift-dns` namespace and OVN-Kubernetes
  evaluates egress post-DNAT, so the destination pod port is 5353, not 53.
- `pepproxy.nginxConf.proxyLocations` — structured, schema-validated
  configuration of the resource-server proxy locations. Each entry generates an
  http-level `upstream` block with connection keepalive, an exact + prefix
  location pair, and always includes `proxy_headers.conf`; supports
  `websocket`, `bypassAsl`, `keepalive`, and tpl-rendered `extraConfig`.
  Replaces the raw `locations` string, which is now **deprecated** and
  scheduled for removal; setting both at once fails the render (they are
  mutually exclusive — migrate entirely, do not mix).
- Dedicated `zeta-guard-ws-minion` Ingress, derived from `proxyLocations`
  entries with `websocket: true`. The NIC `websocket-services` annotation moves
  to this minion so only WebSocket paths get `Connection: upgrade` handling —
  all other locations regain NIC→PEP upstream keepalive (a blanket annotation
  forced `Connection: close` per request and exhausted NIC ephemeral ports
  under load).
- Stable `nginx-ingress-metrics` Service in front of the NIC's Prometheus
  exporter; the telemetry-gateway now scrapes NIC metrics into the
  Dienst-Hersteller stream.
- Expose additional CloudNativePG options: `cloudnativePg.extraParameters` (
  arbitrary
  reloadable postgres settings), `sharedPreloadLibraries`,
  `storage.storageClass`
  shortcut, and optional dedicated `walStorage` volume
- Specific information from the policy engine's decision logs will be extracted
  into OpenTelemetry attributes for further processing.
- Added counter metrics for ZETA client requests.
- New config options to configure nginx worker processes in pep.
  The defaults are the previous values.
  |value|description|default|
  |---|---|---|
  |pepproxy.workerProcesses|Number of worker processes; "auto"=cpu count|auto|
  |pepproxy.workerConnections|Max. number of connections per worker|16384|
  |pepproxy.workerRlimitNofile|Max. number of open files, per worker. Should be
  at least 2*workerConnections|40960|
- Support for serving the OPA policy bundle from an operator-hosted private
  registry whose TLS certificate is issued by an internal CA. Note the
  full-CA-bundle
  requirement in
  [Wie Sie eine eigene OCI Registry verwenden](../../Anleitungen/Wie_Sie_eine_eigene_OCI_Registry_verwenden.md#ca-zertifikat-für-die-registry).
- `opa.bundleHealthCheck` (default `false`) — surfaces a failed OPA bundle
  download
  as `NotReady` via the readiness probe. See
  [Wie Sie OPA in ZETA Guard konfigurieren](../../Anleitungen/Wie_Sie_OPA_in_ZETA_Guard_konfigurieren.md#fehlgeschlagene-bundle-downloads-sichtbar-machen).
- Various client-ip and forward headers are now stripped by default at NIC, and
  externalTrafficPolicy now defaults to `Local`, to preserve client IPs.
    - NIC is now a DaemonSet, so all nodes continue to accept traffic, and don't
      request cpu resources any more
- `opa.rolloutRestart` — optional CronJob that periodically restarts the OPA
  Deployment via `kubectl rollout restart` (default: disabled). Runs on a
  configurable `schedule` (fixed `Europe/Berlin` timezone), reusing
  `provisioningProcessor.image` rather than a separate tooling image. The
  chart creates its own ServiceAccount + minimal RBAC (`get`/`patch` on the
  `opa` Deployment only) unless `opa.rolloutRestart.serviceAccountName` is
  set to an externally pre-provisioned ServiceAccount.

#### changed:

- The chart now declares `kubeVersion: ">=1.32.0-0"`, the supported platform
  baseline
  sidecar init container used by `provisioningProcessor.schedule`.
- The `filter/ti_siem` whitelist now forwards the new security event
  `authn_client_deleted` to TI SIEM.
- Ingresses are split per route, since NIC applies `lb-method`, `ssl-services`
  and
  `location-snippets` per minion: `zeta-guard-pep` (`/`, renamed from
  `zeta-guard-minion`), `zeta-guard-auth` (`/auth`, new) and — with
  `authserver.adminHostname` — `zeta-guard-admin-auth` (`/auth` on that
  hostname, renamed
  from `zeta-guard-admin-minion`). `lb-method` on `/auth` is **required**, not
  tuning:
  nonces are kept per node, so with it off and more than one authserver replica,
  token
  exchange fails with `Invalid nonce value` about half the time.
- `zeta-guard-admin-auth` gained the `ssl-services` annotation it was missing (
  it routes
  to the authserver's `https` port when TLS is enabled).
- with `authserver.adminHostname` set, `/auth/admin` is denied with `403` on the
  public hostname. The `zeta-guard-pep` minion routes that one path to the PEP,
  which denies it, so the block needs nothing but plain Ingress path routing and
  holds for **any** ingress controller — overlapping prefixes resolve
  longest-match-first.
- NIC subchart install is now gated by `nginx-ingress.enabled` (was
  `nginxIngressEnabled`); annotations still gated by `nginxIngressEnabled`.
- Only logs and metrics from resource servers are exported to TI SIM.
- Only spans from resource servers and HTTP server spans from the ZETA guard
  HTTP proxy are exported to TI SIM.
- All logs and spans with a service name starting with "rs." are recognized as
  coming from a resource server.
- Only logs, metrics and spans about specific security events from ZETA guard
  are exported to TI SIEM:
    - Metrics and spans about detected attacks
    - HTTP server spans received by authorization server and HTTP proxy
    - HTTP client spans that trigger policy decisions
- Every log, metric, and span now has the resource attribute `service.version`
  with the chart version as value.
- Configured sending queue, retry behavior and timeout of telemetry exporter
  `otlp_grpc/ti_sim`.
- PEP nginx: `reuseport` on all listeners (per-worker accept queues),
  widened `net.ipv4.ip_local_port_range` via pod sysctl and raised
  `worker_rlimit_nofile`
  to optimize connection handling
- NIC ConfigMap defaults: upstream `keepalive`, `keepalive-requests: "10000"`,
  `worker-connections`, and `worker-rlimit-nofile` — prevents ephemeral-port
  exhaustion (TIME_WAIT churn) on NIC→backend connections under load.
- Resource baselines sized for the 300 rps performance target: authserver
  memory limit 6Gi, PEP 3 CPU / 2Gi requests, CNPG 2 CPU / 2Gi requests
  (3Gi limit), `sharedBuffers: 512MB`, `maxConnections: 250`, and
  `wal_compression: on` (≈3× WAL volume reduction, fewer forced checkpoints).
- The following security events are reported to TI-SIEM:
    - client registrations
    - token exchanges
- Renamed TI-SIM-related values, Secret and CronJob.
    - Replaced value `gematik.idTokenAudience` with
      `gematik.tiSim.idTokenAudience`.
    - Replaced value `gematik.serviceAccountEmailAddress` with
      `gematik.tiSim.serviceAccountEmailAddress`.
- Added separate values, Secret, CronJob, OTLP exporter, etc. for TI-SIEM.
- Any OPA status update log containing error codes will have severity 'error'
  set.
- Any log from ZETA guard with severity 'error' or 'fatal' is exported to
  TI-SIM.
- Repaired counter metric of detected attacks.
- Every log, metric and span passing through the telemetry-gateway receives the
  attribute `server.address` if missing.
- Updated OpenTelemetry collector to version 0.155.0
- Configured telemetry exporters with persistent storage for sending queues.
- updates OPA-Image to 1.19.0-static
- updates PostgreSQL-Image to postgresql:17.11-standard-trixie

#### fixed:

- with `telemetryGatewayEnabled: false`, OPA logged `status update failed, server
  replied with HTTP 403 Forbidden` once per bundle poll: an empty
  `status.service` is silently defaulted by OPA to the first configured
  service — in bundle mode the policy registry, which rejects the status POST.
  `status` and
  `decision_logs` are now rendered only with a sink, never with an empty
  `service`. Policy decisions were never affected.
- with `authserver.adminHostname` set, the Keycloak admin console was
  unreachable: `--hostname-admin` was passed without the `/auth` context path,
  so Keycloak served the console at `/auth/admin/` but redirected to `/admin/` —
  a path neither Keycloak nor the admin Ingress answers. Both hostname flags now
  carry `/auth`. Discovery and the token `iss` are unchanged.
- secure Keycloak admin passwords (containing spaces, `&`, `$`, `+`, `"` or
  backticks) now work in the authserver config
- telemetry-gateway crash-looped on fresh namespaces until the first
  token-renewer CronJob run: the `ti-siem-token` and `ti-sim-token` Secrets now
  always render `data.token` — a placeholder on first install, the live value
  carried forward via `lookup` afterwards — so the pod starts immediately and
  upgrades never drop the renewed tokens. On the first upgrade from the
  pre-split chart, the legacy `gematik-oidc-token` Secret seeds both new
  Secrets so exports keep working until the renewers run.
- cert-manager first-issuance deadlock on fresh namespaces: the chart now
  creates an explicit `Certificate` with
  `cert-manager.io/issue-temporary-certificate`, so the NIC can serve a
  temporary certificate while the real one is being issued (ingress-shim does
  not propagate that annotation, and the ACME HTTP-01 solver could never be
  reached through a TLS-less ingress).

  **Upgrade note for existing namespaces:** previous releases let ingress-shim
  create the `zeta-guard-tls` (and `zeta-guard-admin-tls`) Certificates from
  Ingress annotations, and helm refuses to manage such pre-existing objects
  (`invalid ownership metadata`). The chart handles this automatically: while
  a foreign Certificate exists it is skipped from the release (the existing
  object keeps serving and renewing TLS), and a one-shot
  `post-install`/`post-upgrade` hook Job adopts it into the release —
  including removing the stale `ownerReference`, without which ingress-shim
  would garbage-collect the object once the Ingress annotations are gone. The
  **next** helm operation then renders and manages the Certificate normally
  (adoption is metadata-only: the TLS Secret is untouched and no certificate
  is reissued). Should that operation report a server-side-apply field
  conflict (only possible if the old Certificate's spec drifted from the
  chart values), run it once with `helm upgrade --force-conflicts`.

  When installing with `--no-hooks`, perform the adoption manually before
  upgrading (repeat for `zeta-guard-admin-tls` if present):

  ```sh
  kubectl -n <ns> patch certificate zeta-guard-tls --type=json \
    -p='[{"op":"remove","path":"/metadata/ownerReferences"}]'
  kubectl -n <ns> annotate certificate zeta-guard-tls \
    meta.helm.sh/release-name=<release> meta.helm.sh/release-namespace=<ns>
  kubectl -n <ns> label certificate zeta-guard-tls app.kubernetes.io/managed-by=Helm
  ```
- non-constrained tls 1.3 ciphers (accept only
  `TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256`
  instead of all defaults) and GS-A_5322 compliance (disable
  `ssl_session_tickets`
  because we can't guarantee compliant STEK, and enable shared session cache)

#### removed

- all cpu limits in the chart defaults. They lead to issues with dropped
  connections
  during the time processes get “frozen” on quota exhaustion, and other knock-on
  effects.
- dead values `opa.workloadIdentityFederation.sts.{audience,tokenUrl,iamUrl,scope}` and
  `…gar.host` from schema/examples — never read by any template; the schema now rejects
  unknown `sts` keys.

### Release 1.2.3

#### added:

- New value `provisioningProcessor.provisioningContainerCaConfigMapRef` — a
  ConfigMap alternative to `provisioningContainerCaSecretRef` for the
  provisioning container registry CA (e.g. the CA bundle generated by
  OpenShift's custom PKI mechanism, which is published as a ConfigMap). Mutually
  exclusive with the Secret reference; the Secret takes precedence if both are
  set.
- New values `provisioningProcessor.extraEnv`,
  `provisioningProcessor.extraVolumes`
  and `provisioningProcessor.extraVolumeMounts` on the provisioning processor
  init container, letting operators mount the registry CA (or other material)
  from any source — Secret, ConfigMap, projected volume, CSI, etc.
- New value `provisioningProcessor.registryCredentialsSecretRef` — references an
  existing Secret (e.g. created from a SealedSecret) holding a username and
  token, wiring `PROVISIONING_CONTAINER_REGISTRY_USERNAME` /
  `PROVISIONING_CONTAINER_REGISTRY_TOKEN` into the init container so the
  provisioning container can be pulled from registries that do not allow
  anonymous access. Configurable key names via `usernameKey`/`tokenKey`
  (defaults `username`/`token`).

#### changed:

- updates OPA-Image to 1.18.2-static

#### fixed:

- `opa-token-renewer-cronjob` annotated the wrong Secret (`gematik-oidc-token`)
  with its `last-updated` timestamp instead of the Secret it actually patches
  (`opa-gcp-token`). With `set -euo pipefail` this aborted the run when
  `gematik-oidc-token` did not exist (e.g. `gematikConnectionEnabled: false`),
  marking the CronJob as failed even though the GAR token had been written
  successfully.

### Release 1.2.2

#### changed:

- VAU related bugfixes
- fixed: Now enforcing client and dpop key binding in smc-b token

### Release 1.2.1

#### changed:

- Update authserver to 1.2.2 with an important VAU related bugfix
  (Note: The authserver version is not a typo. In the 3rd digit release versions
  of the individual components of the helm chart may differ from the helm chart
  version.)
- OTEL config for pep (+spanmetrics). It now emits OTLP logs, traces, and
  metrics (in addition to nginx-otel defaults)
- New value `issuer` — emits the namespace-scoped `cert-manager.io/issuer`
  annotation on the master Ingress resources instead of
  `cert-manager.io/cluster-issuer`. Takes precedence over `clusterIssuer` when
  set. Lets operators who are not permitted to deploy cluster-scoped
  `ClusterIssuer` resources (governance/security policy) use a namespace-scoped
  cert-manager `Issuer`. Default `""` keeps the existing ClusterIssuer behavior.
- Updated OpenTelemetry collector to version 0.154.0 and added spanmetrics
  connector
- Updated metric `attack.detection.count` to count attack spans from all
  sources, instead of attack logs from only the authorization server

### Release 1.2.0

#### migration:

- **Keycloak version bumps require a deployment cutover.** Plain`helm upgrade`
  hangs when the new Keycloak version ships a different JGroups protocol
  version; mixed-version pods can't form a cluster. Liquibase migrations and
  Infinispan cache serialization can also clash across minor versions. Run one
  of the following before/during the upgrade:

  ```sh
  kubectl -n <namespace> delete deployment authserver   # then helm upgrade as usual
  # OR
  helm upgrade --force ...                              # delete + recreate as part of the upgrade
  ```

  Not needed for deploys that don't change the Keycloak image tag (config
  tweaks, label changes, resource bumps).

  NOTE: Once installations are in production this kind of update will be
  avoided / flanked
  with measurements supporting availability.

#### added:

- Added `include proxy_headers.conf;` to each `pep on;` location using
  `proxy_pass` in PEP
- New value `authserver.hsm.tokenSigning.failClosed` (default: `true`) — when
  HSM token signing is enabled, refuse software-key fallback if HSM is
  unreachable.
- configuration for application level db encryption (only for VAU based
  applications)
- New values `pepproxy.wellKnownResourceSuffix` (default: `/pep/`) and
  `authserver.wellKnownAuthServerPath` (default: `/`) make the path components
  of the `/.well-known/oauth-protected-resource` document configurable.
- Forward proxy support for all ZETA Guard components
    - Env vars set in all affected pods: `HTTP_PROXY`, `http_proxy`,
      `HTTPS_PROXY`, `https_proxy`, `NO_PROXY`, `no_proxy`, `ALL_PROXY`,
      `all_proxy`.
    - PEP (nginx): proxy vars propagated to worker processes via `env`
      directives in `nginx.conf`, picked up by the `reqwest` HTTP client at
      worker init.
- Enabled SIEM telemetry delivery to gematik by default
- Enabled metrics delivery to gematik
- Filter telemetry sent to gematik (incl. SIEM).
    - Drop all logs except logs about authorization server, HTTP proxy, policy
      engine, and resource server.
    - Drop all metrics about zeta-guard components.
    - Drop all spans except for HTTP server spans about requests to public
      endpoints of authorization server, HTTP proxy, policy engine, and resource
      server.

#### changed:

- Scope name validation in the Terraform authserver config (`pdp_scopes` and
  `audience_scope_name`) now allows periods (`.`).
- Updated OpenTelemetry collector to version 0.153.0.
- The terraform config step now removes all RSA key providers from the
  `zeta-guard` realm.
  Only ECC keys (ES256 / P-256) remain in the JWKS endpoint
  (`/auth/realms/zeta-guard/protocol/openid-connect/certs`). RSA keys that
  Keycloak creates automatically on realm initialization (e.g.
  `rsa-enc-generated`) are deleted unconditionally as part of every Terraform
  run.
- Copy existing OpenTelemetry attributes to `client.address`,
  `http.request.method`, `http.response.status_code`, `user_agent.original` und
  `server.address`. This is a workaround to fulfill A_27725 required until PEP
  adheres to OpenTelemetry semantic conventions 1.41.
- some APIs of the authserver now conform with gemSpec_ZETA 1.3.0 better but
  break compatibility with the client SDK 1.0.x . This affects OCSP for SMC-Bs
  audiences and some expected token content among other things (See
  keycloak-zeta release notes for more info)

#### removed:

- `authserver.provider.smcB.opa.enabled`, `…opa.failClosed`, and chart-root
  `opa.enabled` — OPA enforcement is now mandatory and always fail-closed.
  **Migration**: stale toggle values in override files are silently ignored
  after upgrade — OPA will start unconditionally and return
  `503 temporarily_unavailable` when unreachable. Remove the keys from values to
  avoid confusion.

#### known issues:

- TLS termination directly at the authserver and PEP does not yet fully conform
  to the spec. Therefore, this feature is *NOT PRODUCTION READY* yet.
  Termination at the ingress controller works as specified and is production
  ready.
- The authserver returns incorrect HTTP status codes for some denied tokens
  (some even return 500). These cases have been investigated, and no negative
  security implications have been identified. Some fixes for these issues depend
  on upstream pull requests.
- Expired clients are not automatically deleted yet. Additionally, clients are
  not removed when the maximum client limit per Telematik ID is reached.
- Request processing by the authserver may be slow under load. Remediation
  appears to be possible with a more powerful database (more memory, CPU, and
  connections).
- OCSP during token exchange does not yet support revoked issuer CAs and does
  not enforce the same TSP for the OCSP signer and the certificate issuer.
- Token signature keys do not yet support automatic rotation.
- Some PEP response codes for denied requests do not match the specification.
- Impossible/no travel is detected (and denied), but sessions are not
  invalidated.
- Telemetry delivery to gematik has some limitations regarding the exact fields
  that are delivered. Delivery from the resource server is passed on correctly,
  however.
- Some security KPIs are missing.
- Caching, ETags, etc., do not work yet.
- Rate limiting can be configured and works. However, communication to the
  client via headers does not work yet.

### Release 1.0.1

#### added:

- configuration for application level db encryption (only for VAU based
  applications)

#### changed:

- When using ASL `pepproxy.nginxConf.locations` are now by default not public
  anymore (nginx directive `deny all;`). This makes misconfiguration harder. In
  case there are locations that should be reachable without using ASL, you will
  now need to add `satisfy all; allow all;` to that location for it to be
  reachable. Make sure this is permitted by your spec.
- session affinity is cookie-based now (zeta-route), instead of relying on
  x-forwarded-for header from downstream

#### removed

- `zeta-guard.sessionAffinity`, it is always enabled now (NIC)

### Release 1.0.0

#### added:

- Egress NetworkPolicies (`networkPolicy.enabled`, default: `false`). When
  enabled, each ZETA
  Guard pod gets a `NetworkPolicy` (egress-only) that restricts outbound traffic
  to explicitly configured IP blocks.
- hsmsim: Allow mounting certs from secret, remove persistent mode (unused)
- ingress: Add `zeta-guard.nginxIngressHsm`. If true (and
  `zeta-guard.nginxIngressEnabled`),
  don't define `tls` on master ingress. This allows to use the ossl_hsm provider
  (controller image `ngx_pep/nginx-ingress` contains it), and inject custom TLS
  configuration.
- Keycloak Admin REST API protection via a dedicated admin hostname
  (`authserver.adminHostname`). When set:
    - The NGINX PEP proxy blocks `GET /auth/admin/*` on the main hostname with
      `403 Forbidden`, without any ingress-controller-specific annotations.
      Works with F5 NIC, standard nginx-ingress, OpenShift Routes, GKE Ingress,
      and others.
    - A separate `zeta-guard-admin` (master) + `zeta-guard-admin-minion` Ingress
      pair is created for the admin hostname, routing `/auth` directly to the
      authserver (no PEP token required).
        - The `/auth` path entry is removed from the main-hostname minion
          ingress;
          `/auth` reaches the PEP proxy via the existing `/` catch-all.
        - Keycloak's `--hostname-admin` flag is set automatically, keeping the
          Admin
          Console reachable exclusively via the admin hostname.
- New Terraform variable `audience` (default `""`). When non-empty, overrides
  the audience value embedded in access tokens by the audience mapper. Required
  when
  `keycloak_url` points to a separate admin hostname (so the audience stays tied
  to the main public hostname, not the admin hostname).
- `zeta-guard.pepproxy.nginxConf.poppValidity` to configure PoPP validity (fixed
  duration since iat or "quarter" mode — valid within current quarter)
- New value `provisioningProcessor.provisioningContainerCaSecretRef` to provide
  the CA certificate of the provisioning container registry as a Kubernetes
  Secret reference (mounted as a file). This avoids the kernel `ARG_MAX` limit
  that can be hit when passing large certificate chains as environment
  variables.
- New value `provisioningProcessor.provisioningContainer` to configure a custom
  registry mirror for the provisioning data image.
- New Terraform variable `audience_scope_name` (default `"zero:audience"`) to
  allow renaming the audience scope for environments that use a different scope
  naming convention. Set in the stage tfvars file:
  ```hcl
  audience_scope_name = "custom:audience"
  ```
- Dedicated ServiceAccount (`automountServiceAccountToken: false`) for
  authserver, PEP-Proxy, infinispan-external, exauthsim, test-driver, and
  tiger-proxy
- PodDisruptionBudget (disabled by default) for authserver,
  infinispan-external, exauthsim, test-driver, and tiger-proxy
- Configurable pod and container security contexts for all workloads; defaults
  include `seccompProfile: RuntimeDefault` and least-privilege container
  settings
- Configurable resources for authserver keycloak-build init container
  (`authserver.initContainer.resources`)
- Configurable probe thresholds for authserver liveness, readiness, and startup
  probes (`authserver.probes`)
- Configurable CloudNativePG database connection (`cloudnativeDbUrl`,
  `cloudnativeDbSecretName`, `cloudnativeDbSchema`)
- Configurable container security context for HSM-Sim and authserver HSM
- HSM-backed JWT token signing (`authserver.hsm.tokenSigning.enabled/keyId`) —
  access, ID, and refresh tokens signed with ES256 via HSM
- Terraform automation for HSM KeyProvider registration and software signing key
  cleanup. New tfvars to enable and configure HSM-backed token signing
- HSM status displayed in Helm NOTES output (hsm, hsm-tls, hsm-token-sign)
- Values schema (`values.schema.json`) extended with reusable `$defs` for
  `K8sServiceAccount`, `K8sPodDisruptionBudget`, and `K8sPodSecurityContext`
- Rename value of audience claim used in generateIdToken renamed from
  `zeta-guard.gematik.clientId` to `zeta-guard.gematik.IdTokenAudience`
- The Authserver (Keycloak) will export its logs to telemetry-gateway
- PDP (OPA) will export its decision logs and status updates to
  telemetry-gateway
- OPA simulation will export its decision logs and status updates to
  telemetry-gateway
- PEP (nginx) will export its logs to telemetry-gateway

#### changed:

- Authserver container resources moved from `authserver.resources` to
  `authserver.container.resources`
- Removed erroneous pod-level `resources` blocks in authserver and PEP-Proxy
  deployments (were rendered twice)
- Authserver KC_DB_URL in cloudnative mode is no longer hardcoded
- Infinispan-external: image and container security context are now configurable
  (previously hardcoded)
- Tiger-proxy nginx sidecar: image template aligned with popp-mocks (supports
  optional registry prefix), `imagePullPolicy` added
- opa image is now configurable in the same way as all the other images
- `main.tf` and `providers.tf` are now generated dynamically from templates
  and gitignored; the backend block and Kubernetes provider are selected based
  on `use_kubernetes`. When `use_kubernetes = false`, neither the
  `hashicorp/kubernetes` required provider nor the `provider "kubernetes"`
  block are emitted, so Terraform no longer requires the Kubernetes provider
  in local/non-cluster mode.
- Updated OpenTelemetry collector to version 0.151.0.
- Authserver (Keycloak) will export traces as intended
- PDP (OPA) will export traces regardless of policy source
- Ingress TLS hardened to ECDSA-only: cert-manager now issues ECDSA P-256
  certificates for the master ingress (`cert-manager.io/private-key-algorithm:
  ECDSA`, `private-key-size: 256`); RSA cipher suites removed from
  `ssl-ciphers` and `@SECLEVEL=3` enforced; `brainpoolP512r1` added to
  `ssl-ecdh-curve`
- New value `nginx-ingress.controller.pod.annotations.config-rev` to force a
  NIC pod restart on TLS/HSM config changes.

### Release 0.5.3

#### changed:

- authserver 0.5.1
- hsm_sim 0.5.0

### Release 0.5.2

#### added:

- authserver hsm support (TLS)
- upgrade cert-manager v1.20.1
- hsm_sim 0.5.0 disabled by default

### Release 0.5.1

#### added:

- pep hsm support (TLS)

### Release 0.5.0

#### added:

- Description and examples for more or less all values in
  `charts/zeta-guard/values.schema.json`
- Support configuration of OCSP stapling for ASL
- Option to enable or disable no-travel enforcement
- Option to deploy hsm proxy simulator for the test setup
- Provisioning Processor (run in sidecars) that downloads the provisioning
  container from gematik and derives the trust anchors from it.
- Terraform configuration now supports Kubernetes and local operating modes. Set
  `use_kubernetes = true` (default) to store state in a K8s Secret and fetch
  credentials from the cluster, or `use_kubernetes = false` to use a local state
  file and explicit credentials.
  See [ZETA Guard Quickstart – PDP konfigurieren](../../Anleitungen/ZETA_Guard_Quickstart.md#2-pdp-konfigurieren).
- Terraform variable validations for `keycloak_namespace`, `keycloak_url`,
  `pdp_scopes`, and a cross-variable check that credentials are provided in
  local mode

#### changed:

- Replaced OpenShift Route (`openshiftRoute`) with Ingress-based TLS support (
  `openshiftIngress`). The custom `openshift-route.yaml` template has been
  removed. Migrate from `openshiftRoute.enabled` / `openshiftRoute.host` /
  `openshiftRoute.issuer` to `openshiftIngress.enabled` +
  `openshiftIngress.certName`. This works with OpenShift's Ingress-to-Route
  controller and creates edge-terminated routes with TLS redirect.
- Testdriver ingress is now configurable: added `ingressEnabled`,
  `nginxIngressEnabled`, and `openshiftIngress` toggles to the testdriver
  subchart.
- Fixed configuration of telemetry-collector in `local-test/values.local.yaml`.
- Fixed erroneous TLS configuration for telemetry-gateway.
- You can now provide your own secrets to the zeta-guard sub chart instead of
  having them created.
- Make it optional for the chart to deploy secrets. It's now possible to
  reference existing secrets.
- `managePolicies.sh` now uses the Keycloak REST API (`curl`+`jq`) instead of
  `kubectl exec` + `kcadm.sh` into the Keycloak pod. No Java or Keycloak CLI
  installation required.
- `main.tf` is now generated dynamically from templates and gitignored; the
  backend block is selected based on `use_kubernetes`
- Keycloak admin username and password are resolved dynamically in both the
  Terraform provider and the policy management script
- `keycloak_password` and `keycloak_username` are now both marked `sensitive` in
  Terraform variables
- Keycloak provider version constraint updated to `>= 5.7.0`
- Updated OpenTelemetry collector to version 0.149.0.

### Release 0.4.1

#### added:

- Configurable authserver DB connection pool and HTTP thread pool
- Configurable resource limits and requests

#### changed:

- Updated OPA and NGINX-Ingress

#### removed:

- Removed log-collector component

### Release 0.4.0

#### added:

- Support for container image digests in compound `image` values
- Support for custom affinities, labels, pod annotations, and tolerances
- Support for individual security context per pod
- Support for OpenShift compatibility
- OPA simulation support
- Enabled telemetry delivery to gematik by default
- Configurable replica counts
- PEP sticky sessions for multi-replica deployments
- Support for external Infinispan

#### changed:

- `GENESIS_HASH` and `SMCB_HASHING_PEPPER` are now provided exclusively via
  Kubernetes Secrets and are no longer configured directly in the template file.
  These values must be present in the respective values.yaml during the initial
  deployment; for upgrades, existing Secrets are retained.
- For external database configurations, both the Keycloak database username and
  password are now expected as keys within the same Kubernetes Secret (
  `authserverDb.kcDbSecretName`).
- Charts have been tested with RedHats local OpenShift testplatform, CodeReady
  Containers (CRC) with standard pod security `restricted-v2`.
- It is now possible to set the `securityContext` on a per-pod basis via Helm
  values.
- Support for lists of image pull secrets and aligned values with Kubernetes
  syntax
- Database modes: only `cloudnative` (CloudNativePG) and `external` are
  supported. Use a single cluster-wide CloudNativePG operator.
- `opa.image` is now a string value instead of a compound value.
- Container images of CronJobs and nginx-prometheus-exporter are now
  configurable.
- Aligned values for image pull policies with Kubernetes syntax.
- Updated OpenTelemetry collector to version 0.147.0.
- Updated OpenPolicyAgent to version 1.14.0-static.
- **BREAKING CHANGE** Pod selectors now use Kubernetes' well-known labels
- Configurable smc-b keystore
- The chart's Ingresses have become optional, and you can configure their
  annotations.
- `nginx-ingress.enabled` has been replaced by `nginxIngressEnabled`.
- k8sattributes processor deactivated for log-collector and telemetry-gateway
- Restricted log collection to OPA pods and containers.

#### removed:

- Support for Bitnami PostgreSQL subchart removed.
- Support for Zalando Postgres Operator removed (`databaseMode: operator` no
  longer available).
- Unused value `global.registry`
- Labels containing container image tags

### Release 0.3.2

#### changed

- authserver-version

### Release 0.3.1

#### added

- websocket support

### Release 0.3.0

#### added:

- added support for postgres operator by documentation and makefile; also in
  local test setup
- telemetry-gateway can redact known kinds of secrets and personal information
  from logs, metrics, and traces
- Mergeable Ingress (F5 NIC: master + minions)

#### changed:

- Helm 4 required; Kubernetes >= 1.25;
- TLS defaults hardened (protocols, ciphers, HSTS)
- **BREAKING CHANGE**. We changed the ingress to F5 nginx-ingress NIC
  mergeable (master + minions).
  If you were using the original community ingress-nginx from the ZETA umbrella
  chart,
  delete the cluster-scoped IngressClass and ValidatingWebhookConfiguration, and
  remove the
  associated Deployment/Services/Lease in your target namespace before deploying
  the new
  version. For example (replace NAMESPACE and STAGE):
  ```shell
  # cluster-scoped admission webhook (community ingress-nginx)
  kubectl delete validatingwebhookconfiguration zeta-testenv-STAGE-ingress-nginx-admission --ignore-not-found

  # namespaced community controller objects
  kubectl -n NAMESPACE delete deploy zeta-testenv-STAGE-ingress-nginx-controller --ignore-not-found
  kubectl -n NAMESPACE delete svc zeta-testenv-STAGE-ingress-nginx-controller --ignore-not-found
  kubectl -n NAMESPACE delete svc zeta-testenv-STAGE-ingress-nginx-controller-admission --ignore-not-found
  kubectl -n NAMESPACE delete lease zeta-testenv-STAGE-ingress-nginx-leader --ignore-not-found

  # cluster-scoped IngressClass used by the old controller
  kubectl delete ingressclass nginx-STAGE --ignore-not-found
  ```
  If Helm fails with lease ownership/validation errors during upgrade:
    - Adopt the existing Lease into the release:
      ```shell
      kubectl -n NAMESPACE annotate lease zeta-testenv-STAGE-nginx-ingress-leader-election meta.helm.sh/release-name=zeta-testenv-STAGE --overwrite
      kubectl -n NAMESPACE annotate lease zeta-testenv-STAGE-nginx-ingress-leader-election meta.helm.sh/release-namespace=NAMESPACE --overwrite
      kubectl -n NAMESPACE label lease zeta-testenv-STAGE-nginx-ingress-leader-election app.kubernetes.io/managed-by=Helm --overwrite
      ```
    - Or delete the Lease and redeploy:
      ```shell
      kubectl -n NAMESPACE delete lease zeta-testenv-STAGE-nginx-ingress-leader-election
      ```

  Notes:
    - Stray community ingress-nginx ValidatingWebhookConfigurations from other
      environments can block Ingress
      applies cluster-wide if their admission Service has no endpoints. Remove
      unused
      `*-ingress-nginx-admission` webhooks (or temporarily set
      `failurePolicy: Ignore`) before deploying.
    - hardened security context for all components

### Release 0.2.8

#### changed:

- authserver and testdriver/exauthsim now have separate keystores/truststores.
  This chart now includes an RU based truststore for the authserver. For the
  testdriver/exauthsim you still need to bring your own cert&key.
- The values for the SMCB keystore have changed slightly. Now they are
  `smcb_keystore.keystore` and `smcb_keystore.password` with the same semantics.
  No changes are needed when using the makefile for the test setup.

### Release 0.2.7

#### added:

- ability to configure external DBs. See helm values authserverDb.* in
  zeta-guard subchart
- improvements for better compliance with some kubernetes security policies

#### changed:

- Makefile: streamlined stage/namespace/values selection; safer templating;
  clearer help
- Enforce admin-password of Authserver on initial deployment

### Release 0.2.6

#### added:

- config for ASL test mode
- improved Betriebsdatenlieferung

#### changed:

- updated versions of several subcomponents

### Release 0.2.5

#### changed:

- fix missing opa service account
- fix popp token config

### Release 0.2.4

#### added:

- missing file(s) for local deployments

#### changed:

- minor doc improvements
- updated individual components to their newes versions
- functional userdata and clientdata headers (beware clientdata schema is still
  subject to change)

### Release 0.2.0

#### added:

- bundling functionality of milestone 2 incl client registration, smcb token
  exchange
- public release of test setup

### Release 0.1.3

#### added:

- Helm chart for the prototype of ZETA Guard added
