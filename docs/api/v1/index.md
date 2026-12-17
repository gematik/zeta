# ZETA API v2.0.0-draft

## Dokumenten- und Versionsübersicht

|                               |                                   |
| ----------------------------- | --------------------------------- |
| Dokumenttitel                 | ZETA API v2.0.0-draft             |
| Dokumentversion               | 2.0.0-draft                       |
| Stand                         | 08.12.2026                        |
| Status                        | Draft                             |
| Verantwortlich                | gematik                           |
| Gültigkeitsbereich            | ZETA Guard API, ZETA Stufe 2      |
| Spezifikationsgrundlage       | gemSpec_ZETA 2.0.0_CC2 (r1800574) |

---

### Docker-Image Referenzen

Die ZETA Komponenten werden als OCI-konforme Container Images in der ZETA Artifact Registry bereitgestellt.  

<details>
<summary>Details anzeigen</summary>

Repository DCR: [europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr](https://europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr)

Repository HELM: [europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-helm](https://europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-helm)

#### ZETA Guard Images

- PEP (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/ngx_pep)
- PDP (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/keycloak-zeta)
- Provisioning Processor (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/provisioning-processor)
- Nginx Ingress (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/nginx-ingress)
- Nginx-Prometheus-Exporter (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/nginx-prometheus-exporter)
- Open Policy Agent (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/opa)
- Postgres (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/postgres)
- Telemetry Gateway (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/zeta-telemetry-gateway)

#### Test Images

- Tiger-Testsuite (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/tiger-testsuite)
- Testfachdienst (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/testfachdienst)
- HSM Proxy Simulator (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/hsm_sim)
- Zeta-Tigerproxy (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/testproxy)
- Zeta TLS Test Tool (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/zeta-tls-test-tool-service)
- Cert Validation Mock (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/zeta-cert-validation-mock)
- PoPP Token Generator (europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-dcr/popp-token-generator)

</details>

---

## 1. Einführung

Die ZETA API beschreibt die Interaktion eines ZETA-Clients mit der ZETA Guard-Infrastruktur. Dabei werden stationäre Clients (z. B. Arbeitsplatz- oder Serversysteme), mobile Clients (z. B. mobile Endgeräte mit iOS oder Android Betriebssystemen) sowie die direkte Dienst-zu-Dienst (Backend-to-Backend) Kommunikation abgedeckt.

Unabhängig von der jeweiligen Client-Plattform stellt die ZETA API Mechanismen bereit, um:

- Eine initiale Vertrauensbeziehung zwischen Client und ZETA-Infrastruktur aufzubauen (Trust Establishment via Dynamic Client Registration),
- Den Sicherheits- und Integritätszustand eines Clients kryptografisch zu bewerten (Attestation & Posture-Erhebung unter Verwendung von Apple App Attest, Android Key Attestation und Play Integrity Token oder Software-Fallback; ab ZETA Stufe 3 zusätzlich TPM 2.0),
- Den Zugriff auf ZETA-geschützte Dienste über Token-basierte Verfahren (OAuth 2.0 Token Exchange, Authorization Code Flow oder JWT-Bearer-Grant mit DPoP-Bindung und optionaler Verschlüsselung über den ZETA/ASL-Kanal) zu authentifizieren und zu autorisieren,
- Sessions zu erneuern (Refresh Token) und bei der Abmeldung serverseitig zu beenden (Token Revocation).

### Umfang: ZETA Stufe 2

Dieses Dokument beschreibt die ZETA API für ZETA Stufe 2 nach gemSpec_ZETA 2.0.0_CC2. Folgende Funktionen sind nicht Teil von ZETA Stufe 2; sie sind für ZETA Stufe 3 vorgesehen und in diesem Dokument mit „ab ZETA Stufe 3“ gekennzeichnet:

- TPM-Attestierung stationärer Clients mit dem ZETA Attestation Service (ZAS), einschließlich `POST /register/verify`,
- Fast-Path-Registrierung über einen anderen ZETA Guard mit dem ZETA Attestation Token (`zeta_attestation_token`) dieses Guards,
- Schlüssel-Rollover des Client Instance Key,
- Dienst-zu-Dienst-Kommunikation zwischen Anbietern über Workload Identity Federation,
- Terminierung von ZETA/ASL am Resource Server (`zeta_asl_use: required_passthrough`),
- maschinenlesbare Ablehnungsgründe (`denial_reason`) und das Application Authorization Backend,
- die Wiederherstellungsverfahren WV3 und WV4 der E-Mail-Bindung (in ZETA Stufe 2: WV1 und WV2).

Schemas und Abbildungen enthalten Elemente dieser Funktionen, z. B. `attestation_type: tpm` und `zeta_attestation_token`. Sie gelten erst ab ZETA Stufe 3, auch wo sie nicht einzeln gekennzeichnet sind. In ZETA Stufe 2 lehnt der Authorization Server eine Registrierung mit `attestation_type` `tpm` oder `zeta_attestation_token` mit `400 invalid_attestation` ab.

---

## 2. Voraussetzungen & Basiswissen (Trust Anchor, VSDM2)

Bevor ein ZETA-Client erfolgreich mit einem Resource Server kommunizieren kann, müssen folgende Voraussetzungen und informationelle Grundlagen erfüllt sein:

1. **FQDN des Resource Servers**: Der vollqualifizierte Domänenname (Fully Qualified Domain Name, FQDN) der geschützten Schnittstelle wird vom Client benötigt, um den initialen Discovery-Prozess zu starten.
2. **Trust Anchor Informationen (`roots.json`)**: Die Datei [roots.json](https://download.tsl.ti-dienste.de/ECC/ROOT-CA/roots.json) dient dem Client als lokaler Vertrauensanker, um die Vertrauenskette beim Aufbau einer ZETA/ASL-Verbindung zu validieren. Diese Datei muss wöchentlich aktualisiert werden.
3. **Konnektor und SMC-B**: Bei stationären Clients im Leistungserbringer-Umfeld wird zur Authentifizierung der Institution ein SMC-B-Institutionszertifikat sowie die Schnittstelle des Konnektors oder TI-Gateways benötigt.
4. **VSDM2 (Versichertenstammdatenmanagement 2.0)**: Für fachspezifische Anfragen an einen VSDM2-Resource-Server übergibt der Fach-Client ein gültiges **PoPP-Token** (Proof of Patient Presence) im HTTP-Header `PoPP`. Der PEP HTTP Proxy prüft es (fehlt es an einer Route, die es verlangt: `400`; ungültig: `403`) und reicht seinen Inhalt im Header `zeta-popp-token-content` an den Resource Server weiter.
5. **Zeitbezug**: Alle vom Client signierten Artefakte tragen Zeitstempel, die der Authorization Server gegen seine eigene Uhr prüft. Der Client muss die Serverzeit ermitteln und verwenden — siehe [Zeitsynchronisation und Serverzeit-Offset](#zeitsynchronisation-und-serverzeit-offset).

### Zeitsynchronisation und Serverzeit-Offset

Der Authorization Server (AuthS) prüft die Zeitstempel **aller** vom Client signierten Artefakte (`iat`, `exp` und `nbf` in Client Assertion, DPoP-Proof und Subject Token) gegen seine **eigene** Uhr. Die dabei tolerierten Abweichungen sind eng und clientseitig nicht konfigurierbar. Eine abweichende lokale Systemuhr — auf nicht domänengebundenen Windows-Arbeitsplätzen keine Seltenheit — führt deshalb zu HTTP `400`/`401`, obwohl Signatur, Schlüsselbindung und Attestierung korrekt sind.

**Regel (A_30230):** Ein ZETA-Client MUSS die Zeitstempel (`iat`, `exp`, `nbf`) aller Artefakte, die er gegenüber dem ZETA Guard signiert, aus der Uhr des Authorization Servers ableiten und DARF dafür die lokale Systemzeit NICHT ohne Ausgleich verwenden.

*Empfehlung (nicht normativ):* Eine NTP-Synchronisation des Betriebssystems ist sinnvoll, ersetzt den Ausgleich aber nicht, da sie in der Einsatzumgebung des Leistungserbringers nicht durchsetzbar ist.

#### Ermittlung des Offsets

Jede HTTP-Antwort des ZETA Guard trägt einen `Date`-Header (RFC 9110, Abschnitt 6.6.1). Der Client bildet daraus einen Offset — vorzugsweise aus der Antwort auf `GET /nonce`, die dem `POST /token` ohnehin unmittelbar vorausgeht:

```text
offset      = Date-Header der Antwort (Unix-Zeit) − lokale Unix-Zeit beim Empfang der Antwort
serverNow() = lokale Unix-Zeit + offset
```

Sämtliche `iat`-, `exp`- und `nbf`-Werte werden anschließend aus `serverNow()` gebildet — nicht aus der Systemuhr.

Hinweise zur Umsetzung:

- Empfehlung (nicht normativ): Für die Zeitspanne zwischen Offset-Ermittlung und Signatur eine monotone Uhr verwenden, damit ein NTP-Sprung oder eine Zeitumstellung den Offset nicht verfälscht.
- Der `Date`-Header hat eine Auflösung von einer Sekunde; zusammen mit der halben Round-Trip-Zeit verbleibt eine Restunsicherheit von deutlich unter einer Sekunde. Gegenüber den vom AuthS tolerierten Abweichungen ist das unkritisch.
- Der Client MUSS den Offset bei jedem Abruf einer Nonce (`GET /nonce`) neu bestimmen und DARF ihn NICHT über einen Neustart des ZETA Clients hinaus speichern.
- Empfängt der Client eine Fehlerantwort, für die die Wiederholungsregel W1 gilt (siehe [8.2 API Fehler-Tabelle & Troubleshooting](#82-api-fehler-tabelle--troubleshooting)), bestimmt er den Offset aus dem `Date`-Header dieser Fehlerantwort neu, holt bei Abläufen mit Nonce eine neue Nonce, erzeugt alle signierten Artefakte neu und wiederholt die Anfrage einmal, bevor er den Fehler an das Primärsystem meldet.

**Prüfgrenzen des AuthS** (gemSpec_ZETA, bezogen auf die Uhr des AuthS):

| Artefakt | Prüfung des AuthS | Quelle |
| ---------- | ------------------- | -------- |
| Client Assertion | `exp` nicht überschritten und höchstens 120 s in der Zukunft (60 s Lebensdauer zuzüglich 60 s Uhrentoleranz). Bis zum Stichtag nach A_30193 nimmt der AuthS am Token-, PAR- und Revocation-Endpunkt eine Assertion, die nur gegen diese Grenze verstößt, an und protokolliert den Verstoß. | A_30834 |
| SM(C)-B Subject Token | `exp` nicht überschritten, `iat` höchstens 60 s in der Zukunft, `exp − iat` höchstens 300 s (bis zum Stichtag nach A_30193 wird ein Verstoß nur gegen die 300-s-Grenze protokolliert, nicht abgelehnt) | A_30643 |
| DPoP Proof | `iat` innerhalb des Zeitfensters des AuthS; die Spezifikation beziffert das Fenster nicht | T03 in [8.2](#82-api-fehler-tabelle--troubleshooting) |

Weil das Fenster für den DPoP Proof nicht festgelegt ist, kann der Client die zulässige Abweichung seiner Uhr nicht ableiten. Ein zuverlässiger Betrieb ist deshalb nur über die Offset-Korrektur erreichbar (A_30230).

### Ablauf Übersicht (alle ZETA Clients)

Unabhängig von Plattform und Attestierungsverfahren durchläuft jeder ZETA-Client dieselben Phasen. Die konkreten Nachrichten und Nachweise unterscheiden sich je nach Client-Typ; die Phasen und ihre Reihenfolge bleiben gleich:

1. **[ ] Discovery**: Ausgehend vom FQDN des Resource Servers lädt der Client die PEP-Metadaten (`GET /.well-known/oauth-protected-resource`) und daraus die PDP-Metadaten mit den Endpunkten des Authorization Servers ([Kapitel 3](#3-discovery-und-konfiguration)).

2. **[ ] Vertrauensanker einbinden**: Die TI-Vertrauensanker-CA-Zertifikate (`roots.json`) werden lokal eingebunden. Stationäre Clients im Leistungserbringer-Umfeld lesen zusätzlich das SMC-B-Institutionszertifikat über den Konnektor bzw. das TI-Gateway aus.

3. **[ ] Keys generieren**: Der Client erzeugt seinen Client Instance Key (`PrK.Client.Sig` / `PuK.Client.Sig`) — je nach Plattform im TPM, in der Secure Enclave, im TEE / StrongBox oder als Software-Schlüssel.

4. **[ ] Dynamic Client Registration (DCR)**: Der Client registriert sich am ZETA Guard (`POST /register`) und weist dabei die Bindung des Client Instance Key an die Plattform nach. Die Registrierung liefert die `client_id`. Der Nachweis hängt vom Attestierungsverfahren ab (Apple Attestation Object, Android Key-Attestation-Kette oder nur JWK bei Software-Attestierung; ab ZETA Stufe 3 TPM-Challenge). Registrierungen mit `authorization_code` in `grant_types` (mobile Clients) beginnen im Status `pending_user_binding`; die Bindung an den Nutzer (TOFU-E-Mail-Bindung) folgt erst in Phase 5 nach der OIDC-Nutzerauthentisierung. Alle anderen Registrierungen beginnen im Status `registered`.

5. **[ ] Token beziehen**: Der Client bezieht am `token_endpoint` (`POST /token`) ein DPoP-gebundenes Access Token samt Refresh Token. Er authentisiert sich dabei mit einer Client Assertion (signiert mit `PrK.Client.Sig`, mit `client_statement`) und einem DPoP-Proof. Der Nachweis der Nutzer- bzw. Institutionsidentität unterscheidet sich:
   - *Stationäre Clients*: Token Exchange mit einem durch die SM(C)-B signierten Subject Token; zuvor wird eine frische Nonce über `GET /nonce` abgerufen ([Kapitel 4](#4-stationäre-clients-windows-linux-macos)).
   - *Mobile Clients*: OIDC Authorization Code Flow mit PAR und PKCE, bei dem der AuthS als Relying Party gegenüber dem sektoralen IDP auftritt ([Kapitel 5](#5-mobile-clients-android-ios-ipados)). Bei der ersten Anmeldung bestätigt der Nutzer dabei zusätzlich eine E-Mail-Adresse per OTP (TOFU), bevor volle Token ausgestellt werden.
   - *Clients ohne Nutzer-Identität*: JWT-Bearer-Grant mit einer selbst signierten Assertion ([Kapitel 6.1](#61-authentifizierung-ohne-nutzer-identität-jwt-bearer)).
   - *Backend-Dienste anderer Anbieter (ab ZETA Stufe 3)*: Token Exchange mit einem vom eigenen IDP ausgestellten JWT ([Kapitel 6.2](#62-dienst-zu-dienst-kommunikation-über-workload-identity-federation-ab-zeta-stufe-3)).

6. **[ ] Resource Server anfragen**: Das DPoP-gebundene Access Token wird im `Authorization`-Header zusammen mit einem neuen DPoP-Proof mitgesendet und die geschützte API des Resource Servers aufgerufen — optional über den verschlüsselten ZETA/ASL-Kanal ([Kapitel 7](#7-zugriff-auf-den-resource-server)).

7. **[ ] Session erneuern und beenden**: Läuft das Access Token ab, wird es über den Refresh Token erneuert ([7.5](#75-session-erneuern-refresh-token)); erst wenn auch dieser ungültig ist, wird Phase 5 wiederholt. Bei der Abmeldung widerruft der Client das Refresh Token am `revocation_endpoint` ([7.6](#76-abmeldung-token-revocation)). Eine erneute DCR ist nur bei Verlust des Client Instance Key oder einer Neuinstallation erforderlich.

| Phase | Stationär (Kapitel 4) | Mobil (Kapitel 5) | Ohne Nutzer-Identität (Kapitel 6.1) |
| ------- | ----------------------- | ------------------- | --------------------- |
| Schlüsselspeicher | Secure Enclave, TPM (ohne TPM-Attestierung) oder Software | Secure Enclave, TEE / StrongBox oder Software | wie stationär bzw. mobil |
| DCR-Nachweis | Apple Attestation Object oder JWK (ab ZETA Stufe 3 auch TPM-Challenge) | Apple Attestation Object, Android Key Attestation oder JWK | wie stationär bzw. mobil |
| Nutzerbindung (TOFU) | entfällt | E-Mail-Bindung per OTP nach der OIDC-Anmeldung | entfällt |
| Identitätsnachweis am `/token` | SM(C)-B-signiertes Subject Token | OIDC Authorization Code (sektoraler IDP) | keiner (nur Client-Identität und Posture) |
| Zugriff auf den RS | DPoP-gebundenes Access Token | DPoP-gebundenes Access Token | DPoP-gebundenes Access Token |

Die plattformspezifischen Details zu Schlüsselerzeugung, DCR und Token-Bezug beschreiben die Kapitel 4 (stationäre Clients), 5 (mobile Clients) und 6 (Clients ohne Nutzer-Identität, ab ZETA Stufe 3 Dienst-zu-Dienst). Zeitstempel in allen signierten Artefakten sind dabei stets aus der Serverzeit abzuleiten (siehe [Zeitsynchronisation und Serverzeit-Offset](#zeitsynchronisation-und-serverzeit-offset)).

*Hinweis: In den Abläufen und Beispielen werden mit dem Ziel der einfacheren Darstellung nur beispielhafte HTTP-Pfade für den Aufruf der ZETA Guard Endpunkte angegeben. Die echten Pfade werden vom ZETA Client per Service Discovery aus den Well-known-JSON-Dokumenten `/.well-known/oauth-protected-resource` und `/.well-known/oauth-authorization-server` ermittelt. Beispiel: `POST /register` wäre korrekt `POST <registration_endpoint>` mit dem Wert `registration_endpoint` aus `GET /.well-known/oauth-authorization-server`.*

*Hinweis: Eine Übersicht der verwendeten Schlüssel ist in [Kapitel 9](#9-schlüsselverwaltung) zu finden.*

---

## 3. Discovery und Konfiguration

In dieser Phase ermittelt der ZETA-Client dynamisch die Endpunkte und Konfigurationen der ZETA Guard-Infrastruktur (PEP HTTP Proxy und PDP Authorization Server).

### 3.1 Ablauf

Der Discovery-Ablauf ist für alle Client-Typen identisch und greift auf standardisierte `.well-known` Endpunkte zu:

1. Der Client sendet eine `GET`-Anfrage an `https://<authority>/.well-known/oauth-protected-resource` mit der Authority der Hauptressource R. Einen Rückfall auf andere Pfade gibt es nicht.
2. PEP antwortet mit Metadaten über unterstützte Token-Methoden und den zuständigen Authorization Server (PDP). Der Client vergleicht `resource` mit dem konfigurierten, nach RFC 3986 normalisierten Ressourcenbezeichner (A_30701 Nr. 2). Bei Abweichung oder einem anderen HTTP-Status als `200` (bei bedingtem Abruf auch `304`) verwirft er das Dokument.
3. Der Client fragt die detaillierten Authorization Server Metadaten (PDP) ab, um Endpunkte für Registrierung, Token-Bezug und Nonce-Generierung zu erhalten (URL-Bildung siehe [3.2.2](#322-get-well-knownoauth-authorization-server)). Er prüft:
   - `issuer` entspricht der URL aus `authorization_servers`, die er verwendet hat (RFC 8414 Abschnitt 3.3; Toleranz für einen abschließenden `/` bis zum Stichtag nach A_30193). Danach verwendet er den Wert von `issuer` aus dem Dokument.
   - Alle URLs in Feldern, deren Name auf `_endpoint` oder `_uri` endet (u. a. `token_endpoint`, `pushed_authorization_request_endpoint`, `registration_endpoint`, `revocation_endpoint`, `nonce_endpoint`, `openid_providers_endpoint`, `jwks_uri`), haben dieselbe Origin wie `issuer`.

   Schlägt eine Prüfung fehl, verwirft er beide Dokumente. Ohne gültige Dokumente sendet er keine Requests an Notification Service und Client Management (A_26681-03 Nr. 1); ohne AS-Dokument fehlen ihm zudem die Endpunkte des Authorization Servers. Für Notification Service und Client Management führt er keine Service Discovery durch (A_30703).
4. Der Client cacht beide Dokumente anhand der Header `ETag` und `Cache-Control` und validiert sie bei jedem Session-Start per `If-None-Match` (siehe [3.3](#33-caching-und-validierung-der-well-known-dokumente-etag-cache-control)).

Regel: A_30626 (gemSpec_ZETA 2.0.0_CC2, Kap. 5.4.2.6).

![Abbildung 1: Ablauf Service Discovery](../../../images/zeta-flows/Abb-ZETA-Service-Discovery.svg)

### 3.2 Endpunkt-Spezifikationen

#### 3.2.1 GET /.well-known/oauth-protected-resource

Gibt die Konfigurationsdetails des PEP für eine geschützte Ressource zurück (gemäß RFC 9728).

**Anfrage-Beispiel:**
*Request-Schema:* *Keines (kein Request-Body)*

```http
GET /.well-known/oauth-protected-resource HTTP/1.1
Host: api.example.com
Accept: application/json
```

**Antwort-Beispiel (200 OK):**
*Response-Schema: [opr-well-known.yaml](../../../src/schemas/opr-well-known.yaml)*

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: public, max-age=86400
ETag: "37b12-abc12345"

{
  "resource": "https://api.example.com/",
  "authorization_servers": [
    "https://auth.example.com/auth/realms/zeta-guard"
  ],
  "scopes_supported": [
    "vsdservice.read",
    "vsdservice.write"
  ],
  "bearer_methods_supported": [
    "header"
  ],
  "dpop_signing_alg_values_supported": [
    "ES256"
  ],
  "dpop_bound_access_tokens_required": true,
  "zeta_asl_use": "required",
  "api_versions_supported": [
    {
      "major_version": 1,
      "version": "1.3.0",
      "status": "stable",
      "documentation_uri": "https://gematik.de/docs/api/v1.3"
    }
  ]
}
```

---

#### 3.2.2 GET /.well-known/oauth-authorization-server

Gibt Metadaten und unterstützte Endpunkte des PDP Authorization Servers zurück (gemäß RFC 8414).

Das Dokument liegt nach RFC 8414 Abschnitt 3.1 unter `/.well-known/oauth-authorization-server`, gefolgt vom Pfad des `issuer` (Beispiel: `issuer` `https://auth.example.com/auth/realms/zeta-guard` → `https://auth.example.com/.well-known/oauth-authorization-server/auth/realms/zeta-guard`). Der Client bildet die URL aus dem ersten Eintrag von `authorization_servers` der Protected Resource Metadata. Bis zum Stichtag des Übergangs stellt der ZETA Guard dasselbe Dokument zusätzlich an der Host-Wurzel unter `/.well-known/oauth-authorization-server` bereit; antwortet er unter der URL nach RFC 8414 mit `404`, ruft der Client das Dokument einmal an der Host-Wurzel ab. Bis zum Stichtag gilt `issuer` auch dann als gleich, wenn er sich vom Eintrag in `authorization_servers` nur durch einen abschließenden `/` unterscheidet. `issuer` endet nicht auf `/`. Schnittstelle: [as-well-known.yaml](../../../src/openapi/as-well-known.yaml).

**Anfrage-Beispiel:**
*Request-Schema:* *Keines (kein Request-Body)*

```http
GET /.well-known/oauth-authorization-server/auth/realms/zeta-guard HTTP/1.1
Host: auth.example.com
Accept: application/json
```

**Antwort-Beispiel (200 OK):**
*Response-Schema: [as-well-known.yaml](../../../src/schemas/as-well-known.yaml)*

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: public, max-age=86400
ETag: "98d41-xyz98765"

{
  "issuer": "https://auth.example.com/auth/realms/zeta-guard",
  "authorization_endpoint": "https://auth.example.com/auth",
  "pushed_authorization_request_endpoint": "https://auth.example.com/par",
  "require_pushed_authorization_requests": true,
  "token_endpoint": "https://auth.example.com/token",
  "nonce_endpoint": "https://auth.example.com/nonce",
  "redirection_endpoint": "https://auth.example.com/redirect",
  "registration_endpoint": "https://auth.example.com/register",
  "revocation_endpoint": "https://auth.example.com/revoke",
  "jwks_uri": "https://auth.example.com/certs",
  "scopes_supported": [
    "vsdservice.read",
    "vsdservice.write"
  ],
  "response_types_supported": [
    "code"
  ],
  "grant_types_supported": [
    "urn:ietf:params:oauth:grant-type:token-exchange",
    "urn:ietf:params:oauth:grant-type:jwt-bearer",
    "refresh_token",
    "authorization_code"
  ],
  "token_endpoint_auth_methods_supported": [
    "private_key_jwt"
  ],
  "token_endpoint_auth_signing_alg_values_supported": [
    "ES256"
  ],
  "revocation_endpoint_auth_methods_supported": [
    "private_key_jwt"
  ],
  "revocation_endpoint_auth_signing_alg_values_supported": [
    "ES256"
  ],
  "code_challenge_methods_supported": [
    "S256"
  ],
  "dpop_signing_alg_values_supported": [
    "ES256"
  ],
  "zeta_client_assertion_aud": "issuer",
  "api_versions_supported": [
    {
      "major_version": 1,
      "version": "1.0.0",
      "status": "deprecated"
    },
    {
      "major_version": 2,
      "version": "2.0.0",
      "status": "stable"
    }
  ]
}
```

`api_versions_supported` nennt die unterstützten Vertragsversionen der Token-Ausstellung: Mit Contract v2 sendet der Client im Token Request den Parameter `resource` (RFC 8707), mit Contract v1 (Legacy) stattdessen `audience`; der Wert ist jeweils der Ressourcenbezeichner `resource` der Protected Resource Metadata. Neue Clients verwenden `resource`, sobald der Authorization Server Contract v2 angibt. Fehlt `zeta_asl_use`, gilt `not_supported` (siehe [7.3](#73-zetaasl-für-notification-service-client-management-und-authorization-server)). `zeta_client_assertion_aud` = `issuer` zeigt an, dass der Authorization Server seinen `issuer` als `aud` in Client Assertions annimmt; der Authorization Server gibt das Feld immer an. Am Token-, PAR- und Revocation-Endpunkt und in der assertion des Grants `jwt-bearer` setzt der Client `aud` = `issuer` nur dann, sonst die URL des Token-Endpunkts. An den Routen der selbstauthentisierenden Registrierung nach A_25659-02 Nr. 3 (`/register/{client_id}`, ab ZETA Stufe 3 `/zeta/rollover-nonce`) setzt er immer `issuer`, unabhängig vom Feld (A_30835, A_30836).

### 3.3 Caching und Validierung der Well-known-Dokumente (ETag, Cache-Control)

Beide Well-known-Dokumente werden vom ZETA Guard mit den HTTP-Headern `ETag` und `Cache-Control` ausgeliefert. Der ZETA Client führt die Service Discovery zu Beginn jeder Session durch, nutzt dabei aber den lokalen Cache, sodass die Dokumente in der Regel nicht erneut übertragen werden müssen.

**Verhalten des ZETA Guard:**

- Der `ETag`-Header ändert sich bei jeder inhaltlichen Änderung des Dokuments.
- Der `Cache-Control`-Header enthält `max-age`; der Wert überschreitet 86400 Sekunden (24 Stunden) nicht.
- Enthält die Anfrage den Header `If-None-Match` mit dem aktuellen `ETag`, antwortet der ZETA Guard mit `304 Not Modified` ohne Body. Die 304-Antwort enthält dieselben `ETag`- und `Cache-Control`-Header wie die zugehörige 200-Antwort.

**Verhalten des ZETA Client zu Beginn jeder Session:**

1. Liegt das Dokument im Cache vor und ist es gemäß `max-age` noch frisch, verwendet der Client das Dokument aus dem Cache ohne Anfrage an den ZETA Guard.
2. Ist das Dokument abgelaufen, wurde kein `Cache-Control`-Header geliefert oder enthält dieser `no-cache`, sendet der Client eine bedingte Anfrage mit `If-None-Match: <zuletzt erhaltener ETag>`.
   - `304 Not Modified`: Der Client verwendet das gecachte Dokument weiter. Die Frische wird anhand der Header der 304-Antwort neu bestimmt, d. h. `max-age` läuft ab dem Zeitpunkt der 304-Antwort erneut.
   - `200 OK`: Der Client ersetzt das gecachte Dokument und übernimmt `ETag` und `Cache-Control` der neuen Antwort.
3. Enthält `Cache-Control` die Direktive `no-store`, cacht der Client das Dokument nicht und lädt es bei jeder Session vollständig.
4. Unabhängig vom `Cache-Control`-Header validiert der Client das Dokument spätestens 24 Stunden nach dem letzten Abruf bzw. der letzten erfolgreichen Validierung erneut. Das gilt auch innerhalb einer laufenden Session.

Eine `404`-Antwort beim Zugriff auf eine geschützte Ressource führt **nicht** zu einer erneuten Service Discovery; sie wird unverändert an den Fach-Client durchgereicht (siehe [Kapitel 7](#7-zugriff-auf-den-resource-server)).

**Anfrage-Beispiel (bedingte Anfrage):**

```http
GET /.well-known/oauth-authorization-server/auth/realms/zeta-guard HTTP/1.1
Host: auth.example.com
Accept: application/json
If-None-Match: "98d41-xyz98765"
```

**Antwort-Beispiel (304 Not Modified):**

```http
HTTP/1.1 304 Not Modified
Cache-Control: public, max-age=86400
ETag: "98d41-xyz98765"
```

Die Header und die 304-Antwort sind in den OpenAPI-Beschreibungen [oauth-protected-resource-well-known.yaml](../../../src/openapi/oauth-protected-resource-well-known.yaml) und [as-well-known.yaml](../../../src/openapi/as-well-known.yaml) spezifiziert.

---

## 4. Stationäre Clients (Windows, Linux, macOS)

Die folgende Abbildung zeigt den Attestierungsablauf im Überblick und die Unterschiede je nach Betriebssystem:

![Abbildung 2: Attestierungsablauf nach Betriebssystem (Übersicht)](../../../images/zeta-flows/Abb-ZETA-Attestierungsablauf-nach-Betriebssystem.svg)

### Quick Start: Welches Kapitel betrifft mich?

| Ihr Client-Szenario | Attestation-Typ | Kapitel | Gilt ab (gemSpec_ZETA 2.0.0_CC2, Kap. 1.3) |
| --------------------- | ----------------- | --------- | -------- |
| Windows / Linux **mit** TPM 2.0 | TPM Hardware Attestation | [4.1](#41-windows-oder-linux-clients-mit-tpm-attestation-ab-zeta-stufe-3) | ZETA Stufe 3 |
| macOS **mit** Secure Enclave | Apple App Attest | [4.2](#42-macos-clients-mit-apple-app-attest-attestation) | ZETA Stufe 2 |
| Stationär **ohne** Hardware-Attestierung (in ZETA Stufe 2 alle Windows- und Linux-Clients) | Software Attestation | [4.3](#43-stationäre-clients-mit-rein-software-basierter-attestation) | ZETA Stufe 2 |

In ZETA Stufe 2 wählen Windows- und Linux-Clients die Software-Attestierung, auch wenn TPM und ZAS verfügbar sind (A_30617). Ein vorhandenes TPM nutzen sie trotzdem für den Client Instance Key ([4.3.1](#431-client-installation-und-schlüsselgenerierung)). Den Ablauf der Registrierung zeigt [Abbildung 3](#ablauf-der-registrierung-stationärer-clients) für alle stationären Clients gemeinsam, den Token Exchange beschreibt [4.4](#44-token-exchange-post-token).

#### Endpunkt-Übersicht (Stationäre Clients)

| Endpunkt | Methode | Zweck | Relevant für |
| ---------- | --------- | ------- | -------------- |
| `/.well-known/oauth-protected-resource` | GET | PEP-Metadaten und AuthS-Verweis abrufen | Alle Client-Typen |
| `/.well-known/oauth-authorization-server` + Pfad des `issuer` (RFC 8414; bis zum Stichtag auch an der Host-Wurzel) | GET | PDP-Endpunkte und Konfiguration abrufen | Alle Client-Typen |
| `/nonce` (`nonce_endpoint`) | GET | Frische Nonce für DCR, Token Exchange und JWT-Bearer-Grant abrufen; Antwort `text/plain`, Body nur die Nonce (A_28144-01) | Alle Client-Typen |
| `/register` | POST | Client-Registrierung starten (DCR) | Alle Client-Typen |
| `/register/verify` | POST | TPM ActivateCredential-Secret übermitteln | Nur TPM (4.1, ab ZETA Stufe 3) |
| `/token` | POST | Access Token per Token Exchange beziehen, per Refresh Token erneuern | Alle Client-Typen |
| `/revoke` (`revocation_endpoint`) | POST | Refresh Token bei der Abmeldung widerrufen | Alle Client-Typen |

#### Token-Lebenszyklus

| Token | Gültigkeit | Erneuerung | Bindung |
| ------- | ----------- | ------------ | --------- |
| **Access Token** | Vorgabe der Policy Engine, höchstens 3600 s; ohne Vorgabe 300 s | Über Refresh Token oder neuen Token Exchange | DPoP-gebunden (an `PuK.DPoP.Sig`, Claim `cnf.jkt`); `aud` = Ressourcenbezeichner |
| **Refresh Token** | Vorgabe der Policy Engine, höchstens 1 Tag; ohne Vorgabe 1 h | Einmalig einlösbar (Rotation bei Nutzung) | An `client_id` und den DPoP-Schlüssel der Session gebunden |
| **DPoP Proof** | Einmalig verwendbar (`jti`) | Jeder Request benötigt neuen Proof | An HTTP-Methode (`htm`) und URL (`htu`) gebunden; beim Token Exchange, Authorization Code und JWT-Bearer-Grant zusätzlich an die Nonce |
| **Nonce** | höchstens 300 s nach Ausgabe | Neuer `GET /nonce` Aufruf | Einmalig verwendbar; je Request genau eine Nonce in allen Artefakten |
| **ZETA Attestation Token** (`zeta_attestation_token`, ab ZETA Stufe 3) | Unbegrenzt | Neuausstellung mit den Token nach erfolgreicher Hardware-Attestierung am Token-Endpunkt | An `PuK.AK.Sig` gebunden; Einlösung im Fast-Path nonce-gebunden |

#### Bindung der `client_id` an Plattform und Attestierungsverfahren

Die Registrierung stellt eine durchgehende Kette her:

```text
client_id → jwks (PuK.Client.Sig) → signed_hash_puk_client_sig → PuK.AK.Sig → Hersteller-Root
```

Der AuthS prüft bei der DCR die Attestierungs-Evidence (Apple: App-Attest-Objekt gegen die Apple Root; Android: Key-Attestation-Kette gegen die Google Root; ab ZETA Stufe 3 TPM: EK-Kette und `ActivateCredential`) und die Bindung `PuK.AK.Sig ↔ PuK.Client.Sig`. Weil die Client Assertion am `/token`-Endpunkt mit `PrK.Client.Sig` signiert ist, authentisiert sie die `client_id` gegen genau diesen attestierten Schlüssel.

Damit diese Kette auch zur Laufzeit trägt, **pinnt** der AuthS bei erfolgreicher Registrierung folgende Attribute im Registrierungsdatensatz:

| Attribut | Bedeutung | Änderbar? |
| --- | --- | --- |
| `attestation_type` | nachgewiesenes Attestierungsverfahren | nein — nur per Neuregistrierung |
| `platform` | Plattform der Client-Instanz | nein |
| `product_id` | gematik-Produktbezeichner (vom Hersteller bei der gematik registriert) | nein |
| `ak_jkt` | RFC-7638-Thumbprint von `PuK.AK.Sig` | nein (entfällt bei `software`) |
| `client_key_binding` | Ergebnis des Besitznachweises für den Client Instance Key: `none` (kein Nachweis), `pop_static` (Selbstsignatur ohne Nonce, nur bis zum Stichtag nach A_30193), `pop` (Selbstsignatur mit Nonce), `tpm_certified` (ab ZETA Stufe 3) | nein |

Bei jedem Token Request mit Client Statement gilt: `client_statement.platform` und `client_statement.posture_type` **müssen** den gepinnten Werten entsprechen (sonst `401 invalid_client`), und die Posture-Evidence wird ausschließlich gegen `ak_jkt` geprüft — nie gegen einen im Request mitgelieferten Attestation Key. Andernfalls könnte eine software-attestierte Registrierung zur Laufzeit als hardware-attestiert auftreten und ein höheres Vertrauensniveau erlangen, als bei der Registrierung nachgewiesen wurde — oder umgekehrt ein TPM-Client mit manipuliertem Primärsystem als `software` auftreten und so die PCR-Prüfung umgehen, obwohl seine `product_id` in der Allowlist steht. Ein Client Statement mit `posture_type: tpm` lehnt der AuthS in ZETA Stufe 2 immer mit `401 invalid_client` ab, auch bei `binding_status: legacy_unpinned`.

Die `product_id` wird je Attestierungsverfahren unterschiedlich belegt: Bei Apple/Android gegen die attestierte App-Identität; ab ZETA Stufe 3 bei TPM darüber, dass der ZETA Attestation Service die Hersteller-Signatur des Primärsystems prüft und das Ergebnis samt Signer-Identität in PCR 23 misst — die Policy Engine vergleicht den gemessenen Signer mit dem für **diese** `product_id` bei der gematik registrierten Schlüssel. Bei Software-Attestierung bleibt sie eine unveränderliche, aber unbelegte Selbstauskunft.

**Übergangsregelung:** `attestation_type` und `ak_jkt` werden bei **jeder** Registrierung gepinnt — beide ergeben sich aus dem Request selbst (gewählter Schema-Zweig bzw. soeben verifizierter Attestation Key), es ist kein zusätzliches Client-Feld nötig. Nur `platform` und `product_id` sind im DCR-Request optional. Fehlt `platform`, leitet der AuthS sie aus `attestation_type` ab (`apple` → `apple`, `android` → `android`) und pinnt sie; ungepinnt bleibt sie bei `software`. Für `tpm` (ab ZETA Stufe 3) ist die Ableitung nicht eindeutig (`windows` oder `linux`); die Spezifikation legt dafür noch kein Verhalten fest. Fehlt `product_id`, bleibt sie ungepinnt (A_30186). `binding_status: legacy_unpinned` tragen ausschließlich Clients, die vor Einführung des Pinnings registriert wurden und für die der AuthS keinen `attestation_type` hält; nur für sie entfällt auch der `posture_type`-Abgleich. Der `binding_status` wird an die Policy Engine übergeben, sodass Policies beide Populationen unterscheiden können. Ein Datensatz mit `legacy_unpinned` wechselt nicht nach `pinned`: Der Client registriert sich neu (identitätsgebunden als Folgeregistrierung) und deregistriert danach die bisherige Registrierung (A_30193).

#### Ablauf der Registrierung stationärer Clients

Die Registrierung folgt für alle stationären Clients dem Ablauf in Abb-ZETA-DCR-für-stationäre-Clients (A_29375-01). Der Client implementiert den Zweig seines Attestierungsverfahrens. Die Schrittnummern in 4.2.2 und 4.3.2 beziehen sich auf diese Abbildung:

| Schritte | Zweig | Beschreibung | Gilt ab |
| --- | --- | --- | --- |
| (01)–(10) | Hardware-Attestierung Windows/Linux (TPM) | [4.1](#41-windows-oder-linux-clients-mit-tpm-attestation-ab-zeta-stufe-3) | ZETA Stufe 3 |
| (11)–(12) | Hardware-Attestierung macOS (Apple App Attest) | [4.2.2](#422-dynamic-client-registration-dcr) | ZETA Stufe 2 |
| (13) | Software-Attestierung | [4.3.2](#432-dynamic-client-registration-dcr) | ZETA Stufe 2 |
| (14)–(24) | Fast-Path mit `zeta_attestation_token` | [4.2.2](#422-dynamic-client-registration-dcr) | ZETA Stufe 3 |
| (25)–(27) | Abschluss: Pinning, Anlage des Clients, `201 Created` | alle Zweige | ZETA Stufe 2 |

Den Abruf der Nonce über `GET /nonce` vor `POST /register` zeigt die Abbildung nur im Fast-Path; er gehört auch zu den übrigen Zweigen (A_30190, A_30191).

![Abbildung 3: DCR für stationäre Clients](../../../images/zeta-flows/Abb-ZETA-DCR-für-stationäre-Clients.svg)

---

### 4.1 Windows oder Linux Clients mit TPM Attestation (ab ZETA Stufe 3)

> **Ab ZETA Stufe 3** — Die TPM-Attestierung mit dem ZETA Attestation Service (ZAS) ist nicht Teil von ZETA Stufe 2 (gemSpec_ZETA 2.0.0_CC2, Kap. 1.3). Die Kapitel 5.3.1.1.1, 5.3.1.2, 5.3.1.4.1 und 5.3.1.6.1 der Spezifikation enthalten dazu nur den Hinweis, dass der Ablauf mit TPM und ZAS für ZETA Stufe 3 vorgesehen ist.

In ZETA Stufe 2 gilt für Windows- und Linux-Clients:

- Sie verwenden die [Software-Attestierung](#43-stationäre-clients-mit-rein-software-basierter-attestation), auch wenn TPM und ZAS verfügbar sind (A_30617). Ein für den Client zugreifbares TPM nutzen sie für den Client Instance Key ([4.3.1](#431-client-installation-und-schlüsselgenerierung)).
- Der AuthS lehnt eine Registrierung mit `attestation_type: tpm` mit `400 invalid_attestation` ab (A_25644-02) und ein Client Statement mit `posture_type: tpm` mit `401 invalid_client` (A_30187).

Die TPM-Anteile von [Abbildung 3](#ablauf-der-registrierung-stationärer-clients) (Schritte (01)–(10)), der Endpunkt `POST /register/verify`, der Zweig `attestation_type: tpm` in [dcr-request.yaml](../../../src/schemas/dcr-request.yaml) sowie [dcr-response-202.yaml](../../../src/schemas/dcr-response-202.yaml), [verify-request.yaml](../../../src/schemas/verify-request.yaml) und [posture-tpm.yaml](../../../src/schemas/posture-tpm.yaml) gelten erst ab ZETA Stufe 3.

---

### 4.2 macOS Clients mit Apple App Attest Attestation

Unter macOS basiert der Vertrauensaufbau auf der **Secure Enclave** und dem **Apple App Attest Framework** (DeviceCheck). Das ZETA Client Primärsystem nutzt native macOS-APIs, um hardwaregebundene Schlüssel zu erzeugen und kryptografische Nachweise über die Geräteintegrität zu liefern.

#### 4.2.1 Client Installation und Schlüsselgenerierung

- *(01) Installation:* Der ZETA Client wird im User Space installiert.
- *(02)–(05) Client Instance Key:* Das langlebige Signatur-Schlüsselpaar (`PrK.Client.Sig` / `PuK.Client.Sig`) wird über `SecKeyCreateRandomKey` in der Secure Enclave erzeugt. Der private Schlüssel verlässt die Hardware nie; der Client erhält eine Key-Referenz (`keyId`).
- *(06)–(09) Attestation Key:* `DCAppAttestService.generateKey()` erzeugt das Schlüsselpaar `PrK.AK.Sig` / `PuK.AK.Sig` in der Secure Enclave; der Client erhält das Handle `keyId_AK`.
- *(10)–(16) Attestation Object:* Der Client übergibt `clientDataHash` = SHA-256(`PuK.Client.Sig`) an `attestKey`. Die Secure Enclave signiert, Apple prüft die Signatur und liefert das `apple_attestation_object` (CBOR mit X.509-Kette und Receipt). Die Nonce geht hier nicht ein.
- *(17)–(20) Selbstsignatur:* Der Client signiert mit `PrK.Client.Sig`. Die Abbildung zeigt die Legacy-Form über SHA-256(`PuK.Client.Sig`); mit Nonce bildet der Client `signed_hash_puk_client_sig` bei der Registrierung über SHA-256(`PuK.Client.Sig` ‖ nonce), siehe [4.2.2](#422-dynamic-client-registration-dcr).
- *Fallback (21)–(26):* Ist keine Secure Enclave oder App Attest nicht verfügbar (z. B. in virtualisierten Umgebungen), gilt die [Software-basierte Attestation](#43-stationäre-clients-mit-rein-software-basierter-attestation) (A_30480-01). Mit Secure Enclave erzeugt der Client `PrK.Client.Sig` trotzdem dort (21)–(24) (A_30481). Nur ohne Secure Enclave erzeugt er das Schlüsselpaar in Software und speichert `PrK.Client.Sig` verschlüsselt, nie im Klartext (25)–(26) (Tab-ZETA-Client-Keys, A_30482).

![Abbildung 4: Schlüsselgenerierung auf macOS](../../../images/zeta-flows/Abb-ZETA-Schlüsselgenerierung-Apple.svg)

#### 4.2.2 Dynamic Client Registration (DCR)

Die Registrierung für macOS Clients nutzt das `Apple Attestation Object`, um die Bindung des Client-Schlüssels an die Secure Enclave nachzuweisen. Die Schrittnummern beziehen sich auf [Abbildung 3](#ablauf-der-registrierung-stationärer-clients), Zweig „Hardware Attestation: macOS (Apple App Attest)“.

- **Verwendete Endpunkt-Pfade:** `GET /nonce`, `POST /register`
- *(11) POST /register:* Der Client sendet die Registrierungsanfrage mit `attestation_type: "apple"`, dem `apple_attestation_object` (CBOR, Base64; enthält `PuK.AK.Sig` im Blattzertifikat), `PuK.Client.Sig` in `jwks`, `platform`, `product_id`, `product_version`, `nonce` und `signed_hash_puk_client_sig`. Die `nonce` holt der Client vorher über `GET /nonce` (A_30190); `signed_hash_puk_client_sig` ist die Signatur mit `PrK.Client.Sig` über SHA-256(`PuK.Client.Sig` ‖ nonce). Ohne `nonce` gilt die Legacy-Form über SHA-256(`PuK.Client.Sig`) nur bis zum Stichtag nach A_30193. Der `clientDataHash` des Attestation Objects bleibt SHA-256(`PuK.Client.Sig`).
- *(12) Validierung:* Der AuthS prüft und verbraucht zuerst die `nonce` (A_30515), verifiziert das Apple Attestation Object gegen die Apple App Attest Root CA, entnimmt `PuK.AK.Sig` dem Blattzertifikat (`x5c[0]`) und prüft `signed_hash_puk_client_sig` mit `PuK.Client.Sig` (A_30627, A_29740-01).
- *(14)–(24) Alternativ — ZETA Attestation Token (ab ZETA Stufe 3):* Liegt bereits ein gültiges `zeta_attestation_token` aus einer früheren Attestierung an einem **anderen** ZETA Guard vor, kann dieses anstelle des Apple Attestation Objects vorgelegt werden (Fast-Path). Der Client sendet dann `zeta_attestation_token`, `PuK.Client.Sig`, `nonce` (aus `GET /nonce`), `signed_hash_puk_client_sig` über SHA-256(`PuK.Client.Sig` ‖ nonce) und `attestation_pop`, eine App-Attest-Assertion mit dem Attestation Key und `clientDataHash` = SHA-256(`PuK.Client.Sig` ‖ nonce); der ZAS ist nicht beteiligt. Der AuthS prüft Token, `nonce`, beide Signaturen und die Counter-Monotonie.
- *(25)–(27) Abschluss:* Der AuthS pinnt `attestation_type`, `platform`, `product_id` und `ak_jkt` (A_30186), legt den Client mit Status `registered` an (A_30709) und antwortet mit `201 Created {client_id}`.

##### 4.2.2.1 Dynamic Client Registration Request

- **Pfad:** gemäß [OAuth-Authorization-Server Well-known](../../../src/schemas/as-well-known.yaml) Discovery (z. B. `/register`)
*Request-Schema:* [dcr-request.yaml](../../../src/schemas/dcr-request.yaml) (Variante: Apple Attestation)

```http
POST /register HTTP/1.1
Host: auth.example.com
Content-Type: application/json
```

```json
{
  "attestation_type": "apple",
  "client_name": "ZETA macOS Praxisclient v2.1",
  "platform": "apple",
  "product_id": "gematik-example-ps-macos",
  "product_version": "2.1.0",
  "token_endpoint_auth_method": "private_key_jwt",
  "grant_types": [
    "urn:ietf:params:oauth:grant-type:token-exchange",
    "refresh_token"
  ],
  "jwks": {
    "keys": [
      {
        "kty": "EC",
        "crv": "P-256",
        "x": "Qvvd98c6rEGXVcDFHiAuPMFMLabBRrPHnbpi5nr9wnQ",
        "y": "fXvV6EOgiFI5QW9RSzmVSH9iYx5HqpkNWtpD7V12AAc",
        "use": "sig",
        "kid": "client-key-se-001"
      }
    ]
  },
  "apple_attestation_object": "o2NmbXRxYXBwbGUtYXBwYXR0ZXN0Z2F0dFN0bXS...<Base64-kodiertes CBOR Attestation Object>...==",
  "nonce": "h1X5-uT5hKkvyLr0DpCHcA",
  "signed_hash_puk_client_sig": "MEUCIQC...<Base64url ECDSA-Signatur mit PrK.Client.Sig über SHA-256(PuK.Client.Sig || nonce)>..."
}
```

##### 4.2.2.2 Dynamic Client Registration Response

**Antwort-Beispiel (201 Created):**
*Response-Schema:* [dcr-response.yaml](../../../src/schemas/dcr-response.yaml) (`ClientInformationResponse`)

```http
HTTP/1.1 201 Created
Content-Type: application/json
```

```json
{
  "client_id": "zeta-client-macos-a1b2c3",
  "status": "registered",
  "client_id_issued_at": 1748520000
}
```

#### 4.2.3 Client Statement mit Apple App Attest

Vor jedem Token Exchange erhebt der Client das Client Statement (A_29810-01). Die Nonce aus (01)–(02) verwendet er im gesamten folgenden [Token Exchange](#44-token-exchange-post-token).

- *(01)–(02) Nonce abholen:* Der Client ruft `GET /nonce` am AuthS auf und bestimmt aus dem `Date`-Header den Serverzeit-Offset.
- *(03)–(04) Posture-Erhebung:* Der Client fragt über native Apple-APIs die Systemparameter nach [posture-apple.yaml](../../../src/schemas/posture-apple.yaml) ab (`system_name`, `system_version`, `device_model`).
- *(05) clientDataHash:* SHA-256(`jkt` von `PuK.Client.Sig` ‖ base64url-dekodierte Nonce), ohne Posture-Daten. Die Posture-Daten schützt die Signatur der Client Assertion mit `PrK.Client.Sig`. [posture-apple.yaml](../../../src/schemas/posture-apple.yaml) gilt für iOS, iPadOS und macOS gleich.
- *(06)–(09) App Attest Assertion:* Über `DCAppAttest.generateAssertion(keyId: Handle_PrK.AK.Sig, clientDataHash)` erstellt die Secure Enclave eine Hardware-Signatur über den `clientDataHash`. Ergebnis ist die `dc_assertion` (CBOR: Signatur und authenticatorData mit Counter).
- *(10) Client Statement:* `posture` mit den Posture-Daten im Klartext, `nonce` und `assertion` (`dc_assertion` unverändert, Base64).
- *(11) Fallback:* Ohne App Attest erzeugt der Client das Client Statement der [Software-Attestierung](#433-client-statement-bei-software-attestation).

![Abbildung 5: Client Statement mit Apple App Attest](../../../images/zeta-flows/Abb-ZETA-Client-Statement-mit-Apple-AppAttest.svg)

#### 4.2.4 Token Exchange (POST /token)

Der Token Exchange ist für alle stationären Clients gleich, siehe [4.4 Token Exchange](#44-token-exchange-post-token). Bei Apple App Attest prüft der AuthS in Schritt (09) die Signatur der `dc_assertion` gegen den gepinnten Attestation Key und den Counter (Replay-Schutz, A_30513). Ab ZETA Stufe 3 stellt er nach erfolgreicher Hardware-Attestierung zusätzlich das `zeta_attestation_token` aus.

---

### 4.3 Stationäre Clients mit rein Software-basierter Attestation

Die rein software-basierte Attestation dient als **Fallback**, wenn keine hardwaregestützte Attestierung möglich ist oder der ZETA Guard sie nicht unterstützt (A_30480-01), z. B. kein TPM 2.0 oder kein ZAS bzw. kein freies PCR (Windows/Linux), keine Secure Enclave oder kein App Attest (macOS). In diesem Fall erfolgt die Registrierung ohne hardware-gebundenen Nachweis; ein vorhandenes Hardware-Sicherheitsmodul wird trotzdem für den Client Instance Key genutzt. Der AuthS gewährt entsprechend ein niedrigeres Vertrauensniveau. In ZETA Stufe 2 verwenden alle Windows- und Linux-Clients die Software-Attestierung, auch wenn TPM und ZAS vorhanden sind (A_30617).

#### 4.3.1 Client Installation und Schlüsselgenerierung

- *(01) Installation:* Der ZETA Client wird im User Space installiert.
- *(02) Client Instance Key:* Stellt das Gerät ein Hardware-Sicherheitsmodul (TPM, Secure Enclave, TEE/StrongBox) bereit, erzeugt der Client das Schlüsselpaar (`PrK.Client.Sig` / `PuK.Client.Sig`, ECDSA P-256) dort als nicht exportierbaren Schlüssel, auch ohne Hardware-Attestierung (A_30481). Nur ohne Hardware-Sicherheitsmodul erzeugt er es in Software und speichert `PrK.Client.Sig` verschlüsselt, nie im Klartext (Tab-ZETA-Client-Keys, A_30482). Ablauf unter macOS: [4.2.1](#421-client-installation-und-schlüsselgenerierung).

#### 4.3.2 Dynamic Client Registration (DCR)

Die Registrierung bei Software-basierter Attestation erfordert kein Challenge-Response-Verfahren und kein Attestation Object. Die Schritte des Clients legt A_30478 fest; in [Abbildung 3](#ablauf-der-registrierung-stationärer-clients) sind sie Schritt (13) im Zweig „Software Attestation (Legacy OIDC DCR)“.

- **Verwendete Endpunkt-Pfade:** `GET /nonce`, `POST /register`
- *Vorbereitung (A_30478 (01)–(03), in der Abbildung nicht dargestellt):* Der Client erzeugt `PrK.Client.Sig` / `PuK.Client.Sig` ohne Attestation Key, ruft `GET /nonce` am AuthS auf und signiert SHA-256(`PuK.Client.Sig` ‖ nonce) mit `PrK.Client.Sig` → `signed_hash_puk_client_sig`. Nonce und Besitznachweis sind bei Software-Attestierung SOLL (A_30191).
- *(13) POST /register:* Der Client sendet `client_name`, `grant_types`, `jwks` (mit `PuK.Client.Sig`), `token_endpoint_auth_method`, `attestation_type` = `software`, `platform`, `product_id` und `product_version` sowie `nonce` und `signed_hash_puk_client_sig` (A_30478 (04)). Der AuthS prüft und verbraucht die Nonce und prüft einen vorhandenen Besitznachweis; schlägt eine Prüfung fehl, lehnt er ab. Fehlt der Besitznachweis, nimmt er die Registrierung bis zum Stichtag nach A_30193 an und protokolliert das Fehlen (A_30192).
- *(25)–(27) Abschluss:* Der AuthS pinnt `attestation_type` = `software` sowie `platform` und `product_id`, sofern übermittelt (A_30186), legt den Client mit Status `registered` an (A_30709) und antwortet mit `201 Created {client_id}`.

> **Hinweis:** `nonce` und `signed_hash_puk_client_sig` sind im Software-Zweig aus Kompatibilitätsgründen bis zum Stichtag nach A_30193 optional. Ohne Besitznachweis ist die Registrierung allerdings nicht an den Besitz von `PrK.Client.Sig` gebunden; ein Dritter kann dann einen fremden öffentlichen Schlüssel registrieren und dessen spätere Registrierung blockieren (Ablehnung mit `409` nach [dcr-request.yaml](../../../src/schemas/dcr-request.yaml)). Neue Client-Implementierungen sollten beide Felder setzen.

##### 4.3.2.1 Dynamic Client Registration Request

- **Pfad:** gemäß [OAuth-Authorization-Server Well-known](../../../src/schemas/as-well-known.yaml) Discovery (z. B. `/register`)
*Request-Schema:* [dcr-request.yaml](../../../src/schemas/dcr-request.yaml) (Variante: Legacy / Software Attestation)

```http
POST /register HTTP/1.1
Host: auth.example.com
Content-Type: application/json
```

```json
{
  "attestation_type": "software",
  "client_name": "ZETA Fallback Client v1.0",
  "platform": "windows",
  "product_id": "gematik-example-ps-windows",
  "product_version": "1.0.0",
  "token_endpoint_auth_method": "private_key_jwt",
  "grant_types": [
    "urn:ietf:params:oauth:grant-type:token-exchange",
    "refresh_token"
  ],
  "jwks": {
    "keys": [
      {
        "kty": "EC",
        "crv": "P-256",
        "x": "_xSj_o5BlcdVWp0d1SReUgwtS5feGT0B6n_Zq-i-z4s",
        "y": "2F5NjhLYWb5-ngsHNgP8l-AGrnUtsDvX2b-MYCZlTqw",
        "use": "sig",
        "kid": "client-key-sw-001"
      }
    ]
  },
  "nonce": "Qm9vX3Rva2VuX25vbmNlMQ",
  "signed_hash_puk_client_sig": "MEUCIQD...<Base64url ECDSA-Signatur mit PrK.Client.Sig über SHA-256(PuK.Client.Sig || nonce)>..."
}
```

##### 4.3.2.2 Dynamic Client Registration Response

**Antwort-Beispiel (201 Created):**
*Response-Schema:* [dcr-response.yaml](../../../src/schemas/dcr-response.yaml) (`ClientInformationResponse`)

```http
HTTP/1.1 201 Created
Content-Type: application/json
```

```json
{
  "client_id": "zeta-client-sw-fallback-x9y8z7",
  "status": "registered",
  "client_id_issued_at": 1748520000
}
```

#### 4.3.3 Client Statement bei Software-Attestation

Bei Software-Attestierung erhebt der Client das Client Statement ohne kryptografische Evidence (A_30479). Die Nonce aus (01) verwendet er im gesamten folgenden [Token Exchange](#44-token-exchange-post-token). Bis zum Stichtag nach A_30193 nimmt der AuthS bei `posture_type: software` ein `client_statement` ohne Nonce noch an (A_30508, T04); neue Clients senden sie immer.

- *(01) Nonce abholen:* Der Client ruft `GET /nonce` am AuthS auf und bestimmt aus dem `Date`-Header den Serverzeit-Offset.
- *(02) Posture-Erhebung:* Betriebssystem und Version, Architektur, Produkt- und Versionsinformationen, `PuK.Client.Sig` und die Nonce nach [posture-software.yaml](../../../src/schemas/posture-software.yaml).
- *(03) Client Statement:* `posture_type` = `software` im `client_statement` nach [client-statement.yaml](../../../src/schemas/client-statement.yaml); eine Signatur durch einen Attestation Key entfällt.
- *(04) Client Assertion:* Der Client signiert die Client Assertion einschließlich `client_statement` mit `PrK.Client.Sig`. Nonce, Posture-Daten und Client-Instanz sind damit über diese Signatur aneinander gebunden.

#### 4.3.4 Token Exchange (POST /token)

Der Token Exchange ist für alle stationären Clients gleich, siehe [4.4 Token Exchange](#44-token-exchange-post-token). Bei Software-Attestierung entfällt die Hardware-Signaturprüfung; die Policy Engine bewertet den Request mit niedrigerem Vertrauensniveau. Bei positiver Policy Decision antwortet der AuthS mit Access Token und Refresh Token, ohne `zeta_attestation_token` (Schritt (23)).

#### 4.3.5 Praxisbeispiel: Vollständiger Flow per cURL (Software Attestation)

Die folgenden cURL-Befehle zeigen den Software-Attestation-Flow Ende-zu-Ende. Ersetzen Sie die Platzhalter (`$AUTH_SERVER`, `$CLIENT_ID`, etc.) durch Ihre konkreten Werte.

**Schritt 1 — Discovery:**

```bash
# PEP-Metadaten abrufen
curl -s https://$RESOURCE_SERVER/.well-known/oauth-protected-resource | jq .

# PDP-Metadaten abrufen
# ISSUER_PATH = Pfad des issuer aus authorization_servers, z. B. /auth/realms/zeta-guard
curl -s https://$AUTH_SERVER/.well-known/oauth-authorization-server$ISSUER_PATH | jq .
```

**Schritt 2 — Client-Registrierung (DCR):**

```bash
# Nonce für den Besitznachweis abrufen (A_30191)
# Antwort: text/plain, Body = Nonce (22 Zeichen base64url, A_28144-01)
NONCE=$(curl -s https://$AUTH_SERVER/nonce)
# $SIGNED_HASH = Signatur mit PrK.Client.Sig über SHA-256(PuK.Client.Sig || nonce),
# programmatisch erstellt (Byteform gemäß dcr-request.yaml)

curl -X POST https://$AUTH_SERVER/register \
  -H "Content-Type: application/json" \
  -d '{
    "attestation_type": "software",
    "client_name": "Mein Primärsystem v1.0",
    "platform": "windows",
    "product_id": "'$PRODUCT_ID'",
    "product_version": "'$PRODUCT_VERSION'",
    "token_endpoint_auth_method": "private_key_jwt",
    "grant_types": ["urn:ietf:params:oauth:grant-type:token-exchange", "refresh_token"],
    "jwks": {
      "keys": [{
        "kty": "EC",
        "crv": "P-256",
        "x": "'$PUK_CLIENT_X'",
        "y": "'$PUK_CLIENT_Y'",
        "use": "sig",
        "kid": "'$CLIENT_KEY_ID'"
      }]
    },
    "nonce": "'$NONCE'",
    "signed_hash_puk_client_sig": "'$SIGNED_HASH'"
  }'
# → 201 Created mit client_id
```

**Schritt 3 — Nonce für den Token Exchange abrufen:**

```bash
# Eine Nonce je Token Exchange; sie steht im Subject Token, im Client Statement
# und im DPoP Proof (A_30515)
NONCE=$(curl -s -D headers.txt https://$AUTH_SERVER/nonce)
# Serverzeit-Offset aus dem Date-Header von headers.txt bestimmen
```

**Schritt 4 — Token Exchange:**

```bash
# Voraussetzungen: $CLIENT_ASSERTION_JWT (mit client_statement) und $SUBJECT_TOKEN_JWT
# müssen zuvor programmatisch erstellt und signiert werden (siehe 4.4).
# Der DPoP-Proof ($DPOP_PROOF) wird mit dem DPoP-Key und der Nonce signiert.
# $RESOURCE = resource aus der Protected Resource Metadata (Contract v2)

curl -X POST https://$AUTH_SERVER/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -H "DPoP: $DPOP_PROOF" \
  --data-urlencode "grant_type=urn:ietf:params:oauth:grant-type:token-exchange" \
  --data-urlencode "subject_token=$SUBJECT_TOKEN_JWT" \
  --data-urlencode "subject_token_type=urn:ietf:params:oauth:token-type:jwt" \
  --data-urlencode "client_assertion_type=urn:ietf:params:oauth:client-assertion-type:jwt-bearer" \
  --data-urlencode "client_assertion=$CLIENT_ASSERTION_JWT" \
  --data-urlencode "resource=$RESOURCE" \
  --data-urlencode "scope=$SCOPE"
# → 200 OK mit access_token, refresh_token
```

**Schritt 5 — Resource Server anfragen:**

```bash
curl -X GET https://$RESOURCE_SERVER/api/resource \
  -H "Authorization: DPoP $ACCESS_TOKEN" \
  -H "DPoP: $DPOP_PROOF_FOR_RS"
```

*Bei Fehlern in jedem Schritt siehe [8.2 API Fehler-Tabelle & Troubleshooting](#82-api-fehler-tabelle--troubleshooting).*

---

### 4.4 Token Exchange (POST /token)

Der Token Exchange (A_29376-01) ist für alle stationären Clients gleich. Er verbindet die Authentisierung der Institution (SM(C)-B-signiertes Subject Token) mit der Client-Authentisierung (Client Assertion mit Client Statement) und bindet die ausgestellten Token an den DPoP-Schlüssel. Voraussetzung ist das Client Statement aus [4.2.3](#423-client-statement-mit-apple-app-attest) oder [4.3.3](#433-client-statement-bei-software-attestation); das Client Statement mit TPM Attestation gilt erst ab ZETA Stufe 3 ([4.1](#41-windows-oder-linux-clients-mit-tpm-attestation-ab-zeta-stufe-3)). Der Client bezieht je Token Exchange genau eine Nonce und verwendet sie im Subject Token, im Client Statement und im DPoP Proof (A_30515).

Phase 1 – Vorbereitung, Schritte (01)–(05):

- *(01) DPoP Key Pair:* Der Client erzeugt das Schlüsselpaar `PrK.DPoP.Sig` / `PuK.DPoP.Sig` für die Session. Es muss vor dem Subject Token vorliegen, weil dessen Thumbprint in das Subject Token eingeht.
- *(02)–(04) Subject Token:* Der Client erstellt das Subject Token nach [subject-token-smb.yaml](../../../src/schemas/subject-token-smb.yaml) und lässt es über Konnektor bzw. TI-Gateway mit der SM(C)-B signieren. Header: `alg`, `typ` = `JWT` und `x5c` mit dem Zertifikat der SM(C)-B (Pflicht; fehlt `x5c`, folgt `400 invalid_grant`). Payload: `iss` = `client_id`, `sub` = Telematik-ID, `aud` = genau ein Wert nach derselben Regel wie bei der Client Assertion: der `issuer`, wenn das AS-Well-known-Dokument `zeta_client_assertion_aud` = `issuer` enthält, sonst die URL des Token-Endpunkts (A_30835, A_30643), `exp` − `iat` höchstens 300 Sekunden, `nonce`, `client_key.jkt` (Thumbprint von `PuK.Client.Sig`) und `dpop_key.jkt` (Thumbprint von `PuK.DPoP.Sig`).
- *(05) DPoP Proof:* Der Client signiert den DPoP Proof mit `PrK.DPoP.Sig`; er enthält dieselbe Nonce.

Phase 2 – Token Request, Schritt (06):

- *(06) POST /token:* Der Request enthält im Header den DPoP Proof und im Body:
  - `grant_type` = `urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token` und `subject_token_type` = `urn:ietf:params:oauth:token-type:jwt`,
  - `client_assertion_type` = `urn:ietf:params:oauth:client-assertion-type:jwt-bearer` und `client_assertion`, signiert mit `PrK.Client.Sig`. Die Client Assertion enthält das `client_statement` (beim Token Exchange Pflicht, sonst `400 invalid_request`, A_30508). `iss` und `sub` sind die `client_id`; `aud` ist genau ein Wert: der `issuer`, wenn das AS-Well-known-Dokument `zeta_client_assertion_aud` = `issuer` enthält, sonst die URL des Token-Endpunkts (A_30835),
  - `resource` (RFC 8707, Wert `resource` aus der Protected Resource Metadata) und `scope`. Mit Contract v1 sendet der Client statt `resource` den Parameter `audience` (siehe [3.2.2](#322-get-well-knownoauth-authorization-server)).

Phase 3 – Validierung durch den ZETA Guard, Schritte (07)–(16):

- *(07) Basis-Validierung:* Der AuthS prüft Client Assertion (A_30834), DPoP Proof und Subject Token, die Nonce in Subject Token, Client Statement und DPoP Proof (vom eigenen `nonce_endpoint`, unverbraucht, nicht abgelaufen, überall gleich) und die Bindung an die Registrierung: `client_key.jkt` gegen den registrierten `PuK.Client.Sig`, `client_statement.platform` und `client_statement.posture_type` gegen die gepinnten Werte (A_30187). Für Registrierungen mit `binding_status: legacy_unpinned` entfällt der Abgleich der gepinnten Werte.
- *(08) TPM Attestation (ab ZETA Stufe 3):* Prüfung der Quote gegen die Nonce und PCR-Replay anhand des Event Logs, siehe [4.1](#41-windows-oder-linux-clients-mit-tpm-attestation-ab-zeta-stufe-3).
- *(09) Apple App Attest:* Prüfung der `dc_assertion` und des Counters (A_30513), siehe [4.2.4](#424-token-exchange-post-token).
- *(10)–(16) OCSP-Prüfung:* Den Sperrstatus des SM(C)-B-Zertifikats prüft der AuthS per OCSP (Responder-Adresse aus der TSL, Negativ-Cache je Responder). Bei `certStatus` `revoked` oder `unknown` lehnt er mit `400 invalid_grant` ab. Liegt keine verwertbare OCSP Response vor, entscheidet die Konfiguration: `fail_closed` (Standard) lehnt mit `400 invalid_grant` ab, `fail_open` setzt die Bearbeitung fort (A_30785). In beiden Fällen meldet der AuthS gedrosselt das OTel-Log-Event `zeta.ocsp.responder_unavailable` an den Telemetriedaten-Service, der es an das TI-SIEM weiterleitet. Der Policy Engine Input enthält keine Angaben zum OCSP-Status.

Die Reihenfolge der internen Prüfungen und Abfragen legt die Spezifikation nicht fest. Für den Client zählt nur der Vorrang der Fehlerantwort (A_30509), in Gruppen: (A) Request-Syntax einschließlich `client_statement`, DPoP Proof einschließlich Nonce und Client-Authentisierung einschließlich Evidence, (B) Subject Token einschließlich Sperrstatus, (C) formale Prüfung von `scope` und `resource`, (D) Policy-Entscheidung, (E) ab ZETA Stufe 3 Authorization Backend. Der AuthS antwortet mit einem Fehler der ersten Gruppe, in der ein Fehler vorliegt.

Phase 4 – Policy-Entscheidung und Response, Schritte (17)–(27):

- *(17)–(19) Policy Engine:* Der AuthS erstellt den Policy Engine Input und fragt die Policy Engine (`POST /v1/data/authz`).
- *(20) Token-Erstellung:* Bei `allow` erstellt der AuthS Access Token und Refresh Token, gebunden an den DPoP-Schlüssel; `aud` des Access Token ist `resource` (Contract v2) bzw. `audience` (Contract v1), jeweils unverändert.
- *(21)–(22) Hardware-Attestierung (ab ZETA Stufe 3):* zusätzlich `zeta_attestation_token`.
- *(23) Software-Attestierung:* `200 OK` mit Access Token und Refresh Token.
- *(24) Policy Decision deny:* `403 Forbidden` mit `access_denied` und `reasons`.
- *(25)–(27) Validierung fehlgeschlagen:* `401 invalid_client` (400 zulässig) bei fehlgeschlagener Client-Authentisierung einschließlich Evidence oder abweichender Nonce im Client Statement; `400 invalid_dpop_proof` (`invalid_request` zulässig) bei fehlerhaftem DPoP Proof; `400 invalid_grant` bei ungültigem, abgelaufenem oder gesperrtem Subject Token, bei fehlendem OCSP-Status mit `fail_closed` oder bei abweichender Nonce im Subject Token. Der Client wiederholt nach Regel W1 ([8.2](#82-api-fehler-tabelle--troubleshooting)).

![Abbildung 6: Token Exchange mit Attestation](../../../images/zeta-flows/Abb-ZETA-Token-Exchange-mit-Attestation.svg)

#### 4.4.1 Token Exchange Request

- **Pfad:** `token_endpoint` aus der [OAuth-Authorization-Server Well-known](../../../src/schemas/as-well-known.yaml) Discovery (z. B. `/token`)

```http
POST /token HTTP/1.1
Host: auth.example.com
Content-Type: application/x-www-form-urlencoded
DPoP: eyJ0eXAiOiJkcG9wK2p3dCIsImFsZyI6IkVTMjU2IiwiandrIjp7Imt0eSI6IkVDIiwiY3J2IjoiUC0yNTYiLCJ4Ijoi...

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange
&subject_token=eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCIsIng1YyI6WyJNSUlD...
&subject_token_type=urn%3Aietf%3Aparams%3Aoauth%3Atoken-type%3Ajwt
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=eyJ0eXAiOiJKV1QiLCJhbGciOiJFUzI1NiIsImp3ayI6eyJrdHkiOiJFQyIsImNydiI6IlAtMjU2Ii...
&resource=https%3A%2F%2Fapi.example.com%2F
&scope=vsdservice.read
```

**Subject Token (dekodiert):** [subject-token-smb.yaml](../../../src/schemas/subject-token-smb.yaml)

```json
{
  "header": {
    "alg": "ES256",
    "typ": "JWT",
    "x5c": [
      "MIIDJDCCAsqgAwIBAgIHA...<Base64 DER, Zertifikat der SM(C)-B>..."
    ]
  },
  "payload": {
    "jti": "5b0c4e3a-6f0e-4a3b-9a63-2f1d3c4b5a69",
    "nonce": "Qm9vX3Rva2VuX25vbmNlMg",
    "iss": "zeta-client-sw-fallback-x9y8z7",
    "sub": "5-2-KH-Musterpraxis-01",
    "aud": [
      "https://auth.example.com/auth/realms/zeta-guard"
    ],
    "iat": 1765197000,
    "exp": 1765197060,
    "client_key": {
      "jkt": "DtxrU6c6ocuaIM6MPPxVPgFu1ntUbd_8UFuKDZX-ias"
    },
    "dpop_key": {
      "jkt": "0ZcOCORZNYy-DWpqq30jZyJGHTN0d2HglBV3uiguA4I"
    }
  }
}
```

**Client Assertion (dekodiert, Software-Attestierung):** [client-assertion-jwt.yaml](../../../src/schemas/client-assertion-jwt.yaml), Client Statement nach [client-statement.yaml](../../../src/schemas/client-statement.yaml) und [posture-software.yaml](../../../src/schemas/posture-software.yaml)

```json
{
  "header": {
    "typ": "JWT",
    "alg": "ES256",
    "jwk": {
      "kty": "EC",
      "crv": "P-256",
      "x": "_xSj_o5BlcdVWp0d1SReUgwtS5feGT0B6n_Zq-i-z4s",
      "y": "2F5NjhLYWb5-ngsHNgP8l-AGrnUtsDvX2b-MYCZlTqw"
    }
  },
  "payload": {
    "iss": "zeta-client-sw-fallback-x9y8z7",
    "sub": "zeta-client-sw-fallback-x9y8z7",
    "aud": [
      "https://auth.example.com/auth/realms/zeta-guard"
    ],
    "exp": 1765197060,
    "jti": "c1f6f0a2-3c55-4a8e-b2f5-7a9d1e0b6c44",
    "client_statement": {
      "sub": "zeta-client-sw-fallback-x9y8z7",
      "platform": "windows",
      "posture_type": "software",
      "posture": {
        "product_id": "gematik-example-ps-windows",
        "product_version": "1.0.0",
        "os": "Windows 11 Pro",
        "os_version": "10.0.26100",
        "arch": "amd64",
        "public_key": "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE...<PuK.Client.Sig, Base64 DER>...",
        "nonce": "Qm9vX3Rva2VuX25vbmNlMg"
      },
      "attestation_timestamp": 1765197000
    }
  }
}
```

Der `jwk` im Header ist nur informativ. Der AuthS prüft die Signatur ausschließlich mit dem registrierten `PuK.Client.Sig`; ein `jwk` im Header muss diesem Schlüssel entsprechen (A_30834). Das Beispiel zeigt `aud` = `issuer`, weil das AS-Well-known-Dokument in [3.2.2](#322-get-well-knownoauth-authorization-server) `zeta_client_assertion_aud` = `issuer` enthält (A_30835). `client_key.jkt` im Subject Token ist der Thumbprint nach RFC 7638 des `PuK.Client.Sig` aus dem `jwk` der Client Assertion (A_30643); `dpop_key.jkt` steht für den Thumbprint des DPoP-Schlüssels, dessen Proof hier nicht ausgeschrieben ist.

#### 4.4.2 Token Exchange Response

**Antwort-Beispiel (200 OK):** [token-response.yaml](../../../src/schemas/token-response.yaml)

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
```

```json
{
  "access_token": "eyJhbGciOiJFUzI1NiIsInR5cCI6ImF0K2p3dCIsImtpZCI6ImFzLXNpZ25pbmcta2V5LTEifQ...",
  "token_type": "DPoP",
  "expires_in": 300,
  "refresh_token": "eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9...",
  "refresh_expires_in": 3600,
  "scope": "vsdservice.read"
}
```

`expires_in` ist ein Policy-Wert von höchstens 3600 Sekunden (Standard 300 Sekunden), die Lebensdauer des Refresh Token höchstens ein Tag (Standard eine Stunde), siehe [Token-Lebenszyklus](#token-lebenszyklus). Ab ZETA Stufe 3 enthält die Antwort nach erfolgreicher Hardware-Attestierung zusätzlich `zeta_attestation_token`.

**Antwort-Beispiel (403 Forbidden) — Policy Deny:**

```http
HTTP/1.1 403 Forbidden
Content-Type: application/json
```

```json
{
  "error": "access_denied",
  "error_description": "Policy evaluation denied access",
  "reasons": {
    "Client product or version is not allowed": true
  }
}
```

**Ab ZETA Stufe 3 — Policy Deny mit Ablehnungsgrund:** Der AuthS bildet die `reason_codes` der Policy Decision ([pdp-decision.yaml](../../../src/schemas/pdp-decision.yaml) 1.5.0) nach Tab-ZETA-Ablehnungsgründe auf genau einen `denial_reason` ab ([zeta-error.yaml](../../../src/schemas/zeta-error.yaml) 1.9.0, [token-response.yaml](../../../src/schemas/token-response.yaml) 1.5.0). Die Policy setzt `reason_codes` nur, wenn der Policy Engine Input `schema_version` ab 1.5.0 trägt ([policy-engine-input.yaml](../../../src/schemas/policy-engine-input.yaml) 1.6.0); ein AuthS der ZETA Stufe 2 bekommt also nie `reason_codes`. Die Reaktion des Clients richtet sich weiter nur nach HTTP-Status und `error`; `denial_reason`, `min_version` und `trace_id` dienen der Nutzerinformation und dem Support. PEP und Client Management setzen `denial_reason` bei 403 ebenfalls.

```json
{
  "error": "access_denied",
  "error_description": "Access denied by policy",
  "denial_reason": "client_update_required",
  "min_version": "2.4.0",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "reasons": {
    "client_update_required": true
  }
}
```

*Bei Fehlern siehe [8.2 API Fehler-Tabelle & Troubleshooting](#82-api-fehler-tabelle--troubleshooting).*

---

## 5. Mobile Clients (Android, iOS, iPadOS)

Dieses Kapitel beschreibt die Dynamic Client Registration (DCR) mobiler Clients und die anschließende OIDC-basierte Nutzerauthentifizierung. Beides ist Teil von ZETA Stufe 2; nur der Fast-Path mit `zeta_attestation_token` gilt ab ZETA Stufe 3 (gemSpec_ZETA 2.0.0_CC2, Kap. 1.3).

### Quick Start: Welches Kapitel betrifft mich?

| Ihr Client-Szenario | Attestation-Typ | Kapitel | Gilt ab (gemSpec_ZETA 2.0.0_CC2, Kap. 1.3) |
| --------------------- | ----------------- | --------- | -------- |
| iOS / iPadOS **mit** Secure Enclave | Apple App Attest | [5.1](#51-ios-und-ipados-clients-mit-apple-app-attest-attestation) | ZETA Stufe 2 |
| Android **mit** TEE / StrongBox | Android Key Attestation | [5.2](#52-android-clients-mit-android-key-attestation) | ZETA Stufe 2 |
| Mobil **ohne** Hardware-Sicherheit | Software Attestation | [5.3](#53-mobile-clients-mit-software-attestation) | ZETA Stufe 2 |

**Integrations-Checkliste (alle mobilen Clients):**

1. **[ ] Discovery**: FQDN des Resource Servers → PDP-Metadaten laden ([Kapitel 3](#3-discovery-und-konfiguration))
2. **[ ] Keys generieren**: Client Instance Key (`PuK.Client.Sig`) im TEE / StrongBox (Android) bzw. in der Secure Enclave (iOS) erstellen.
3. **[ ] DCR aufrufen**: Registrierung absenden (`POST /register`) → `201 Created` mit `client_id` im Status `pending_user_binding` (ab ZETA Stufe 3 im Fast-Path mit `zeta_attestation_token`: `bound`).
4. **[ ] Nutzer authentifizieren**: OIDC Authorization Code Flow mit PAR und PKCE (siehe [5.1.3](#513-authentifizierung--autorisierung-oidc-flow)).
5. **[ ] E-Mail binden (TOFU, nur bei `pending_user_binding`)**: E-Mail-Adresse über `POST /zeta/identity/bind-email` hinterlegen → OTP per E-Mail empfangen → `POST /zeta/identity/bind-email/verify` → volle Token per Token Exchange (siehe [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)).
6. **[ ] RS anfragen**: DPoP-gebundenes Token im Header mitsenden und die Ziel-API aufrufen ([Kapitel 7](#7-zugriff-auf-den-resource-server)).

#### Ablauf der Registrierung mobiler Clients

Die Registrierung folgt für alle mobilen Clients dem Ablauf in Abb-ZETA-DCR-für-mobile-Clients (A_29658-01). Der Client implementiert den Zweig seines Attestierungsverfahrens. Die Schrittnummern in 5.1.2, 5.2.2 und 5.3.2 beziehen sich auf diese Abbildung:

| Schritte | Zweig | Beschreibung | Gilt ab |
| --- | --- | --- | --- |
| (01)–(03) | Hardware-Attestierung iOS, iPadOS, macOS (Apple App Attest) | [5.1.2](#512-dynamic-client-registration-dcr) | ZETA Stufe 2 |
| (04)–(11) | Hardware-Attestierung Android (Keystore, TEE, StrongBox) | [5.2.2](#522-dynamic-client-registration-dcr) | ZETA Stufe 2 |
| (12) | Software-Attestierung | [5.3.2](#532-dynamic-client-registration-dcr) | ZETA Stufe 2 |
| (13)–(15) | Abschluss: Pinning, Anlage im Status `pending_user_binding`, `201 Created` | alle Zweige ohne Token | ZETA Stufe 2 |
| (16)–(26) | Fast-Path mit `zeta_attestation_token`, Abschluss im Status `bound` | [5.1.2](#512-dynamic-client-registration-dcr) | ZETA Stufe 3 |

In allen Zweigen bezieht der Client vor `POST /register` eine Nonce über `GET /nonce`; die Abbildung zeigt das nur im Fast-Path. Mobile, identitätsgebundene Clients senden `grant_types` in Form (1) aus [dcr-request.yaml](../../../src/schemas/dcr-request.yaml): `authorization_code`, `urn:ietf:params:oauth:grant-type:token-exchange` und `refresh_token`.

![Abbildung 7: DCR für mobile Clients](../../../images/zeta-flows/Abb-ZETA-DCR-für-mobile-Clients.svg)

---

### 5.1 iOS und iPadOS Clients mit Apple App Attest Attestation

iOS- und iPadOS-Clients nutzen die **Secure Enclave** und das **Apple App Attest Framework** zur hardwaregebundenen Schlüsselerzeugung und Attestierung. Die Bindung an den Nutzer erfolgt per **Trust-On-First-Use (TOFU)**: Nach der ersten OIDC-Anmeldung bestätigt der Nutzer eine E-Mail-Adresse per OTP (siehe [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)).

#### 5.1.1 Client Installation und Schlüsselgenerierung

Die Schlüsselgenerierung unter iOS/iPadOS ist identisch mit macOS (siehe [4.2.1 Schlüsselgenerierung macOS](#421-client-installation-und-schlüsselgenerierung)) — das Apple DeviceCheck-Framework nutzt auf allen Apple-Plattformen dieselbe API (`SecKeyCreateRandomKey` für die Secure Enclave).

![Abbildung 8: Schlüsselgenerierung auf macOS/iOS/iPadOS](../../../images/zeta-flows/Abb-ZETA-Schlüsselgenerierung-Apple.svg)

#### 5.1.2 Dynamic Client Registration (DCR)

Die Registrierung etabliert den Client Instance Key und die Apple-Attestierung; sie erfordert **keine** Nutzerinteraktion. Die Bindung an den Nutzer per **Trust-On-First-Use (TOFU)** – Bestätigung einer E-Mail-Adresse per OTP – erfolgt erst **nach** der OIDC-Nutzerauthentisierung im Token-Bezug (siehe [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)). `POST /register/verify` wird von mobilen Clients nicht verwendet. Die Schrittnummern beziehen sich auf [Abbildung 7](#ablauf-der-registrierung-mobiler-clients), Zweig „Hardware Attestation: iOS, iPadOS, macOS (Apple App Attest)“.

**Erstregistrierung (kein `zeta_attestation_token` vorhanden):**

- *(01) POST /register:* Der Client sendet die Registrierungsanfrage mit `attestation_type: "apple"`, dem `apple_attestation_object`, `PuK.Client.Sig` (in `jwks`), `platform`, `product_id`, `product_version`, `nonce`, `signed_hash_puk_client_sig` sowie den beiden `redirect_uris` (`oidc_redirect_uri`, `app_redirect_uri`) und `grant_types` inkl. `authorization_code` (siehe Hinweis unten). Die `nonce` holt der Client vorher über `GET /nonce` (A_30190); `signed_hash_puk_client_sig` ist die Signatur mit `PrK.Client.Sig` über SHA-256(`PuK.Client.Sig` ‖ nonce). Ohne `nonce` gilt die Legacy-Form über SHA-256(`PuK.Client.Sig`) nur bis zum Stichtag nach A_30193. Der `clientDataHash` des Attestation Objects bleibt SHA-256(`PuK.Client.Sig`).
- *(02) Nonce und Besitznachweis:* Der AuthS prüft und verbraucht zuerst die `nonce` (A_30515) und prüft `signed_hash_puk_client_sig` mit `PuK.Client.Sig`.
- *(03) Attestation Object:* Der AuthS verifiziert das Apple Attestation Object gegen die Apple App Attest Root CA und gleicht den `clientDataHash` mit SHA-256(`PuK.Client.Sig`) ab (A_30627, A_29740-01). Er prüft die `redirect_uris` gegen die bei der gematik registrierten URIs.
- *(13) Pinning:* Der AuthS pinnt `attestation_type`, `platform`, `product_id` und `ak_jkt` (Thumbprint von `PuK.AK.Sig`) im Registrierungsdatensatz (`binding_status: pinned`, A_30186, siehe [Bindung der `client_id`](#bindung-der-client_id-an-plattform-und-attestierungsverfahren)).
- *(14)–(15) 201 Created:* Wegen `authorization_code` in `grant_types` legt der AuthS den Client im Status `pending_user_binding` an (A_30709) und antwortet mit `{client_id, status: "pending_user_binding"}`; `status` ist informativ und darf fehlen. In diesem Status erhält der Client am `token_endpoint` zunächst nur ein reduziertes E-Mail-Binding-Token, bis die E-Mail-Bindung abgeschlossen ist (A_30714).

**Fast-Path (`zeta_attestation_token` vorhanden, ab ZETA Stufe 3):**

- *(16)–(18) POST /register:* Liegt ein gültiger `zeta_attestation_token` aus einer früheren Registrierung an einem **anderen** ZETA Guard vor, sendet der Client `attestation_type: "zeta_attestation_token"`, den Token, `PuK.Client.Sig`, die `nonce` aus `GET /nonce`, `signed_hash_puk_client_sig` (Signatur mit `PrK.Client.Sig` über SHA-256(`PuK.Client.Sig` ‖ nonce)) und einen Besitznachweis des Attestation Keys (`attestation_pop` über denselben Hash). Ohne `nonce` gelten beide Signaturen in der Legacy-Form über SHA-256(`PuK.Client.Sig`) nur bis zum Stichtag nach A_30193.
- *(19)–(24) Prüfung:* Der AuthS prüft und verbraucht zuerst die `nonce` (19, A_30515), prüft dann Signatur und Vertrauensstellung des Tokens (20) und `signed_hash_puk_client_sig` (21), entnimmt dem Token `attestation_type` und `PuK.AK.Sig` (22) und verifiziert `attestation_pop`: bei `apple` als App-Attest-Assertion mit `clientDataHash` = SHA-256(`PuK.Client.Sig` ‖ nonce) und Counter-Monotonie (23), bei `android` als Signatur mit `PuK.AK.Sig` über denselben Hash (24). Die `redirect_uris` übernimmt er aus dem Token.
- *(25)–(26) Pinning und 201 Created:* Da der Token die bereits verifizierte E-Mail-Bindung trägt, entfällt die erneute TOFU-Bestätigung: Die Antwort lautet `{client_id, status: "bound"}`. Besteht für die TI-Identität (`sub` des Tokens) an diesem ZETA Guard bereits ein Identitätsdatensatz, lehnt der AuthS mit `409 registration_conflict` ab; der Client registriert sich dann über die Folgeregistrierung (gemSpec_ZETA_Stufe3 0.0.1, A_30756).

Der `zeta_attestation_token` (ab ZETA Stufe 3; signiert, an `PuK.AK.Sig` gebunden über `cnf`, enthält die registrierten `redirect_uris`; siehe [zeta-attestation-token.yaml](../../../src/schemas/zeta-attestation-token.yaml)) wird **nicht** bei `/register` ausgestellt, sondern erst mit den vollen Token nach abgeschlossener E-Mail-Bindung (siehe [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)).

> **Hinweis – DCR-Metadaten für den OIDC-Flow:** Mobile Clients registrieren die Metadaten, die der Authorization Code Flow mit äußerem und innerem PAR ([5.1.3](#513-authentifizierung--autorisierung-oidc-flow)) benötigt:
>
> - `redirect_uris`: genau zwei vorab bei der gematik registrierte claimed-HTTPS-URIs – `oidc_redirect_uri` (`.../oidc`, innerer SekIDP-Flow) und `app_redirect_uri` (`.../app`, äußerer ZETA-Guard-Flow), siehe [5.4](#54-native-mobile-apps-universal-links--app-links-für-mehrere-clients). Der AuthS prüft beim äußeren PAR, dass `redirect_uri` und `oidc_redirect_uri` zu diesen registrierten URIs gehören.
> - `grant_types`: `authorization_code` (äußerer Flow) und `refresh_token` sowie `urn:ietf:params:oauth:grant-type:token-exchange` (Freischaltung der vollen Token nach der E-Mail-Bindung, siehe [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)).
> - `token_endpoint_auth_method: private_key_jwt`: Die Client Assertion mit `PrK.Client.Sig` authentisiert den Client sowohl am `pushed_authorization_request_endpoint` (`POST /par`) als auch am `token_endpoint` (RFC 9126, Abschnitt 2).

##### 5.1.2.1 Dynamic Client Registration Request

- **Pfad:** gemäß [OAuth-Authorization-Server Well-known](../../../src/schemas/as-well-known.yaml) Discovery (z. B. `/register`)
*Request-Schema:* [dcr-request.yaml](../../../src/schemas/dcr-request.yaml) (Variante: Apple Attestation)

```http
POST /register HTTP/1.1
Host: auth.example.com
Content-Type: application/json
```

```json
{
  "attestation_type": "apple",
  "client_name": "Praxis-App iOS v3.0",
  "platform": "apple",
  "product_id": "gematik-example-app-ios-v2",
  "product_version": "3.0.0",
  "token_endpoint_auth_method": "private_key_jwt",
  "grant_types": [
    "authorization_code",
    "urn:ietf:params:oauth:grant-type:token-exchange",
    "refresh_token"
  ],
  "redirect_uris": [
    "https://app.example-hersteller.de/cb/praxis-app-ios/oidc",
    "https://app.example-hersteller.de/cb/praxis-app-ios/app"
  ],
  "jwks": {
    "keys": [
      {
        "kty": "EC",
        "crv": "P-256",
        "x": "ND2DIi7FQzivZ-36Sjzcj8xSoT-u7lo0kdLUUakGw4Q",
        "y": "Np2vQPgfkBjr-2eskgVdeau2i1zLCjMOf47GHl-i5yE",
        "use": "sig",
        "kid": "ios-instance-key-1"
      }
    ]
  },
  "apple_attestation_object": "o2NmbXRxYXBwbGUtYXBwYXR0ZXN0Z2F0dFN0bXS...<Base64-kodiertes CBOR>...==",
  "nonce": "Tm9uY2VfaW9zX2RjcjAwMQ",
  "signed_hash_puk_client_sig": "MEUCIQD...<Base64url ECDSA-Signatur mit PrK.Client.Sig über SHA-256(PuK.Client.Sig || nonce)>..."
}
```

##### 5.1.2.2 Dynamic Client Registration Response (201 Created)

*Response-Schema:* [dcr-response.yaml](../../../src/schemas/dcr-response.yaml) (`ClientInformationResponse`). Es wird kein Registration Access Token ausgestellt; Operationen auf die eigene Registrierung (Lesen, Selbst-Deregistrierung, ab ZETA Stufe 3 Schlüssel-Rollover) autorisiert der Client per Client Assertion, die übrige Verwaltung unter `/zeta/*` per Verwaltungs-Token über den PEP ([zeta-guard-client-management.yaml](../../../src/openapi/zeta-guard-client-management.yaml), 2.0.0-draft). Das Feld `status` ist rein informativ – ob eine E-Mail-Bindung nötig ist, ergibt sich aus dem am Token-Endpunkt gewährten `scope`.

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: https://auth.example.com/register/zeta-client-ios-d4e5f6
```

```json
{
  "client_id": "zeta-client-ios-d4e5f6",
  "status": "pending_user_binding",
  "client_id_issued_at": 1748520000
}
```

#### 5.1.3 Authentifizierung & Autorisierung (OIDC Flow)

Der Token-Bezug für mobile Benutzer erfolgt über den standardisierten **OpenID Connect (OIDC) Authorization Code Flow** mit **Pushed Authorization Requests (PAR, RFC 9126)** und **PKCE (RFC 7636)**. Der ZETA Guard Authorization Server (AuthS) ist dabei Authorization Server für den ZETA Client (äußerer Flow) und agiert zugleich als **OIDC Relying Party** gegenüber dem sektoralen IDP der TI-Föderation (innerer Flow). Beide Flows beginnen jeweils mit einem PAR. Der nachfolgend beschriebene Ablauf ist für alle mobilen Client-Varianten (Apple, Android, Software) identisch (A_29659-01).

**Vorbedingungen:**

- Die Service Discovery ist abgeschlossen; der Client kennt die Endpunkte des AuthS (siehe [Kapitel 3](#3-discovery-und-konfiguration)).
- Der Client wurde per DCR registriert (Status `pending_user_binding` oder `bound`) und besitzt `PrK.Client.Sig` / `PuK.Client.Sig` sowie zwei registrierte `redirect_uris` – `oidc_redirect_uri` (Pfad `.../oidc`, SekIDP-Flow) und `app_redirect_uri` (Pfad `.../app`, ZETA-Guard-Flow) (siehe [5.4](#54-native-mobile-apps-universal-links--app-links-für-mehrere-clients)).
- Der AuthS ist als Relying Party beim Federation Master registriert.
- App-Link / Universal-Link für ZETA Client und Authenticator-Modul sind im Betriebssystem registriert.

Der Gesamtablauf gliedert sich in drei Teilflows (A–C):

![Abbildung 9: Übersicht OIDC-Authentifizierung mobiler Clients](../../../images/zeta-flows/Abb-ZETA-OIDC-Authentifizierung-mobiler-Clients.svg)

##### 5.1.3.1 Teilflow (A): Authorization Request mit äußerem und innerem PAR

Der ZETA Client startet die Autorisierung. Beide Auth Code Flows verwenden einen Pushed Authorization Request (PAR, RFC 9126):

- **Äußerer PAR (ZETA Guard Auth Code Flow):** Der ZETA Client übergibt seine Autorisierungsparameter per `POST /par` an den `pushed_authorization_request_endpoint` des AuthS und ruft den `authorization_endpoint` anschließend nur noch mit der erhaltenen `request_uri_app` auf.
- **Innerer PAR (SekIDP Auth Code Flow):** Der AuthS reicht als OIDC Relying Party seinerseits einen PAR beim sektoralen IDP ein.

Client und AuthS verwenden jeweils eigenes PKCE-Material (`*_app` bzw. `*_as`).

**Äußerer PAR – ZETA Client → AuthS:**

- *(01) PKCE erzeugen:* Der Client erzeugt `code_verifier_app`, `code_challenge_app = S256(code_verifier_app)` sowie `state_app`.
- *(02) POST /par:* Der Client sendet den Pushed Authorization Request an den `pushed_authorization_request_endpoint` des AuthS (aus `as-well-known`) und authentisiert sich dabei per `private_key_jwt` mit einer Client Assertion (signiert mit `PrK.Client.Sig`). Parameter: `{response_type=code, client_id, redirect_uri=app_redirect_uri, oidc_redirect_uri, code_challenge_app, code_challenge_method=S256, scope, state_app, idp_iss}`. `idp_iss` ist der vom Fach-Client gewählte sektorale IDP.
- *(03) Validierung:* Der AuthS validiert die Client Assertion und die Request-Parameter, prüft, dass `redirect_uri` eine bei der Registrierung hinterlegte URI ist (A_30629), speichert die Parameter und erzeugt eine `request_uri_app`.
- *(04) 201 Created:* Antwort `{request_uri_app, expires_in}` (60 s). Die `request_uri_app` ist nur einmal einlösbar; die Gültigkeit deckt den Wechsel in den User Agent ab und liegt unter der des inneren PAR beim IDP (max. 90 s), vgl. RFC 9126, Abschnitt 2.2.
- *(05) GET /authorize:* Der Client ruft den `authorization_endpoint` des AuthS nur mit `?client_id&request_uri=request_uri_app` auf. Die eigentlichen Autorisierungsparameter werden nicht mehr über den User Agent übertragen.

**Innerer PAR – AuthS → sektoraler IDP:**

- *(06) PKCE des AuthS:* Der AuthS erzeugt eigenes PKCE-Material (`code_verifier_as`, `code_challenge_as`), `state_as` und eine `nonce` für das ID Token.
- *(07)–(11) Optional – Entity Statement des IDP:* Ist das Entity Statement des IDP unbekannt oder abgelaufen, lädt der AuthS es über `GET /.well-known/openid-federation` (07)–(08), fragt beim Federation Master das Subordinate Statement zu `idp_iss` an (09)–(10), validiert die Trust Chain und importiert Signaturschlüssel sowie OP-Metadaten (PAR-, Authorization-, Token-Endpunkt) (11).
- *(12) POST /PAR:* Der AuthS sendet den inneren PAR (mTLS, `self_signed_tls_client_auth`) mit `{client_id, redirect_uri=oidc_redirect_uri, response_type=code, code_challenge_as, code_challenge_method=S256, scope, claims, acr_values, nonce, state_as}` an den IDP. `oidc_redirect_uri` ist der für den SekIDP-Flow bestimmte Redirection-Endpunkt der OIDC Relying Party (AuthS) und wird im **Entity Statement des AuthS** geführt.
- *(13)–(17) Optional – Entity Statement des Fachdienstes:* Bei Bedarf lädt der IDP die Entity Configuration des AuthS über `GET <issuer>/.well-known/openid-federation` (Entity Identifier = `issuer`), verifiziert sie beim Federation Master, führt die Automatic Registration durch und importiert die Schlüssel (Signatur und Verschlüsselung) des Fachdienstes.
- *(18)–(19) 201 Created:* Der IDP validiert den PAR – u. a. `oidc_redirect_uri` gegen die im **AS-Entity-Statement** geführten `redirect_uris`, Scopes, Claims und TLS-Clientzertifikat –, erzeugt eine `request_uri` und antwortet mit `{request_uri, expires_in}` (max. 90 s). Die Schritte (13)–(19) führt der IDP nach gemSpec_IDP_Sek aus.
- *(20) 302 Found:* Der AuthS beantwortet den `GET /authorize` des Clients mit einer Weiterleitung an den `authorization_endpoint` des IDP (`?client_id&request_uri`).

![Abbildung 10: OIDC Authorization Request mit äußerem und innerem PAR](../../../images/zeta-flows/Abb-ZETA-OIDC-Authorization-Request-mit-äußerem-und-innerem-PAR.svg)

##### 5.1.3.2 Teilflow (B): Nutzerauthentisierung am sektoralen IDP

Die Authentisierung des Nutzers erfolgt über das Authenticator-Modul des sektoralen IDP. Das Ergebnis wird per App-Link / Universal-Link an den ZETA Client zurückgegeben.

- *(01) Authenticator öffnen:* Der Client öffnet das Authenticator-Modul (Deep-Link / Universal-Link) mit `{client_id, request_uri}`.
- *(02) GET /auth:* Das Authenticator-Modul ruft den Authorization-Endpunkt des IDP mit `{client_id, request_uri}` auf.
- *(03) Consent:* Der IDP prüft die `request_uri` (Bezug zum inneren PAR) und stellt die Consent-Abfrage gemäß Claims zusammen.
- *(04)–(07) Authentisierung:* Der IDP fordert über das Authenticator-Modul Authentisierung und Consent an; der Nutzer authentisiert sich mit seiner GesundheitsID (eGK+PIN / eID) und gibt den Consent frei.
- *(08) Code-Erzeugung:* Der IDP erzeugt den `AUTHORIZATION_CODE (IDP)` (Gültigkeit max. 90 s).
- *(09) 302 Found:* Der IDP antwortet mit `Location: <oidc_redirect_uri>?code=AUTH_CODE_IDP&state=state_as`.
- *(10) App-Link Rücksprung:* Das Betriebssystem stellt den App-Link / Universal-Link der ZETA Client App zu (`{code=AUTH_CODE_IDP, state=state_as}`). Der Client reicht `code` und `state_as` unverändert an den AuthS weiter; `state_as` prüft der AuthS als Relying Party.

Der ZETA Client setzt die Schritte (01) und (10) um (A_29671-01); die übrigen Schritte führen IDP und Authenticator-Modul aus.

![Abbildung 11: OIDC Nutzerauthentisierung am sektoralen IDP](../../../images/zeta-flows/Abb-ZETA-OIDC-Nutzerauthentisierung.svg)

##### 5.1.3.3 Teilflow (C): Token-Bezug, E-Mail-Bindung und Ausstellung der ZETA Token

Im inneren Flow löst der AuthS den IDP-Code ein und gewinnt die Identitäts-Claims. Im äußeren Flow trifft die Policy Engine die Zugriffsentscheidung und der AuthS stellt die DPoP-gebundenen ZETA Token aus. Befindet sich der Client noch im Status `pending_user_binding`, schließt der Nutzer zuvor die TOFU-E-Mail-Bindung ab.

**Innerer Flow – Token-Bezug beim sektoralen IDP:**

> Beide Auth Code Flows enden über denselben App-/Universal-Link in der App. Der ZETA Client erkennt am **Pfad** der eingehenden `redirect_uri`, welcher AuthS-Endpunkt zu verwenden ist: `.../oidc` (`oidc_redirect_uri`) → `redirection_endpoint` (aus `as-well-known`, **nicht** `/token`) für den SekIDP-Flow; `.../app` (`app_redirect_uri`) → `token_endpoint` für den ZETA-Guard-Flow.

- *(01) GET <oidc_redirect_uri>:* Der Client folgt der Redirection an den `redirection_endpoint` des AuthS (nicht `/token`) mit `{code=AUTH_CODE_IDP, state=state_as}`.
- *(02) POST /token:* Der AuthS löst den Code beim IDP ein (mTLS) mit `{grant_type=authorization_code, code=AUTH_CODE_IDP, code_verifier=code_verifier_as, client_id, oidc_redirect_uri}`.
- *(03)–(04) 200 OK:* Der IDP prüft das TLS-Clientzertifikat und `code_verifier_as`, invalidiert den `AUTHORIZATION_CODE` und liefert `{id_token (JWE, ECDH-ES/A256GCM, signiert ES256), access_token, token_type=Bearer, expires_in}`.
- *(05) ID Token verarbeiten:* Der AuthS entschlüsselt und verifiziert das ID Token (Signatur via `kid`/`x5c`, `iss`/`aud`/`nonce`/`exp`) und extrahiert die Identitäts-Claims (KVNR, `acr`, `amr`, ...).

**Äußerer Flow – Token Request und Policy-Entscheidung:**

- *(06)–(07) 302 Found:* Der AuthS erzeugt den `AUTHORIZATION_CODE (AS)` (höchstens 60 s einlösbar, A_30629) und leitet den Client zurück (`Location: <app_redirect_uri>?code=AUTH_CODE_AS&state=state_app`). Der Client prüft `state_app`. Die Policy-Entscheidung folgt erst am Token-Endpunkt.
- *(08)–(09) GET /nonce:* Der Client bezieht eine Nonce und bestimmt aus dem `Date`-Header den Serverzeit-Offset.
- *(10) DPoP-Schlüssel, DPoP Proof und Client Statement:* Der Client erzeugt ein DPoP-Schlüsselpaar (`PrK.DPoP.Sig` / `PuK.DPoP.Sig`), einen DPoP Proof mit der Nonce und das `client_statement` mit derselben Nonce in der Posture (A_30515; Android: [5.2.3](#523-authentifizierung--autorisierung-oidc-flow), Apple: [4.2.3](#423-client-statement-mit-apple-app-attest), Software: [4.3.3](#433-client-statement-bei-software-attestation)).
- *(11) POST /token (DPoP):* Der Client ruft den `token_endpoint` mit dem `DPoP`-Header und `{grant_type=authorization_code, code=AUTH_CODE_AS, code_verifier=code_verifier_app, client_id, redirect_uri=app_redirect_uri, resource, scope, client_assertion}` auf. Die Client Assertion (signiert mit `PrK.Client.Sig`) enthält das `client_statement`. Bis zum Stichtag nach A_30193 akzeptiert der AuthS bei `authorization_code` auch einen DPoP Proof ohne Nonce.
- *(12) Prüfung:* Der AuthS prüft und verbraucht die Nonce, verifiziert `code_verifier_app` gegen `code_challenge_app`, den DPoP Proof, die Client Assertion gegen den registrierten `PuK.Client.Sig` und das `client_statement` (A_30187, A_30508).
- *(13)–(15) Policy Engine:* Der AuthS erstellt den Policy Engine Input (Identitäts-Claims, Posture, Kontext) und fragt die Policy Engine (`POST /v1/data/authz`). Bei `deny` folgt (63).
- *(16) Bindungszustand:* Bei `allow` prüft der AuthS, ob für die Identität (KVNR) an diesem ZETA Guard bereits eine verifizierte E-Mail-Adresse (F1) gebunden ist. Im Status `pending_user_binding` folgt die E-Mail-Bindung (17)–(59), im Status `bound` die Ausstellung der vollen Token (60)–(62).

**E-Mail-Bindung (TOFU) – nur im Status `pending_user_binding`:**

Vor der E-Mail-Verifikation stellt der Token-Endpunkt keine vollen Token aus, sondern ein reduziertes, DPoP-gebundenes E-Mail-Binding-Token ohne Refresh Token und ohne Ressourcen-Scopes, höchstens 15 Minuten gültig (A_30714). Es trägt als `aud` die Client-Management-API (`<issuer>/zeta/`). Alle Aufrufe an `/zeta/identity/*` laufen über den PEP, der Token, DPoP Proof und Scope prüft und weiterleitet.

- *Identität neu (17)–(24):* Der AuthS antwortet mit dem E-Mail-Binding-Token und `scope="zeta:email-binding zeta:email-verify"` (17). Der Nutzer gibt seine E-Mail-Adresse ein (18)–(19); der Client sendet `POST /zeta/identity/bind-email {email}` mit `Authorization: DPoP <E-Mail-Binding-Token>` und DPoP Proof (20)–(21). Der AuthS erzeugt ein OTP (8 Stellen, 10 Minuten gültig, höchstens eine offene Challenge, A_30717) und sendet es an die gelieferte Adresse (22)–(23). Antwort: `202 Accepted {challenge_type: "email_otp", expires_in}` (24).
- *Identität bekannt, E-Mail bereits gebunden (25)–(27):* Der AuthS erzeugt ein OTP, sofern weder eine Challenge noch eine Wiederherstellung offen ist, und sendet es ausschließlich an die **gespeicherte** Adresse (A_30716). Er antwortet mit dem E-Mail-Binding-Token, `scope="zeta:email-verify"` und einem maskierten `email_hint` (z. B. `a***@d***.de`). Ohne Scope `zeta:email-binding` kann der Client keine abweichende Adresse einreichen.
- *Optional – OTP-Mail nicht angekommen (28)–(31):* `POST /zeta/identity/bind-email/resend`; der AuthS sendet das OTP erneut an die Adresse der offenen Challenge und antwortet mit `202 Accepted`, bei Unterschreiten des Mindestabstands oder Erreichen der Obergrenze mit `429` (A_30717).
- *Optional – gespeicherte Adresse verloren, Wiederherstellung (32)–(50):* Der Client fragt über `GET /zeta/identity/recovery` die aktiven Verfahren und die Zahl der verlangten Nachweise ab (32)–(34), startet über `POST /zeta/identity/recovery` mit der neuen Adresse (35)–(38) und bestätigt deren OTP über `POST /zeta/identity/recovery/verify` (39)–(41). Je verlangtem Nachweis fordert er für WV2 über `POST /zeta/identity/recovery/send-code` einen Code an eine Wiederherstellungsadresse an (42)–(45) und weist ein Verfahren über `POST /zeta/identity/recovery/proof` nach (46)–(50). Mit dem letzten Nachweis bindet der AuthS die neue Adresse als F1, entfernt die übrigen Registrierungen der Identität und setzt den Status auf `bound`; danach folgt der Token Exchange (58). In ZETA Stufe 2 stehen die Verfahren WV1, WV2 und WV4 zur Verfügung. Für WV4 legt die Krankenkasse mit einem Token aus dem Token Exchange mit ihrer SMC-B über `POST /zeta/identity/recovery-grant` eine Freigabe an und übergibt den Freigabecode auf eigenem Weg; der Client weist ihn mit dem Verfahren `insurer_grant` nach (A_30745).
- *OTP-Bestätigung (51)–(57, nicht nach Wiederherstellung):* Der Nutzer gibt den OTP-Code ein (51)–(52); der Client sendet `POST /zeta/identity/bind-email/verify {verify_type: "email_otp", code}` mit dem E-Mail-Binding-Token, ohne `transaction_id` (53)–(54). Der AuthS prüft Token (Scope `zeta:email-verify`), DPoP Proof und OTP, verknüpft die E-Mail-Adresse (F1) und setzt den Status von `pending_user_binding` auf `bound` (55, A_30709). Er benachrichtigt über den neuen Client (56: E-Mail an F1, Push an die übrigen Clients) und antwortet mit `204 No Content` (57).
- *(58)–(59) Token Exchange:* Der Client tauscht das E-Mail-Binding-Token gegen volle Token: `POST /token` mit DPoP Proof (derselbe DPoP-Schlüssel wie beim initialen Token Request) und `{grant_type=urn:ietf:params:oauth:grant-type:token-exchange, subject_token=<E-Mail-Binding-Token>, subject_token_type=urn:ietf:params:oauth:token-type:access_token, client_assertion}`. Der AuthS prüft `subject_token` (client_id, Identität, DPoP-Schlüssel), Client Assertion und Status `bound`; ohne Status `bound` lehnt er mit `400 invalid_grant` ab (A_30718). Läuft das E-Mail-Binding-Token vorher ab, beginnt der Client erneut mit Teilflow (A).

**Ausstellung der ZETA Token:**

- *Status `bound`:* Es folgt kein Bindeschritt und kein OTP; die vollen Token werden direkt auf den Token Request (11) ausgestellt.
- *(60)–(62) 200 OK:* Der AuthS stellt `{access_token (DPoP-gebunden), refresh_token, token_type=DPoP, expires_in}` aus. Ab ZETA Stufe 3 enthält die Antwort bei Hardware-Attestierung (Apple, Android) zusätzlich den `zeta_attestation_token`, den der Client für eine spätere Registrierung im Fast-Path aufbewahrt (siehe [5.1.2](#512-dynamic-client-registration-dcr)).
- *(63) 403 Forbidden:* Bei `deny` antwortet der AuthS mit `access_denied` bzw. `insufficient_acr` (T15/T16) und den Ablehnungsgründen (`reasons`).

Jedes Access Token hat genau eine Audience. Ein Token für die Client-Management-API bezieht der Client bei Bedarf per Refresh mit `resource` = `<issuer>/zeta/` (siehe [7.5](#75-session-erneuern-refresh-token)). Der ZETA Client besitzt nun ein DPoP-gebundenes Access Token und kann auf den Resource Server zugreifen (siehe [Kapitel 7](#7-zugriff-auf-den-resource-server)).

![Abbildung 12: OIDC Token-Bezug, E-Mail-Bindung und Ausstellung der ZETA Token](../../../images/zeta-flows/Abb-ZETA-OIDC-Token-Bezug.svg)

---

### 5.2 Android Clients mit Android Key Attestation

Android-Clients nutzen den **Android Keystore** mit **TEE (Trusted Execution Environment)** oder **StrongBox** zur hardwaregebundenen Schlüsselerzeugung. Zusätzlich kann die **Google Play Integrity API** zur App-Integritätsprüfung eingesetzt werden.

#### 5.2.1 Client Installation und Schlüsselgenerierung

- *(01)–(04) Client Instance Key:* Das Schlüsselpaar (`PrK.Client.Sig` / `PuK.Client.Sig`) wird über `KeyStore.generateKey` im TEE/StrongBox erzeugt; der Client erhält eine Referenz (Alias).
- *(05) Hash berechnen:* `hash_puk_client_sig = SHA-256(PuK.Client.Sig)`.
- *(06)–(09) Attestation Key:* Ein dedizierter Attestation Key (`PrK.AK.Sig` / `PuK.AK.Sig`) wird mit `AttestationChallenge = hash_puk_client_sig` erzeugt. Android liefert dabei die `android_key_attestation_certificate_chain`.
- *(10)–(13) Besitznachweis:* Der Client signiert `hash_puk_client_sig` mit `PrK.Client.Sig` → `signed_hash_puk_client_sig`. Das ist die Legacy-Form ohne `nonce` (bis zum Stichtag nach A_30193); mit `nonce` erzeugt der Client die Signatur erst bei der Registrierung ([5.2.2](#522-dynamic-client-registration-dcr)).
- *(14)–(15) Play Integrity (optional):* Über `requestIntegrityToken(nonce = hash_puk_client_sig)` wird ein Geräte- und App-Integritätstoken eingeholt.

![Abbildung 13: Schlüsselgenerierung auf Android](../../../images/zeta-flows/Abb-ZETA-Schlüsselgenerierung-Android.svg)

#### 5.2.2 Dynamic Client Registration (DCR)

Der Ablauf entspricht dem der Apple-Clients (siehe [5.1.2](#512-dynamic-client-registration-dcr)): keine Nutzerinteraktion bei der Registrierung, TOFU-E-Mail-Bindung erst nach der OIDC-Nutzerauthentisierung (siehe [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)). Die Schrittnummern beziehen sich auf [Abbildung 7](#ablauf-der-registrierung-mobiler-clients), Zweig „Hardware Attestation: Android (Keystore, TEE, StrongBox)“.

- *(04) POST /register:* Der Client sendet `attestation_type: "android"`, `android_key_attestation_certificate_chain` (deren Blatt-Zertifikat `PuK.AK.Sig` trägt), `PuK.Client.Sig` (in `jwks`), `platform`, `product_id`, `product_version`, `nonce`, `signed_hash_puk_client_sig`, die beiden `redirect_uris`, `grant_types` inkl. `authorization_code` und optional `play_integrity_token` (siehe Hinweis in [5.1.2](#512-dynamic-client-registration-dcr)). Die `nonce` holt der Client vorher über `GET /nonce` (A_30190); `signed_hash_puk_client_sig` ist die Signatur mit `PrK.Client.Sig` über SHA-256(`PuK.Client.Sig` ‖ nonce). Ohne `nonce` gilt die Legacy-Form über SHA-256(`PuK.Client.Sig`) nur bis zum Stichtag nach A_30193. Die `attestationChallenge` bleibt SHA-256(`PuK.Client.Sig`).
- *(05) Nonce und Besitznachweis:* Der AuthS prüft und verbraucht zuerst die `nonce` (A_30515) und prüft `signed_hash_puk_client_sig` mit `PuK.Client.Sig`.
- *(06)–(08) Zertifikatskette:* Der AuthS validiert die Kette gegen die Google Hardware Attestation Root CA (06), prüft, dass ausschließlich das Blattzertifikat die KeyDescription-Extension trägt, und entnimmt ihr `attestationChallenge`, `attestationApplicationId`, `osVersion`, `osPatchLevel` und `rootOfTrust` (07). Er prüft `attestationChallenge` = SHA-256(`PuK.Client.Sig`) und `attestationApplicationId` gegen die App-Identität der `product_id` (08) (A_30628, A_29740-01).
- *(09)–(11) Play Integrity (optional):* Der AuthS entschlüsselt das `play_integrity_token`, prüft, dass dessen `nonce` SHA-256(`PuK.Client.Sig`) entspricht (nicht die Nonce aus `GET /nonce`), und wertet die Verdicts aus (A_30628). Nach gemSpec_ZETA 5.3.2.2 unterstützt der AuthS diese Prüfung noch nicht; wie das Token entschlüsselt wird, ist noch nicht entschieden.
- *(13) Pinning:* Der AuthS pinnt `attestation_type`, `platform`, `product_id` und `ak_jkt` im Registrierungsdatensatz (`binding_status: pinned`, A_30186).
- *(14)–(15) 201 Created:* Der AuthS legt den Client im Status `pending_user_binding` an (A_30709) und antwortet mit `{client_id, status: "pending_user_binding"}`.
- *(16)–(26) Fast-Path (ab ZETA Stufe 3):* Mit einem gültigen `zeta_attestation_token` eines anderen ZETA Guard registriert sich der Client wie in [5.1.2](#512-dynamic-client-registration-dcr) beschrieben ohne erneute Hardware-Attestierung und ohne erneute E-Mail-Bindung (`status: "bound"`). `attestation_pop` ist unter Android eine Signatur mit `PrK.AK.Sig` über SHA-256(`PuK.Client.Sig` ‖ nonce) (24).

##### 5.2.2.1 Dynamic Client Registration Request

- **Pfad:** gemäß [OAuth-Authorization-Server Well-known](../../../src/schemas/as-well-known.yaml) Discovery (z. B. `/register`)
*Request-Schema:* [dcr-request.yaml](../../../src/schemas/dcr-request.yaml) (Variante: Android Attestation)

```http
POST /register HTTP/1.1
Host: auth.example.com
Content-Type: application/json
```

```json
{
  "attestation_type": "android",
  "client_name": "Tablet-Praxishelfer v2.0",
  "platform": "android",
  "product_id": "gematik-example-app-android",
  "product_version": "2.0.0",
  "token_endpoint_auth_method": "private_key_jwt",
  "grant_types": [
    "authorization_code",
    "urn:ietf:params:oauth:grant-type:token-exchange",
    "refresh_token"
  ],
  "redirect_uris": [
    "https://app.example-hersteller.de/cb/praxishelfer/oidc",
    "https://app.example-hersteller.de/cb/praxishelfer/app"
  ],
  "jwks": {
    "keys": [
      {
        "kty": "EC",
        "crv": "P-256",
        "x": "nhaMJ695db4W3Y6Y52OA9mbOOMrIiom6bfeNDQ904fQ",
        "y": "of8ed_4onEcEauajerl_DMmgN3aHxRJWa9r3zCDQFBM",
        "use": "sig",
        "kid": "android-instance-key-1"
      }
    ]
  },
  "android_key_attestation_certificate_chain": [
    "MIIFzDCCA7SgAwIBAgIR...<Blatt-Zertifikat (C.AK.Sig)>...",
    "MIIFvTCCA6WgAwIBAgIT...<Intermediate CA>...",
    "MIIDuzCCAqOgAwIBAgIG...<Google HW Attestation Root CA>..."
  ],
  "nonce": "QW5kcm9pZF9kY3Jfbm9uY2",
  "signed_hash_puk_client_sig": "MEQCID7sNsjdi9Nskd...<Base64url ECDSA-Signatur mit PrK.Client.Sig über SHA-256(PuK.Client.Sig || nonce)>...",
  "play_integrity_token": "eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6...<Base64 Token>..."
}
```

##### 5.2.2.2 Dynamic Client Registration Response (201 Created)

*Response-Schema:* [dcr-response.yaml](../../../src/schemas/dcr-response.yaml) (`ClientInformationResponse`). Es wird kein Registration Access Token ausgestellt; Operationen auf die eigene Registrierung (Lesen, Selbst-Deregistrierung, ab ZETA Stufe 3 Schlüssel-Rollover) autorisiert der Client per Client Assertion, die übrige Verwaltung unter `/zeta/*` per Verwaltungs-Token über den PEP ([zeta-guard-client-management.yaml](../../../src/openapi/zeta-guard-client-management.yaml), 2.0.0-draft). Das Feld `status` ist rein informativ – ob eine E-Mail-Bindung nötig ist, ergibt sich aus dem am Token-Endpunkt gewährten `scope`.

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: https://auth.example.com/register/zeta-client-android-g7h8i9
```

```json
{
  "client_id": "zeta-client-android-g7h8i9",
  "status": "pending_user_binding",
  "client_id_issued_at": 1748520000
}
```

#### 5.2.3 Authentifizierung & Autorisierung (OIDC Flow)

Der OIDC-Ablauf (Authorization Request mit äußerem und innerem PAR, Nutzerauthentisierung am sektoralen IDP, Token-Bezug, E-Mail-Bindung und Ausstellung der ZETA Token) ist für alle mobilen Client-Varianten identisch und in [5.1.3](#513-authentifizierung--autorisierung-oidc-flow) vollständig beschrieben.

**Client Statement mit Android Attestation** (A_29809-01): Für den Token Request (Schritt (10) in [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)) erhebt der Client das Client Statement wie folgt:

- *(01)–(02) Nonce abholen:* `GET /nonce` am AuthS.
- *(03)–(04) Posture-Erhebung:* OS-Version, Security Patch Level, Hersteller, Modell, Verified Boot und App-Signaturinformationen über native Android-APIs ([posture-android.yaml](../../../src/schemas/posture-android.yaml)).
- *(05) clientDataHash:* SHA-256(`jkt` von `PuK.Client.Sig` ‖ base64url-dekodierte Nonce), ohne Posture-Daten. Die Posture-Daten schützt die Signatur der Client Assertion mit `PrK.Client.Sig`.
- *(06)–(09) Signatur:* Der Client signiert `clientDataHash` im TEE / StrongBox mit `PrK.AK.Sig` (SHA256withECDSA) → `signed_client_data_hash`.
- *(10)–(11) Play Integrity (optional):* `IntegrityTokenProvider.request(requestHash = Base64url(clientDataHash))` liefert ein von Google signiertes `integrityToken`.
- *(12) Client Statement:* `posture` mit den Posture-Daten im Klartext, `nonce`, `signed_client_data_hash` und gegebenenfalls `play_integrity_token`.
- *(13) Fallback:* Ohne Hardware-Attestierung erzeugt der Client das Client Statement der [Software-Attestierung](#433-client-statement-bei-software-attestation).

Der AuthS prüft die Android-Posture im Token Request gegen den gepinnten Attestation Key (A_30349, A_30187).

![Abbildung 14: Client Statement mit Android Attestation](../../../images/zeta-flows/Abb-ZETA-Client-Statement-mit-Android-Attestation.svg)

---

### 5.3 Mobile Clients mit Software Attestation

Mobile Clients, auf denen keine hardwaregestützte Attestierung möglich ist (A_30480-01), z. B. ohne TEE/StrongBox bzw. Play Integrity auf Android oder ohne Secure Enclave bzw. App Attest auf iOS, können den Software-Attestation-Fallback nutzen. Das Vertrauensniveau ist entsprechend niedriger.

#### 5.3.1 Client Installation und Schlüsselgenerierung

Die Schlüsselgenerierung erfolgt wie bei stationären Clients (siehe [4.3.1](#431-client-installation-und-schlüsselgenerierung)): Ist ein Hardware-Sicherheitsmodul vorhanden (TEE/StrongBox, Secure Enclave), erzeugt der Client `PrK.Client.Sig` dort als nicht exportierbaren Schlüssel (A_30481). Nur ohne Hardware-Sicherheitsmodul erzeugt er ihn in Software und speichert ihn verschlüsselt, nie im Klartext (Tab-ZETA-Client-Keys, A_30482).

#### 5.3.2 Dynamic Client Registration (DCR)

Die Registrierung erfolgt wie bei der stationären Software-Attestation, ergänzt um die für den OIDC-Flow benötigten `redirect_uris`. Wie bei den Hardware-Varianten erfolgt die TOFU-E-Mail-Bindung erst nach der OIDC-Nutzerauthentisierung (siehe [5.1.3.3](#5133-teilflow-c-token-bezug-e-mail-bindung-und-ausstellung-der-zeta-token)). Einen Fast-Path gibt es für Software-Attestation nicht, da kein `zeta_attestation_token` ausgestellt wird. Die Schrittnummern beziehen sich auf [Abbildung 7](#ablauf-der-registrierung-mobiler-clients), Zweig „Software Attestation (Legacy OIDC DCR)“.

- *Vorbereitung (in der Abbildung nicht dargestellt):* Der Client ruft über `GET /nonce` eine frische Nonce ab und bildet `signed_hash_puk_client_sig` (SOLL, A_30191; Ablauf nach A_30478).
- *(12) POST /register:* Der Client sendet `client_name`, `grant_types` (inkl. `authorization_code`), `jwks` (mit `PuK.Client.Sig`), `token_endpoint_auth_method` und die beiden `redirect_uris` (siehe Hinweis in [5.1.2](#512-dynamic-client-registration-dcr)), dazu `attestation_type` = `software`, `platform`, `product_id` und `product_version` (A_30478) sowie `nonce` und `signed_hash_puk_client_sig` über SHA-256(`PuK.Client.Sig` ‖ nonce); siehe den Hinweis in Kapitel [4.3.2](#432-dynamic-client-registration-dcr). Der AuthS prüft und verbraucht zuerst die `nonce` (A_30515) und prüft `signed_hash_puk_client_sig` (sofern übermittelt; bei Fehlschlag Ablehnung, A_30192). Fehlen beide, nimmt er die Registrierung bis zum Stichtag nach A_30193 an und protokolliert das Fehlen. Fehlt `attestation_type`, gilt `software` (A_30192).
- *(13) Pinning:* Der AuthS pinnt `attestation_type: "software"` sowie – sofern übermittelt – `platform` und `product_id` (kein `ak_jkt`, A_30186).
- *(14)–(15) 201 Created:* Der AuthS legt den Client im Status `pending_user_binding` an (A_30709) und antwortet mit `{client_id, status: "pending_user_binding"}`.

##### 5.3.2.1 Dynamic Client Registration Request

- **Pfad:** gemäß [OAuth-Authorization-Server Well-known](../../../src/schemas/as-well-known.yaml) Discovery (z. B. `/register`)
*Request-Schema:* [dcr-request.yaml](../../../src/schemas/dcr-request.yaml) (Variante: Legacy / Software Attestation)

```http
POST /register HTTP/1.1
Host: auth.example.com
Content-Type: application/json
```

```json
{
  "attestation_type": "software",
  "client_name": "ZETA Mobile Fallback v1.0",
  "platform": "android",
  "product_id": "gematik-example-app-android",
  "product_version": "1.0.0",
  "token_endpoint_auth_method": "private_key_jwt",
  "grant_types": [
    "authorization_code",
    "urn:ietf:params:oauth:grant-type:token-exchange",
    "refresh_token"
  ],
  "redirect_uris": [
    "https://app.example-hersteller.de/cb/zeta-mobile/oidc",
    "https://app.example-hersteller.de/cb/zeta-mobile/app"
  ],
  "jwks": {
    "keys": [
      {
        "kty": "EC",
        "crv": "P-256",
        "x": "GtFEY1FxdeXjRBGAK92aKwRa1D4rGSpHgmSq4KebGbI",
        "y": "hz9VtZfz9crpX5IxwAl0cdZTs-UkVARG2KnQDggHw6k",
        "use": "sig",
        "kid": "mobile-sw-key-001"
      }
    ]
  },
  "nonce": "TW9iaWxlX3N3X25vbmNlMD",
  "signed_hash_puk_client_sig": "MEUCIQD...<Base64url ECDSA-Signatur mit PrK.Client.Sig über SHA-256(PuK.Client.Sig || nonce)>..."
}
```

##### 5.3.2.2 Dynamic Client Registration Response (201 Created)

*Response-Schema:* [dcr-response.yaml](../../../src/schemas/dcr-response.yaml) (`ClientInformationResponse`). Es wird kein Registration Access Token ausgestellt; Operationen auf die eigene Registrierung (Lesen, Selbst-Deregistrierung, ab ZETA Stufe 3 Schlüssel-Rollover) autorisiert der Client per Client Assertion, die übrige Verwaltung unter `/zeta/*` per Verwaltungs-Token über den PEP ([zeta-guard-client-management.yaml](../../../src/openapi/zeta-guard-client-management.yaml), 2.0.0-draft). Das Feld `status` ist rein informativ – ob eine E-Mail-Bindung nötig ist, ergibt sich aus dem am Token-Endpunkt gewährten `scope`.

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: https://auth.example.com/register/zeta-client-mobile-sw-j0k1l2
```

```json
{
  "client_id": "zeta-client-mobile-sw-j0k1l2",
  "status": "pending_user_binding",
  "client_id_issued_at": 1748520000
}
```

#### 5.3.3 Authentifizierung & Autorisierung (OIDC Flow)

Der OIDC-Ablauf (Authorization Request mit äußerem und innerem PAR, Nutzerauthentisierung am sektoralen IDP, Token-Bezug, E-Mail-Bindung und Ausstellung der ZETA Token) ist für alle mobilen Client-Varianten identisch und in [5.1.3](#513-authentifizierung--autorisierung-oidc-flow) vollständig beschrieben.

---

### 5.4 Native mobile Apps: Universal Links / App Links für mehrere Clients

Mehrere native Apps auf demselben Endgerät können denselben ZETA Guard Authorization Server und Resource Server nutzen. Jede App ist dabei ein eigener OAuth-Client mit eigener `client_id` und eigener `redirect_uris`-Registrierung (siehe DCR, [`POST /register`](../../../src/schemas/dcr-request.yaml)).

Je App werden **zwei** `redirect_uris` registriert – eine je Auth Code Flow (siehe [5.1.3](#513-authentifizierung--autorisierung-oidc-flow)):

- `oidc_redirect_uri` (Pfad `.../oidc`) für den SekIDP Auth Code Flow,
- `app_redirect_uri` (Pfad `.../app`) für den ZETA Guard Auth Code Flow.

Beide Callbacks enden über denselben App-/Universal-Link in der App. Damit das mobile Betriebssystem die OIDC-Redirection (`302 Found` an die `redirect_uri`) eindeutig der richtigen App zustellt und der ZETA Client den richtigen AuthS-Endpunkt anspricht, gelten folgende Festlegungen gemäß [RFC 8252](https://www.rfc-editor.org/info/rfc8252) (OAuth 2.0 for Native Apps):

- **Claimed HTTPS Redirect-URIs (Universal Links / App Links):** Die `redirect_uris` sind HTTPS-URLs auf einer **vom App-Hersteller kontrollierten Domain** – nicht auf der AuthS-Domain. Die App kennt den AuthS-FQDN zur Entwicklungszeit nicht; er wird erst zur Laufzeit über `opr-well-known`/`as-well-known` aufgelöst. Die `redirect_uris` müssen daher AuthS-unabhängig sein.
- **Vorab-Registrierung bei der gematik:** Der Hersteller registriert die `redirect_uris` vorab bei der gematik. Nur so können sie (a) im AuthS hinterlegt werden – beim DCR (`POST /register`) prüft der AuthS, ob die übergebenen `redirect_uris` registriert sind (exakter String-Vergleich) – und (b) in das **Entity Statement des AuthS** aufgenommen werden, gegen das der sektorale IDP `oidc_redirect_uri` beim inneren PAR prüft. Beim äußeren PAR (`POST /par`) prüft der AuthS, dass `redirect_uri` (= `app_redirect_uri`) und `oidc_redirect_uri` zu den per DCR registrierten `redirect_uris` des Clients gehören.
- **Ein eigener Pfad je App und je Flow:** Jede App registriert ihre `redirect_uris` mit unterschiedlichem Pfad (z. B. `https://<App-FQDN>/cb/app-a/oidc` und `https://<App-FQDN>/cb/app-a/app`). Die App-Zuordnung erfolgt über Host und Pfad – **nicht** über Query-Parameter wie `client_id`. Der **letzte Pfad-Abschnitt** (`oidc` | `app`) bestimmt den Flow: Bei `.../oidc` reicht der ZETA Client den empfangenen Code an den `redirection_endpoint` des AuthS weiter (nicht `/token`), bei `.../app` an den `token_endpoint`.
- **OS-seitige Verknüpfung (Domain-Ownership):** Auf der App-Hersteller-Domain wird je Plattform eine Verknüpfungsdatei bereitgestellt, die App-Identitäten den jeweiligen Pfaden zuordnet:
  - iOS/iPadOS/macOS: `https://<App-FQDN>/.well-known/apple-app-site-association`
  - Android: `https://<App-FQDN>/.well-known/assetlinks.json`

  Beide Dateien können mehrere Apps (App IDs bzw. Package-Namen + Signatur-Fingerprints) enthalten. Dies ist eine **Deployment-Konfiguration** auf der App-Hersteller-Domain und kein Laufzeit-Flow; der App-Hersteller ist für die Bereitstellung und Pflege dieser Dateien verantwortlich.
- **Fallback „App nicht installiert":** Da die `redirect_uris` reguläre HTTPS-URLs sind, werden sie bei nicht installierter App im System-Browser geöffnet und können auf der App-Hersteller-Domain serverseitig verarbeitet werden (z. B. Hinweis-/Installationsseite).

Die `redirect_uris` sind ein Client-Attribut (auf der App-Hersteller-Domain) und werden per DCR beim AuthS registriert. Sie sind zu unterscheiden vom `redirection_endpoint` des AuthS: Dieser ist ein Server-Endpunkt **auf der AuthS-Domain**, an den der ZETA Client den im `.../oidc`-Callback erhaltenen IDP-Code weiterreicht; er wird – wie `authorization_endpoint`, `pushed_authorization_request_endpoint`, `token_endpoint`, `registration_endpoint`, `jwks_uri` – über das AuthS-`.well-known` (RFC 8414) verteilt. Die `redirect_uris` selbst werden **nicht** über das AuthS-`.well-known` verteilt.

---

## 6. Authentifizierung ohne Nutzer-Identität und Dienst-zu-Dienst Kommunikation

### 6.1 Authentifizierung ohne Nutzer-Identität (JWT-Bearer)

Für fachliche Aufrufe ohne Nutzerkontext (z. B. Abfrage des Verzeichnisdienstes) authentisiert sich der registrierte ZETA Client allein mit seiner kryptografischen Identität und seiner Posture über den Grant `urn:ietf:params:oauth:grant-type:jwt-bearer` (RFC 7523, A_29733-01). Die Registrierung erfolgt mit `grant_types` = `urn:ietf:params:oauth:grant-type:jwt-bearer` (zusätzlich zulässig nur `refresh_token`, Form (2) in [dcr-request.yaml](../../../src/schemas/dcr-request.yaml)); der Status ist `registered` bzw. nach dem ersten erfolgreichen Token Request `active` (A_30709).

- *(01) Beauftragung:* Der Fach-Client beauftragt den ZETA Client mit der Absicherung eines Requests.
- *(02) DPoP Key Pair:* Der ZETA Client erzeugt ein DPoP-Schlüsselpaar.
- *(03)–(04) GET /nonce:* Der Client bezieht eine Nonce und bestimmt aus dem `Date`-Header den Serverzeit-Offset.
- *(05) DPoP Proof:* mit der Nonce.
- *(06) JWT-Bearer Assertion:* selbst signiertes JWT nach RFC 7523, signiert mit `PrK.Client.Sig`: `iss` und `sub` = `client_id`, `aud` nach A_30835 (siehe [4.4](#44-token-exchange-post-token)), `exp`, `jti`, `nonce` und das `client_statement` mit derselben Nonce in der Posture ([client-assertion-jwt.yaml](../../../src/schemas/client-assertion-jwt.yaml)).
- *(07) POST /token:* `DPoP`-Header und im Body `grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer`, `assertion`, `client_id`, `scope` und `resource`. Eine zusätzliche `client_assertion` sendet der Client nicht; die `assertion` authentisiert ihn.
- *(08) Validierung:* Der AuthS prüft zuerst die Nonce (A_30515), dann die Assertion: Signatur gegen den registrierten `PuK.Client.Sig`, `iss`/`sub`, `aud`, `iat`, `exp` und Einmaligkeit von `jti` (A_30633). Außerdem prüft er DPoP Proof und `client_statement` (A_30187).
- *(09)–(11) Policy Engine:* Der Policy Engine Input enthält Client-Identität, Posture und Kontext, aber keine Nutzer-Identitäts-Claims.
- *(12) 200 OK:* DPoP-gebundenes Access Token (`token_type=DPoP`, `sub` = `client_id`, kein `profession_oid`) und Refresh Token.
- *(13) 403 Forbidden:* `access_denied` mit `reasons`.
- *(14) Rückgabe:* Der ZETA Client gibt das Ergebnis an den Fach-Client zurück.

![Abbildung 15: OAuth Client-Authentifizierung ohne Nutzer](../../../images/zeta-flows/Abb-ZETA-OAuth-Client-Authentifizierung-ohne-Nutzer.svg)

**Anfrage-Beispiel:**

```http
POST /token HTTP/1.1
Host: auth.example.com
Content-Type: application/x-www-form-urlencoded
DPoP: eyJ0eXAiOiJkcG9wK2p3dCIsImFsZyI6IkVTMjU2IiwiandrIjp7Imt0eSI6IkVDIiwiY3J2IjoiUC0yNTYiLCJ4Ijoi...

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Ajwt-bearer
&assertion=eyJ0eXAiOiJKV1QiLCJhbGciOiJFUzI1NiIsImp3ayI6eyJrdHkiOiJFQyIsImNydiI6IlAtMjU2Ii...
&client_id=zeta-client-sw-fallback-x9y8z7
&resource=https%3A%2F%2Fapi.example.com%2F
&scope=vsdservice.read
```

Die Antwort entspricht [4.4.2](#442-token-exchange-response) (`token_type=DPoP`, Access Token ohne Nutzer-Identität).

**Fehler am PEP:** Antwortet der PEP mit `403` und `zeta-error-origin: pep` auf einen Request mit einem so bezogenen Access Token (auch nach Refresh in dieser Session), versucht der ZETA Client weder Token-Refresh noch erneute Authentifizierung, weil beide wieder ein Token mit `acr` `gematik-ehealth-loa-low` ergeben, und gibt den Fehler an den Fach-Client (gemSpec_ZETA 2.0.0_CC2, Kap. 5.4.6.1 Nr. 3b(ii); siehe [8.2](#82-api-fehler-tabelle--troubleshooting)).

### 6.2 Dienst-zu-Dienst Kommunikation über Workload Identity Federation (ab ZETA Stufe 3)

> **Ab ZETA Stufe 3** — Die Dienst-zu-Dienst-Kommunikation zwischen Anbietern über Workload Identity Federation und der ZG Client sind für ZETA Stufe 3 vorgesehen (gemSpec_ZETA 2.0.0_CC2, Kap. 1.3 und 5.3.4). Für den Zugriff des ZETA Guard auf Dienste der gematik gilt gemSpec_ZETA 5.6.3. Die Schemas [subject-token-workload.yaml](../../../src/schemas/subject-token-workload.yaml) und [workload-issuer.yaml](../../../src/schemas/workload-issuer.yaml) enthalten Elemente dieser Funktion; sie gelten erst ab ZETA Stufe 3.

---

## 7. Zugriff auf den Resource Server

Nach erfolgreichem Erhalt der Access-Token sendet der ZETA-Client Anfragen an den Fachdienst (Resource Server).

### 7.1. Option A: Zugriff mit ZETA/ASL (Tunnelverschlüsselung)

![Abbildung 16: Zugriff auf RS mit ASL](../../../images/zeta-flows/Abb-ZETA-Zugriff-auf-RS-mit-ASL.svg)

Gibt das Well-known-Dokument `zeta_asl_use: required` oder (ab ZETA Stufe 3) `required_passthrough` an, baut der ZETA Client einen ZETA/ASL-Kanal auf (Protokoll nach gemSpec_Krypt, Kapitel „ZETA/ASL (VAU-Protokoll)“, A_26681-03). Nur der erste Handshake-Request geht an `/ASL`. Die Antwort nennt im Header `ZETA-ASL-CID` eine Verbindungs-ID, einen vom Server gewählten URL-Pfad, der immer mit `/ASL/` beginnt (sonst bricht der Client ab). Alle weiteren Requests dieser Verbindung gehen an diesen Pfad. Meldet der Server einen Kanalfehler, für den gemSpec_Krypt den Neuaufbau vorsieht, baut der Client den Kanal neu auf und sendet den inneren Request höchstens einmal erneut (A_26681-03).

Der Client prüft das ZETA/ASL-Zertifikat: Rollen-OID `oid_zeta-guard` bei Terminierung am PEP, Subject Alternative Name passend zum Host des ZETA/ASL-Endpunkts (derselbe SAN wie im TLS-Zertifikat).

**Handshake, Nachricht 1 und 2:**

```http
POST /ASL HTTP/1.1
Host: api.example.com
Content-Type: application/cbor

[CBOR: Nachricht 1 (ephemere ECDH- und ML-KEM-768-Schlüssel des Clients)]
```

```http
HTTP/1.1 200 OK
Content-Type: application/cbor
ZETA-ASL-CID: /ASL/1b4f0e9851971998e732078544c96b36c3d01cedf7caa332359d6f1d83567014

[CBOR: Nachricht 2]
```

Nachricht 3 und 4 laufen ebenso als `application/cbor`, aber an den Pfad aus `ZETA-ASL-CID`.

**Fachlicher Request, Terminierung am PEP (`required`):** Der äußere Request enthält weder Access Token noch DPoP-Proof. Beide stehen im verschlüsselten inneren Request.

```http
POST /ASL/1b4f0e9851971998e732078544c96b36c3d01cedf7caa332359d6f1d83567014 HTTP/1.1
Host: api.example.com
Content-Type: application/octet-stream

[Chiffrat: Header (Version, PU/nonPU, Request, Request-Counter, KeyID), IV, AES-GCM-Ciphertext, GMAC]
```

Klartext des inneren Requests vor der Verschlüsselung:

```http
GET /vsdservice/v1/vsdmbundle HTTP/1.1
Host: api.example.com
Authorization: DPoP eyJhbGciOiJFUzI1NiIsInR5cCI6ImF0K2p3dCJ9...
DPoP: eyJhbGciOiJFUzI1NiIsInR5cCI6ImRwb3Arand0IiwiandrIjp7...
Accept: application/json
```

`htu` des inneren DPoP-Proofs ist `https://api.example.com/vsdservice/v1/vsdmbundle`.

**Terminierung am Resource Server (`required_passthrough`, ab ZETA Stufe 3):** Zusätzlich enthält der äußere Request im `Authorization`-Header das `asl_access_token` aus der Token Response und im `DPoP`-Header je Request einen eigenen DPoP-Proof nach Tab-ZETA-Token-Ausstellung-ASL-am-Resource-Server: `htm` = `POST`, `htu` = URL des äußeren Requests, also `https://api.example.com/ASL` für Nachricht 1 und danach `https://api.example.com/ASL/1b4f…` (Pfad aus `ZETA-ASL-CID`). `aud` des `asl_access_token` ist `https://api.example.com/ASL`. Der PEP prüft beide und reicht den Request unverändert an den Resource Server weiter.

---

### 7.2. Option B: Direkter Zugriff ohne ZETA/ASL

![Abbildung 17: Zugriff auf RS ohne ASL](../../../images/zeta-flows/Abb-ZETA-Zugriff-auf-RS-ohne-ASL.svg)

Der Client sendet den Request direkt an den PEP mit dem Access Token im `Authorization`-Header (DPoP-gebunden) und dem DPoP-Proof im `DPoP`-Header.

**Anfrage-Beispiel:**

```http
GET /api/resource HTTP/1.1
Host: api.example.com
Authorization: DPoP eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6ImFzLXNpZ25pbmcta2V5LTEifQ...
DPoP: eyJhbGciOiJFUzI1NiIsInR5cCI6ImRwb3Arand0IiwiandrIjp7...
Accept: application/json
```

**Weiterleitung an den Resource Server:**
Der PEP HTTP Proxy validiert Token und Signaturen, leitet den Request mit allen Headern an den Resource Server weiter und setzt dabei folgende Header; gleichnamige Header aus dem ursprünglichen Request entfernt bzw. überschreibt er (A_25669-01):

- `zeta-user-info`: Base64URL-kodiertes JSON nach [zeta-user-info.yaml](../../../src/schemas/zeta-user-info.yaml).
- `zeta-popp-token-content` (optional): Base64URL-kodiertes JSON des PoPP-Token-Payloads; nur wenn der Request einen `PoPP`-Header enthält.
- `zeta-client-data` (optional): Base64URL-kodiertes JSON nach [client-data.yaml](../../../src/schemas/client-data.yaml); nur wenn die Konfiguration des PEP für die URL des Requests die Weiterleitung der Client-Daten festlegt.

Verlangt die Route ein PoPP Token, prüft der PEP Signatur, Gültigkeit und `actorId` (gleich `sub` der Nutzer-Daten). Fehlt der `PoPP`-Header, antwortet er mit `400`, ist das PoPP Token ungültig, mit `403` (A_26477-01).

**Entschlüsseltes Beispiel für `zeta-user-info`:**

```json
{
  "identifier": "1-234567890123",
  "professionOID": "1.2.276.0.76.4.50",
  "commonName": "Arztpraxis Dr. Meier",
  "organizationName": "Gemeinschaftspraxis Meier & Kollegen"
}
```

---

### 7.3 ZETA/ASL für Notification Service, Client Management und Authorization Server

Notification Service (`R + notification-service/`) und Client Management (`<issuer>/zeta/`) haben kein eigenes Well-known-Dokument (Tab-ZETA-ASL-Nutzung, A_26681-03) und damit kein eigenes `zeta_asl_use`. Der ZETA Client leitet die ZETA/ASL-Nutzung aus den Dokumenten ab, die er für die Hauptressource R ohnehin abruft:

| Ziel | ZETA/ASL genau dann, wenn | ZETA/ASL-Endpunkt | Terminierung |
| --- | --- | --- | --- |
| Hauptressource R | `zeta_asl_use` von R ist `required` oder (ab ZETA Stufe 3) `required_passthrough` | `https://<authority von R>/ASL` | PEP bzw. Resource Server |
| Notification Service | `zeta_asl_use` von R ist `required` | `https://<authority von R>/ASL` | PEP |
| Authorization Server (`/nonce`, `/register`, PAR, `/token`, `/revoke`) und Client Management | AS-Dokument hat `zeta_asl_use: required` oder `issuer` hat die Origin von R und R hat `required` | `https://<authority von issuer>/ASL` | PEP |
| Well-known-Dokumente | nie | – | – |

- Widerspruch (A_26681-03 Nr. 2): Gibt das AS-Dokument für `zeta_asl_use` einen anderen Wert als `not_supported` oder `required` an (z. B. `required_passthrough`), verwirft der ZETA Client die Dokumente und meldet einen Fehler an den Fach-Client.
- Ab ZETA Stufe 3: Bei `required_passthrough` laufen Notification Service, Authorization Server und Client Management ohne ZETA/ASL, weil `/ASL` an den Resource Server durchreicht. Hat dann das AS-Dokument auf derselben Origin `required`, ist die Konfiguration widersprüchlich; der ZETA Client verwirft die Dokumente und meldet einen Fehler an den Fach-Client (A_26681-03 Nr. 2).
- Ein Kanal je ZETA/ASL-Endpunkt reicht: Bei Terminierung am PEP trägt er die inneren Requests an alle Ziele dieser Origin, die ZETA/ASL verlangen. Ein Kanal zum Resource Server (`required_passthrough`) trägt nur Requests an R.
- Äußerer Request bei Terminierung am PEP: ohne Access Token und ohne DPoP-Proof. Der `asl_access_token` gilt nur für `required_passthrough` und nur für R.
- Innerer Request: Access Token der jeweiligen Ressource (`aud` = NS- bzw. CM-Bezeichner) und DPoP-Proof mit `htu` = URL des aufgerufenen Endpunkts; an `/nonce`, `/register` und PAR ohne Access Token, an `/token` und `/revoke` mit DPoP-Proof und Client Assertion ohne Access Token.
- Kein Rückfall: Verlangt ein Ziel ZETA/ASL und scheitert Aufbau oder Prüfung des Kanals, sendet der ZETA Client den Request nicht über TLS allein, sondern meldet einen Fehler an den Fach-Client. Der PEP lehnt Requests außerhalb des Kanals an solchen Routen mit `403 access_denied` ab.

Das Protokoll (Handshake über `POST /ASL`, Verbindungs-ID `ZETA-ASL-CID`, Prüfung des ZETA/ASL-Zertifikats) legt gemSpec_Krypt im Kapitel „ZETA/ASL (VAU-Protokoll)“ fest.

### 7.4 Cookie-Behandlung durch den ZETA Client

Der ZETA Guard setzt Cookies insbesondere für Session Affinity ein, damit Requests einer Session dieselbe Instanz erreichen. Cookies von ZETA Guard oder Fachdienst verwaltet der ZETA Client stellvertretend für den Fach-Client. Cookies verlassen den ZETA Client nicht in Richtung Fach-Client, und der Fach-Client kann keine Cookies einschleusen.

**Responses:**

- Der Client wertet jeden `Set-Cookie`-Header aus, legt das Cookie in seinem Cookie-Speicher ab und entfernt den Header aus der Response, bevor er sie an den Fach-Client weiterleitet.

**Requests:**

- Der Client sendet bei jedem Request die Cookies im `Cookie`-Header mit, die nach [RFC 6265](https://www.rfc-editor.org/rfc/rfc6265) zu Ziel-Origin und Pfad passen.
- Er wertet dabei die Attribute `Domain`, `Path`, `Secure`, `HttpOnly`, `Expires` und `Max-Age` nach RFC 6265 aus und verwirft abgelaufene Cookies.
- Einen `Cookie`-Header, den der Fach-Client mitsendet, entfernt er aus dem Request. Cookies aus Angaben des Fach-Clients übernimmt er nicht.

**Cookie-Speicher:**

- Der Speicher fasst je Origin mindestens 50 Cookies mit jeweils mindestens 4096 Byte.
- Er ist je Nutzer-Session (Claim `sid`) und je Origin getrennt. Bedient ein ZETA Client mehrere Fach-Clients, sollte der Speicher zusätzlich je Fach-Client getrennt sein.
- Der Client schützt den Speicher wie Access Token, Refresh Token und DPoP-Schlüssel vor unbefugtem Zugriff und löscht ihn, wenn die Session beendet oder serverseitig terminiert wird.

**Kein Session-Zustand aus Cookies:** Der Client leitet aus Cookies keinen Authentifizierungs-, Autorisierungs- oder Session-Zustand ab. Sein Session-Zustand beruht ausschließlich auf Access Token, Refresh Token und DPoP-Schlüssel.

### 7.5 Session erneuern (Refresh Token)

Mit dem Refresh Token bezieht der Client neue Token, ohne Attestierung, SM(C)-B-Signatur oder Nutzerauthentisierung zu wiederholen (A_29377-01).

- *(01) DPoP Proof:* ohne Nonce; der Replay-Schutz beruht auf der Einmalverwendung des Refresh Token und dem `iat`-Fenster.
- *(02) Client Assertion:* signiert mit `PrK.Client.Sig`; ein `client_statement` ist optional. Sendet der Client eines mit, muss dessen Nonce frisch über `GET /nonce` bezogen sein; der AuthS prüft und verbraucht sie, ein Abgleich mit dem DPoP Proof entfällt (A_30515). Das Client Statement eines früheren Token Request darf der Client nicht wiederverwenden (sonst T04). Fehlt es, verwendet der AuthS die zuletzt verifizierten Client-Daten der Session mit ihrem ursprünglichen `attestation_timestamp` (A_30508).
- *(03) POST /token:* `DPoP`-Header, `grant_type=refresh_token`, `refresh_token`, `client_assertion_type`, `client_assertion`. Mit `resource` und `scope` kann der Client ein Token für eine andere Ressource desselben ZETA Guard anfordern, z. B. für den Notification Service oder die Client-Management-API (`resource` = `<issuer>/zeta/`); die Scopes dürfen über den ursprünglichen Grant hinausgehen und werden wie beim ersten Token Request geprüft (A_29843-01).
- *(04) Validierung:* Client Assertion, DPoP Proof, Refresh Token und Session-Status (A_29848).
- *(05)–(07) Policy Engine:* erst nach erfolgreicher Prüfung von Client-Authentifizierung, DPoP Proof und Refresh Token, bei jedem Refresh neu, ohne Wiederverwendung einer früheren Decision (A_29844-01).
- *(08)–(09) 200 OK:* Der AuthS markiert das Refresh Token als verwendet und stellt ein neues Token-Set aus (Refresh Token Rotation, A_25662-01).
- *(10) 403 insufficient_acr:* wenn die Policy allein wegen `acr` oder Alter der Authentisierung ablehnt und die Session mit Nutzerauthentisierung eröffnet wurde (T15); sonst *(11)* `403 access_denied` (T16).
- *(12)–(14) Fehler:* `401 invalid_client` (400 zulässig, T04), `400 invalid_dpop_proof` (T03), `400 invalid_grant` bei nicht nutzbarem Refresh Token (T09–T12). Bei Wiederverwendung eines bereits verwendeten Refresh Token (T10) terminiert der AuthS die Session und widerruft ihre Access Token (A_30734); der Client muss eine neue Session eröffnen.

![Abbildung 18: Token Request mit Refresh Token](../../../images/zeta-flows/Abb-ZETA-Token-Request-mit-Refresh-Token.svg)

### 7.6 Abmeldung (Token Revocation)

Bei einer Abmeldung widerruft der Client das Refresh Token serverseitig nach RFC 7009 (A_30001-01, A_30002).

- *(01) Abmeldung:* Der Nutzer meldet sich ab.
- *(02)–(03) DPoP Proof und Client Assertion:* DPoP Proof ohne Nonce, Client Assertion ohne Attestierungsdaten.
- *(04) POST /revoke:* `revocation_endpoint` aus dem AS-Well-known-Dokument; `DPoP`-Header und im Body `client_assertion_type`, `client_assertion`, `token=<Refresh Token>` und `token_type_hint=refresh_token`.
- *(05) Client-Authentisierung:* wie am Token-Endpunkt; ein Client widerruft nur eigene Token, die an den Schlüssel seines DPoP Proofs gebunden sind.
- *(06) Token eines anderen Clients, an einen anderen DPoP-Schlüssel gebunden oder weder Access noch Refresh Token:* `200 OK` oder `400` mit nicht festgelegtem `error`, ohne Wirkung (A_29997-01, A_29999-01).
- *(07)–(09) Eigenes Refresh Token:* Der AuthS widerruft das übergebene und alle (auch rotierten) Refresh Token der Session, terminiert die Session, löst den Widerruf ihrer Access Token aus (A_29998-01), protokolliert den Widerruf mit Zeitpunkt, Session-Id und client_id und antwortet mit `200 OK`, auch für abgelaufene oder unbekannte Token (A_29999-01). Der Body der Antwort ist nicht festgelegt und kann ein Fehlerobjekt enthalten; der Client wertet ihn nicht aus.
- *(10) Access Token übergeben:* `200 OK`; Session und Refresh Token bleiben bestehen (A_30000-01).
- *(11)–(12) Fehler:* `400 invalid_dpop_proof` bzw. `invalid_client` mit `401` (400 zulässig, A_29997-01).
- *(13)–(14) Lokale Bereinigung:* Nach Abschluss des Widerrufs (bei R02/R03 einmal Wiederholung nach W1, bei 429/5xx einmal Wiederholung, A_30510) löscht der Client Refresh Token, Access Token und DPoP-Schlüssel und meldet die Abmeldung.

```http
POST /revoke HTTP/1.1
Host: auth.example.com
Content-Type: application/x-www-form-urlencoded
DPoP: eyJ0eXAiOiJkcG9wK2p3dCIsImFsZyI6IkVTMjU2IiwiandrIjp7Imt0eSI6IkVDIiwiY3J2IjoiUC0yNTYiLCJ4Ijoi...

client_assertion_type=urn%3Aietf%3Aparams%3Aoauth%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=eyJ0eXAiOiJKV1QiLCJhbGciOiJFUzI1NiIsImp3ayI6eyJrdHkiOiJFQyIsImNydiI6IlAtMjU2Ii...
&token=eyJhbGciOiJIUzUxMiIsInR5cCI6IkpXVCJ9...
&token_type_hint=refresh_token
```

![Abbildung 19: Token Revocation](../../../images/zeta-flows/Abb-ZETA-Token-Revocation.svg)

---

## 8. Fehlerbehandlung und Statuscodes (Zentrales Nachschlagewerk)

Dieses Kapitel dient Entwicklern als zentrales Nachschlagewerk zur Analyse und schnellen Behebung von Fehlern bei der ZETA API-Integration.

### 8.1 JSON Fehler-Schema

Sämtliche Fehler der ZETA Guard Endpunkte folgen dem JSON-Schema [zeta-error.yaml](../../../src/schemas/zeta-error.yaml):

```json
{
  "error": "Fehler-Identifikationsstring (z.B. invalid_request)",
  "error_description": "Klartextbeschreibung des Fehlers für Entwickler",
  "error_uri": "https://gematik.de/errors/Fehler-Identifikationsstring"
}
```

`error_description` ist optional und wird vom ZETA Client nicht ausgewertet (A_30510). Bei 429 und 5xx leitet der Client die Reaktion allein aus Statuscode und `Retry-After` ab.

### 8.2 API Fehler-Tabelle & Troubleshooting

Die Fehlerfälle des Authorization Servers und die Reaktion des ZETA Clients legt gemSpec_ZETA 5.4.6.1 fest (Tab-ZETA-PDP-Fehlerfälle-\*, A_30509, A_30510). Der Client reagiert nur nach HTTP-Status und `error`.

**Wiederholungsregel W1:** Der Client bestimmt den Serverzeit-Offset aus dem `Date`-Header der Fehlerantwort neu (A_30230). Verwendet der Ablauf eine Nonce (`authorization_code`, Token Exchange mit SM(C)-B-Subject-Token, `jwt-bearer`), holt er über `GET /nonce` eine neue. Dann erzeugt er alle signierten Artefakte des Requests neu (DPoP Proof, Client Assertion bzw. jwt-bearer-Assertion, beim Token Exchange Subject Token und Evidence), jeweils mit neuem `jti`, und wiederholt den Request genau einmal. Schlägt auch die Wiederholung fehl, bricht er ab und gibt den Fehler an den Fach-Client.

**Toleranzregeln (A_30510):** Am Token-Endpunkt behandelt der Client `400 invalid_request` wie `invalid_dpop_proof` (W1) und `invalid_client` unabhängig vom Status 400 oder 401 wie T04. Die veralteten Codes `session_terminated` und `refresh_token_revoked` behandelt er wie T09, einen nicht aufgeführten `error` bei 403 wie `access_denied` (T16). Fehlt bei 429 oder 5xx `Retry-After`, wartet er mindestens 10 Sekunden und wiederholt höchstens einmal.

#### Token-Endpunkt `POST /token` (Tab-ZETA-PDP-Fehlerfälle-Token-Endpunkt)

| Nr | Fehlerfall | Status | `error` | Reaktion des ZETA Clients |
| --- | --- | --- | --- | --- |
| T01 | Request syntaktisch fehlerhaft, Pflichtparameter fehlt oder doppelt, `subject_token_type` bzw. `requested_token_type` nicht unterstützt, `client_statement` fehlt bei Token Exchange, `authorization_code` oder `jwt-bearer` | 400 | `invalid_request` | W1, dann Abbruch |
| T02 | `grant_type` nicht unterstützt bzw. für die Registrierung nicht zugelassen | 400 | `unsupported_grant_type` bzw. `unauthorized_client` | Abbruch |
| T03 | DPoP Proof fehlt (auch bei fehlendem Header), Signatur ungültig, `htm`/`htu`/`jti` falsch, `iat` außerhalb des Fensters; bei `authorization_code` (ab dem Stichtag nach A_30193), Token Exchange und `jwt-bearer` zusätzlich Nonce fehlt, unbekannt, verbraucht oder abgelaufen | 400 | `invalid_dpop_proof` (`invalid_request` zulässig) | W1 |
| T04 | Client-Authentisierung fehlgeschlagen: Assertion-Signatur, `exp`/`iat`, `client_assertion_type`, unbekannte `client_id`, Evidence passt nicht zur Registrierung, Nonce im `client_statement` fehlt (bei `posture_type: software` erst ab dem Stichtag nach A_30193), ist unbekannt oder weicht vom DPoP Proof ab | 401 (400 zulässig) | `invalid_client` | W1 |
| T05 | Token Exchange: Subject Token ungültig (in ZETA Stufe 2 auch ohne `x5c`), abgelaufen, Zertifikat gesperrt (`revoked`/`unknown`), OCSP-Status fehlt bei `fail_closed`, Nonce im Subject Token weicht ab | 400 | `invalid_grant` | W1, dann Nutzer informieren |
| T05a | Token Exchange: Höchstzahl der SMC-B-Registrierungen je Telematik-ID erreicht | 403 | `access_denied` | wie T16 |
| T06 | `jwt-bearer` ohne `client_assertion`: jeder Fehler der `assertion` | 400 | `invalid_grant` | W1 |
| T07 | Authorization Code ungültig, abgelaufen oder verbraucht, PKCE-Verifier falsch, `redirect_uri` weicht ab, Identität ≠ gebundene Identität | 400 | `invalid_grant` | Abbruch; ggf. neuer Authorization Code Flow durch den Nutzer |
| T08 | E-Mail-Binding-Token vor Status `bound` oder ungültig | 400 | `invalid_grant` | Abbruch |
| T09 | Refresh Token unbekannt, abgelaufen, einem anderen Client zugeordnet oder an einen anderen DPoP-Schlüssel gebunden | 400 | `invalid_grant` | Refresh Token und Access Token verwerfen, volle Authentifizierung; kein weiterer Refresh mit diesem Refresh Token |
| T10 | Refresh Token bereits verwendet (Reuse); der AuthS terminiert zusätzlich die Session | 400 | `invalid_grant` | wie T09 |
| T11 | Refresh Token über `/revoke` widerrufen | 400 | `invalid_grant` | wie T09 |
| T12 | Session terminiert | 400 | `invalid_grant` | wie T09 |
| T13 | `scope` formal ungültig (nicht konfiguriert, für die Ressource nicht zulässig, syntaktisch fehlerhaft) | 400 | `invalid_scope` | Abbruch |
| T13a | Kein Fehler: Policy erlaubt nur einen Teil der Scopes | 200 | – | Token mit dem in der Response genannten `scope` verwenden |
| T14 | `resource` bzw. `audience` nicht unterstützt | 400 | `invalid_target` | Abbruch |
| T15 | Policy: deny allein wegen unzureichendem `acr` oder zu alter Authentisierung bei Grants mit Nutzerauthentisierung; Body mit `acr_values`, ggf. `max_age` | 403 | `insufficient_acr` | nach A_30810: je Ausgangsrequest höchstens ein acr-Flow (Authorization Code Flow mit `acr_values`/`max_age`), dann Ausgangsrequest einmal wiederholen; war der Request schon Teil eines Step-up oder acr-Flows: Abbruch; ohne gültige `acr_values` wie T16 |
| T16 | Policy: deny | 403 | `access_denied` | War der Request ein Refresh nach PEP-401/403: einmal volle Authentifizierung, danach Abbruch; sonst Abbruch, Nutzer informieren, kein Retry |
| T17 | Ab ZETA Stufe 3: Authorization Backend verweigert (`denial_reason` `backend_denied`) | 403 | `access_denied` | wie T16 |
| T18 | Policy Engine (ab ZETA Stufe 3 auch Authorization Backend) ohne Entscheidung | 503 | `temporarily_unavailable` (+ `Retry-After` optional) | frühestens nach `Retry-After` bzw. 10 Sekunden höchstens einmal wiederholen, danach Abbruch |
| T19 | Policy-Fehler: Entscheidung nennt einen nicht angefragten oder reservierten Scope oder entspricht nicht [pdp-decision.yaml](../../../src/schemas/pdp-decision.yaml) | 500 | `server_error` | nach Wartezeit wiederholen |

Die Fehlerfälle T20–T24 der Workload Identity Federation gelten ab ZETA Stufe 3. Ab ZETA Stufe 3 tragen 403-Antworten zusätzlich `denial_reason` (Tab-ZETA-Ablehnungsgründe, z. B. `client_update_required` mit `min_version`); der Client zeigt ihn dem Nutzer an, unbekannte oder fehlende Werte wie `policy_denied`, und gibt für den Support `trace_id` an.

#### Revocation-Endpunkt `POST /revoke` (Tab-ZETA-PDP-Fehlerfälle-Revocation-Endpunkt)

| Nr | Fehlerfall | Status | `error` | Reaktion des ZETA Clients |
| --- | --- | --- | --- | --- |
| R01 | Parameter `token` fehlt (ein leerer Wert gilt als unbekanntes Token, R04) | 400 | `invalid_request` | Abbruch, lokale Bereinigung |
| R02 | DPoP Proof fehlerhaft | 400 | `invalid_dpop_proof` | W1 (ohne Nonce), dann lokale Bereinigung |
| R03 | Client-Authentisierung fehlgeschlagen | 401 (400 zulässig) | `invalid_client` | W1 (ohne Nonce), dann lokale Bereinigung |
| R04 | Refresh Token gültig, ungültig oder unbekannt | 200 | nicht festgelegt (Body wird nicht ausgewertet) | lokale Bereinigung |
| R05 | Access oder Refresh Token einem anderen Client zugeordnet oder an einen anderen DPoP-Schlüssel gebunden (ohne Wirkung) | 200 oder 400 | nicht festgelegt | lokale Bereinigung |
| R06 | Access Token übergeben: Session und Refresh Token bleiben bestehen | 200 | nicht festgelegt (Body wird nicht ausgewertet) | lokale Bereinigung |
| R07 | Token des Authorization Server, das weder Access noch Refresh Token ist (ohne Wirkung) | 200 oder 400 | nicht festgelegt | lokale Bereinigung |

Auf jede andere Antwort außer 429 und 5xx sowie nach einer erfolglosen Wiederholung bei 429 oder 5xx beendet der Client den Widerruf mit lokaler Bereinigung.

#### Alle Endpunkte des Authorization Servers (Tab-ZETA-PDP-Fehlerfälle-Alle-Endpunkte)

| Nr | Fehlerfall | Status | `error` | Reaktion des ZETA Clients |
| --- | --- | --- | --- | --- |
| X01 | Rate Limit überschritten | 429 | `rate_limit_exceeded` (optional) + `Retry-After` | nach `Retry-After` wiederholen, sonst nach 10 Sekunden |
| X02 | Interner Fehler | 500 | `server_error` (SOLL) | ggf. nach 10 Sekunden einmal wiederholen; `error` wird nicht ausgewertet |

#### Client-Registrierung `POST /register`

| Status | `error` | Ursache | Reaktion des ZETA Clients |
| --- | --- | --- | --- |
| 400 | `invalid_attestation` | Attestierungsnachweis fehlt oder ist ungültig; in ZETA Stufe 2 jede Registrierung mit `attestation_type` `tpm` oder `zeta_attestation_token` (A_25644-02); ab dem Stichtag auch ohne `nonce` bzw. `signed_hash_puk_client_sig` (A_30193) | Abbruch; Implementierung bzw. Plattformfähigkeit prüfen |
| 400 | `invalid_client_metadata` | unzulässige `grant_types`-Kombination, z. B. `jwt-bearer` zusammen mit `authorization_code` | Abbruch; Registrierungsdaten korrigieren |
| 400 | nicht festgelegt | Request syntaktisch fehlerhaft oder unvollständig | Abbruch |
| 403 | `registration_forbidden` ([zeta-error.yaml](../../../src/schemas/zeta-error.yaml)) | Registrierung an diesem ZETA Guard nicht zulässig | keine weiteren Versuche, Nutzer informieren |
| 409 | nicht festgelegt | Konflikt bei der Registrierung, z. B. ein Client mit der gleichen ID existiert bereits (Tab-ZETA-HTTP-Statuscodes); nach [dcr-request.yaml](../../../src/schemas/dcr-request.yaml) auch ein bereits registrierter Client Instance Key | keine weiteren Registrierungsversuche; Nutzer informieren (Tab-ZETA-HTTP-Statuscodes) |
| 409 | `registration_conflict` | ab ZETA Stufe 3: Fast-Path für eine TI-Identität, für die an diesem ZETA Guard bereits ein Identitätsdatensatz besteht (gemSpec_ZETA_Stufe3 0.0.1, A_30756) | kein Abbruch: Folgeregistrierung |

#### PEP HTTP Proxy

Fehler des PEP erkennt der Client am Header `zeta-error-origin: pep` (A_29852). Fehlerantworten ohne diesen Header reicht er unverändert an den Fach-Client durch (A_29853).

| Status | `error` | Ursache | Reaktion des ZETA Clients |
| --- | --- | --- | --- |
| 400 | – | PoPP-Header fehlt an einer Route, die ihn verlangt (A_26477-01), oder Request nicht kanonisch | keine Wiederholung; an den Fach-Client |
| 401 | `invalid_token` | Access Token ungültig oder abgelaufen, auch wenn `aud` nicht genau dem Ressourcenbezeichner der Route entspricht | einmal Token-Refresh und Request wiederholen; liefert der Refresh `403 insufficient_acr`, ersetzt der acr-Flow (T15) die volle Authentifizierung; bei erneutem 401/403 einmal volle Authentifizierung, danach Abbruch |
| 401 | `insufficient_user_authentication` | Step-up: Route verlangt höheres `acr` (`WWW-Authenticate` mit `acr_values`, ggf. `max_age`, RFC 9470) | einmal Authentisierung auf dem geforderten Niveau, dann Request wiederholen; sonst Abbruch (A_29859-01) |
| 401 | `insufficient_scope` | Pflicht-Scope der Route fehlt (`WWW-Authenticate` mit `scope`) | einmal Token mit dem geforderten Scope beziehen und wiederholen; liegt der Scope außerhalb der Vorgabe des Fach-Clients, Step-up-Bedarf an den Fach-Client melden |
| 403 | `access_denied` | endgültige Ablehnung: `htu` des DPoP Proof passt nicht zur Route, `acr` ohne Step-up-Möglichkeit (`gematik-ehealth-loa-low`), Request ohne ZETA/ASL an einer Route mit ZETA/ASL, Policy-Deny | Token aus der Authentifizierung ohne Nutzer-Identität ([6.1](#61-authentifizierung-ohne-nutzer-identität-jwt-bearer), A_29733-01) oder aus einem Refresh in einer so eröffneten Session: kein Refresh, keine Authentifizierung, Fehler an den Fach-Client. `acr` ohne Step-up: Fehler an den Fach-Client. Sonst: einmal Token-Refresh und Request wiederholen; liefert der Refresh `403 insufficient_acr`, ersetzt der acr-Flow (T15, A_30810) die volle Authentifizierung; bei erneutem 403 einmal volle Authentifizierung, danach Abbruch und Nutzer informieren. Neuaufbau und Wiederholung im ZETA/ASL-Kanal nach A_26681-03 Nr. 8 bleiben unberührt (gemSpec_ZETA 2.0.0_CC2, Kap. 5.4.6.1 Nr. 3b(ii)) |
| 403 | – (ohne `zeta-error-origin`) | PoPP Token ungültig (A_26477-01) | unverändert an den Fach-Client |
| 404 | – | keine Route für den Pfad | an den Fach-Client |
| 405 | – | Methode ohne Route an einem konfigurierten Pfad (Header `Allow`) | an den Fach-Client |
| 502 / 504 | – | ungültige bzw. keine rechtzeitige Antwort des Resource Servers | später erneut senden, ggf. Nutzer informieren |

**Zeitabweichung als häufige Ursache:** Liegen `iat`/`exp` von DPoP Proof oder Client Assertion außerhalb des Toleranzfensters (T03, T04), ist die Ursache praktisch immer eine abweichende lokale Systemuhr. Der Client bildet alle Zeitstempel aus dem Serverzeit-Offset (siehe [Zeitsynchronisation und Serverzeit-Offset](#zeitsynchronisation-und-serverzeit-offset)), bestimmt ihn bei W1 neu und protokolliert die gemessene Abweichung.

---

## 9. Schlüsselverwaltung

Um ein klares Verständnis der kryptografischen Architektur zu vermitteln, verwendet diese API **Schlüssel-IDs** nach folgendem Schema: `[Typ].[Komponente].[Zweck]` (z.B. `PrK.Client.Sig` für den privaten Signaturschlüssel des ZETA Clients).

### 9.1 ZETA Client Schlüssel (Nutzer-Seite)

Diese Schlüssel verbleiben in der Verfügungsgewalt des Endnutzers (Smartphone / Primärsystem) bzw. der Institution (Tab-ZETA-Client-Keys).

| Schlüssel-ID | Bezeichnung & Zweck | Speicherung / Verwendung |
| -------------- | --------------------- | -------------------------- |
| **PrK.Client.Sig**<br>**PuK.Client.Sig** | Client Instance Key Pair<br>Langlebiges ECC-Schlüsselpaar (P-256) zur Identifikation der Client-Installation; signiert die Client Assertion. | PrK: Grundsätzlich in Hardware (TPM, Secure Enclave, TEE/StrongBox) generiert und gespeichert, nicht exportierbar (A_30481). Ausnahme: Ohne Hardware-Sicherheitsmodul wird die Hardware-Isolierung durch eine vom Anmeldepasswort abgeleitete Software-Verschlüsselung ersetzt, nie Klartext (A_30482). Gilt unabhängig vom Attestierungsverfahren.<br>PuK: Wird bei der Registrierung (DCR) an den ZETA Guard übertragen. |
| **PrK.DPoP.Sig**<br>**PuK.DPoP.Sig** | DPoP Schlüsselpaar<br>Kurzlebiger (Session-basierter) Schlüssel zum Signieren von Anfragen als Proof of Possession. | PrK: Wird für die Dauer der Session sicher lokal gehalten (flüchtig im RAM oder durch native OS-Sicherheitsmechanismen bzw. TPM-Wrapping geschützt). Eine Verschlüsselung durch `PrK.Client.Sig` ist aus Gründen der Schlüsseltrennung unzulässig.<br>PuK: Wird im DPoP Proof (Header `DPoP`) gesendet. |
| **PrK.AK.Sig**<br>**PuK.AK.Sig** | Plattform Attestation Key (TPM-AK ab ZETA Stufe 3)<br>Zur Signatur des Client-Zustands. | PrK: Hardware-gebunden (TPM / Secure Enclave / TEE).<br>PuK: Wird bei der Registrierung (DCR) an den ZETA Guard übertragen, bei Apple und Android in der Zertifikatskette bzw. im Attestation Object. |
| **PrK.EK.Enc**<br>**PuK.EK.Enc**<br>**C.EK.Enc** | TPM 2.0 Endorsement Key (ab ZETA Stufe 3)<br>Vom Gerätehersteller im TPM erzeugt; bindet den AK an das TPM. | PrK: Hardware-gebunden (TPM).<br>PuK / C: Werden bei der Registrierung (DCR) an den ZETA Guard übertragen. |
| **PrK.SM(C)-B.Sig**<br>**C.SM(C)-B.Sig** | SMC-B Institutionsidentität<br>Zur Signatur des subject_token beim Token Exchange. | PrK: Verbleibt hardwaregebunden auf der Smartcard (SMC-B) oder im HSM-B.<br>C: Wird übermittelt und durch AuthS gegen TSL validiert. |

---

### 9.2 gematik verwaltete Schlüssel (TI)

Diese Zertifikate und Schlüssel werden im ZETA Kontext verwendet. Sie sind Bestandteil der Telematikinfrastruktur (TI). Die Tabelle ist ein Auszug aus Tab-Gematik-Keys (gemSpec_ZETA 5.2.4); dort stehen auch die Signaturschlüssel der ZETA Images, Daten-Images und OPA Bundles sowie das Pseudonymisierungszertifikat.

| Schlüssel-ID | Bezeichnung & Zweck | Speicherung / Verteilung |
| -------------- | --------------------- | -------------------------- |
| **PrK.TI-RootCA.Sig**<br>**C.TI-RootCA.Sig** | TI Root CA<br>Oberster Vertrauensanker der TI. | C: Lokal in Truststores hinterlegt; mit dem ZETA Guard Provisioning OCI Image in den ZETA Guard geladen.<br>PrK: Offline / Hochsicher bei der gematik. |
| **PrK.TI-TSL.Sig**<br>**C.TI-TSL.Sig** | TSL Signer<br>Validierung der Signatur der Trust-service Status List (TSL). | C: Im ZETA Guard zur TSL-Verifikation.<br>PrK: Bei der gematik. |
| **PrK.TI-KompCA.Sig**<br>**C.TI-KompCA.Sig** | Komponenten PKI CA<br>Stellt die Zertifikate für die TI-Dienste aus. | C: Über die TSL als vertrauenswürdig verteilt. |
| **PrK.TI-SMCB-CA.Sig**<br>**C.TI-SMCB-CA.Sig** | SMC-B CA<br>Stellt die Institutionszertifikate aus. | C: Über die TSL als vertrauenswürdig verteilt. |
| **PrK.TI-FedMaster.Sig**<br>**PuK.TI-FedMaster.Sig** | Federation Master Signer<br>Zur Signatur der Entity Statements in der OIDC-Föderation. | PuK: Im ZETA Guard hinterlegt.<br>PrK: Bei der gematik. |

---

## 10. Versionierung, Performance & Verhaltensregeln

### 10.1 Versionierung

Schemas und OpenAPI-Dokumente der ZETA API folgen **Semantic Versioning 2.0.0 (SemVer)**. Die unterstützten Vertragsversionen der Token-Ausstellung (Contract v1 mit `audience`, v2 mit `resource`) nennt der Authorization Server in `api_versions_supported` seines Well-known-Dokuments (siehe [3.2.2](#322-get-well-knownoauth-authorization-server)). Die Endpunkt-Pfade selbst enthalten keine Versionsnummer; sie stammen aus den Well-known-Dokumenten.

### 10.2 Performance- und Lastannahmen

Die Bearbeitungszeiten müssen unter Last folgende Kriterien erfüllen:

- **PEP HTTP Proxy Latenz**: Mittelwert ≤ 75 ms, 99%-Quantil ≤ 1 s.
- **PDP /nonce Endpoint**: Mittelwert ≤ 33 ms, 99%-Quantil ≤ 500 ms.
- **PDP /register, /token & /revoke Endpoints**: Mittelwert ≤ 75 ms, 99%-Quantil ≤ 1 s.

Quelle: A_26486-01 (PEP) und A_26489-02 (Authorization Server). Anfragen an abhängige Dienste (z. B. OCSP) gehen in die Bearbeitungszeit ein, werden aber nicht dem abfragenden Dienst zur Last gelegt.

### 10.3 Client-Verhaltensregeln

- **Rate Limits**: Clients MÜSSEN die Ratenbegrenzung beachten. Nach `429` wiederholen sie frühestens nach `Retry-After`, ohne `Retry-After` frühestens nach 10 Sekunden, und höchstens einmal (A_30510, siehe [8.2](#82-api-fehler-tabelle--troubleshooting)).
- **Zeitstempel**: Clients MÜSSEN `iat`, `exp` und `nbf` aller signierten Artefakte aus der Serverzeit ableiten, die aus dem `Date`-Header einer AuthS-Antwort bestimmt wird, und DÜRFEN sich NICHT auf die lokale Systemuhr verlassen (siehe [Zeitsynchronisation und Serverzeit-Offset](#zeitsynchronisation-und-serverzeit-offset)).

---

## 11. Support und Kontaktinformationen

Bitte beachten Sie das [CONTRIBUTING.md](../../../CONTRIBUTING.md) für Informationen zum Support und zu Kontaktmöglichkeiten.

---

## Glossar

| Abkürzung | Bedeutung | Beschreibung |
| ----------- | ----------- | -------------- |
| **AK** | Attestation Key | Hardwaregebundener Schlüssel zur Signatur von Attestation Evidence (TPM Quote bzw. Apple App Attest Assertion). |
| **ASL** | Additional Security Layer (ZETA/ASL) | Zusätzliche Verschlüsselungsschicht über TLS zwischen ZETA Client und PEP HTTP Proxy oder Resource Server; Protokoll nach gemSpec_Krypt, Kapitel „ZETA/ASL (VAU-Protokoll)“ (nicht JWE). |
| **AuthS** | Authorization Server | Der PDP in seiner Rolle als OAuth 2.0 Authorization Server (Token-Ausstellung, DCR). |
| **DCR** | Dynamic Client Registration | Registrierungsprozess, bei dem ein Client seine Identität beim ZETA Guard etabliert (RFC 7591). |
| **DPoP** | Demonstrating Proof-of-Possession | Mechanismus zur Bindung von Access Tokens an einen kryptografischen Schlüssel (RFC 9449). |
| **EK** | Endorsement Key | Herstellerseitig erzeugter, nicht-exportierbarer TPM-Schlüssel zur Identifikation des Chips. |
| **FQDN** | Fully Qualified Domain Name | Vollqualifizierter Domänenname des geschützten Resource Servers. |
| **IPC** | Inter-Process Communication | Kommunikationskanal zwischen ZAS (privilegiert) und ZETA Client (User Space). |
| **OPA** | Open Policy Agent | Policy Engine im PDP zur Auswertung von Autorisierungsregeln. |
| **OTP** | One-Time Password | Einmal-Passwort zur Bestätigung der E-Mail-Bindung (TOFU) bei mobilen Clients. |
| **PCR** | Platform Configuration Register | TPM-Register, in die Integritätsmessungen geschrieben werden. |
| **PDP** | Policy Decision Point | Zentrale Entscheidungskomponente im ZETA Guard (Authorization Server + Policy Engine). |
| **PEP** | Policy Enforcement Point | HTTP Reverse Proxy, der Zugriffsentscheidungen des PDP durchsetzt. |
| **PKCE** | Proof Key for Code Exchange | Erweiterung des OAuth Authorization Code Flow gegen Code-Interception (RFC 7636). |
| **PoPP** | Proof of Patient Presence | Token zum Nachweis der Anwesenheit eines Versicherten (VSDM2-Kontext). |
| **SE** | Secure Enclave | Apple-Hardware-Sicherheitsmodul zur Schlüsselgenerierung und -speicherung. |
| **SMC-B** | Security Module Card Typ B | Smartcard mit dem Institutionszertifikat des Leistungserbringers. |
| **SRK** | Storage Root Key | Lokaler Vertrauensanker im TPM, unter dem weitere Schlüssel hierarchisch erzeugt werden. |
| **TEE** | Trusted Execution Environment | Hardware-isolierte Ausführungsumgebung auf Android-Geräten. |
| **TOFU** | Trust-On-First-Use | Vertrauensmodell, bei dem bei der ersten Anmeldung einer Identität an einem ZETA Guard eine E-Mail-Adresse gebunden und per OTP bestätigt wird; Folgeanmeldungen stützen sich auf diese Bindung. |
| **TPM** | Trusted Platform Module | Hardware-Sicherheitschip (Version 2.0) zur Schlüsselverwaltung und Integritätsmessung. |
| **TSL** | Trust-service Status List | Liste vertrauenswürdiger CA-Zertifikate in der TI-Infrastruktur. |
| **ZAS** | ZETA Attestation Service | Privilegierter Hintergrunddienst auf Windows/Linux, der das TPM anspricht und Messungen durchführt. |
