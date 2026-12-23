# Informationsobjekte von ZETA-Guard und ZETA-Client

Diese Referenz listet die Informationsobjekte, die ZETA-Guard (A_28459) und der
ZETA-Client bzw. das ZETA-SDK (A_28463) verarbeiten. Zu jedem
Informationsobjekt sind angegeben:

- **Inhalt** – welche Daten das Informationsobjekt umfasst,
- **Zweck** – wofür ZETA sie verarbeitet,
- **Art und Betroffene** – Personenbezug und betroffene Personengruppen,
- **Speicherung und Löschung** – Ort, Dauer und Löschmechanismus,
- **Weitergabe** – an welche Komponenten oder Dritte die Daten gehen.

Die Liste richtet sich an zwei Lesergruppen:

- **Anbieter eines TI-2.0-Dienstes** bewerten auf ihrer Grundlage als
  Datenschutzverantwortliche die Verarbeitung im ZETA-Guard (A_28460).
- **Hersteller von TI-2.0-Clients** informieren auf ihrer Grundlage ihre
  Nutzer über die Verarbeitung (A_28461-01).

Eine Einstufung des Schutzbedarfs enthält die Liste nicht. Er hängt vom
jeweiligen Fachdienst ab und ist Teil der Bewertung durch den Anbieter.

Die Angaben beschreiben den Stand ZETA-Guard 2.0.x und ZETA-SDK 2.0.x mit den
Standardwerten des Helm-Charts und der mitgelieferten Terraform-Konfiguration. Betroffene sind, je nach Anmeldeweg:

- **Leistungserbringer** bzw. Institutionen, die sich mit einer SMC-B anmelden
  (stationärer Flow),
- **Versicherte**, die sich mit ihrer GesundheitsID über einen sektoralen IDP
  anmelden (mobiler Client-Flow, Vorschau),
- **Administratoren** des Betreibers.

Medizinische Daten verarbeitet ZETA-Guard nicht als eigene
Informationsobjekte. Die Fachdaten zwischen Client und Fachdienst leitet der PEP
unverändert durch; sie sind Gegenstand des Datenschutzkonzepts des Fachdienstes.

Die Abschnitte G-1 bis G-18 behandeln die Informationsobjekte mit Personenbezug und die Datenflüsse, G-19 die technischen Informationsobjekte (Schlüssel, Zertifikate, Images, Policies, Konfiguration). Der Index am Ende nennt jedes Informationsobjekt mit seiner Fundstelle.

## Verantwortung des Betreibers

ZETA-Guard löscht die Daten seiner eigenen Speicher nach den unten je
Informationsobjekt genannten Regeln; wo keine Löschung genannt ist, löscht
ZETA-Guard nicht. Folgendes liegt beim Betreiber:

- **Container-Logs:** ZETA-Guard schreibt Logs auf die Standardausgabe der
  Container. Erfassung, Speicherung und Löschung dieser Logs regelt die
  Log-Infrastruktur des Betreibers. Protokolle, die zur Fehleranalyse erhoben
  wurden, muss der Betreiber nach Behebung des Fehlers unverzüglich löschen
  (A_25747-01). Umfang und Personenbezug hängen vom eingestellten Log-Level ab.
  Der Authorization Server läuft standardmäßig auf `INFO`. Die vollständige
  Eingabe der Policy Engine, die Representation von Admin-Events und die
  Keycloak-Nutzer-IDs der Benachrichtigungen protokolliert er nur auf `DEBUG`;
  `DEBUG` ist für den Produktivbetrieb nicht vorgesehen. Das gilt nur für den
  Authorization Server, nicht für den PEP. Security-Events und
  Angriffserkennungen gehen nur über den Telemetriedaten-Service an TI-SIEM
  (G-14; A_28960, A_28964).
- **Backups und Volumes:** Datenbank-Backups (standardmäßig aus) und die
  PersistentVolumes enthalten die unten genannten Daten. Ihre Aufbewahrung und
  Löschung legt der Betreiber fest.
- **Eigenes Observability-Backend:** Was der Betreiber über die
  `*/dienst_hersteller`-Pipelines an ein eigenes Backend exportiert, unterliegt
  dessen Aufbewahrungsregeln.
- **Betroffenenrechte:** Für Auskunft und Löschung auf Antrag stellt ZETA-Guard
  keine Admin-Fachschnittstelle bereit. Betreiber definieren dafür eigene
  Prozesse und berücksichtigen dabei Logs und Backups.
- **Verschlüsselung der PDP-Datenbank:** Die Spaltenverschlüsselung des
  [Spree Integrity Provider](Konfiguration_VAU.md) ist standardmäßig aus.
  Ohne sie liegen alle unten genannten Datenbankinhalte unverschlüsselt vor.
  Auch mit ihr sind nur einzelne Spalten verschlüsselt (E-Mail-Adresse, Nutzer-
  und Client-Attribute, Zugangsdaten, Realm-Schlüssel); unverschlüsselt bleiben
  `ZETA_CLIENT_DATA`, `ZETA_USER_DATA`, `ADMIN_EVENT_LOG`, `FEDERATED_IDENTITY`
  und persistierte Sitzungen.
- **Clusterinterner Verkehr:** Zwischen den Komponenten fließen
  personenbezogene Daten. Die Absicherung (z. B. mTLS über das
  [Service Mesh](Komponentenuebersicht.md#optionale-komponenten)) richtet der
  Betreiber nach Schutzbedarf ein.

## Übersicht

| Nr.  | Informationsobjekt                                                                            | Personenbezug | Speicherort                               |
|------|-----------------------------------------------------------------------------------------------|---------------|-------------------------------------------|
|      | **ZETA-Guard**                                                                                |               |                                           |
| G-1  | [Nutzeridentitätsdaten aus SM(C)-B](#g-1-nutzeridentitätsdaten-aus-smc-b) | ja            | PDP-Datenbank, Sitzung                    |
| G-2  | [Nutzeridentitätsdaten aus id_token (KVNR)](#g-2-nutzeridentitätsdaten-aus-id_token-kvnr)                     | ja            | PDP-Datenbank, Sitzung                    |
| G-3  | [E-Mail (Offband-Kontaktinformation) und One-Time-Passwort](#g-3-e-mail-offband-kontaktinformation-und-one-time-passwort)                           | ja            | PDP-Datenbank, Cache                      |
| G-4  | [Client-Registrierungsdaten](#g-4-client-registrierungsdaten)                                             | ja            | PDP-Datenbank                             |
| G-5  | [Policy Decision Input (gespeicherte Client- und Sitzungsdaten)](#g-5-policy-decision-input-gespeicherte-client--und-sitzungsdaten) | ja            | PDP-Datenbank                             |
| G-6  | [Client-IP-Adresse (HTTP-Kontextdaten)](#g-6-client-ip-adresse-http-kontextdaten)                                                   | ja            | PDP-Datenbank, Sitzung, Logs              |
| G-7  | [Session-Daten und Session-Metadaten](#g-7-session-daten-und-session-metadaten)               | ja            | Cache, PDP-Datenbank                      |
| G-8  | [Tokens und Nachweise](#g-8-tokens-und-nachweise)                                             | ja            | Sitzung, PDP-Datenbank (Widerruf)         |
| G-9  | [Vom PEP weitergegebene Daten](#g-9-vom-pep-weitergegebene-daten)                             | ja            | keine Speicherung                         |
| G-10 | [Nonces und Replay-Schutz](#g-10-nonces-und-replay-schutz)                                    | nein          | Arbeitsspeicher, Cache                    |
| G-11 | [Revoked Token List (Sperrliste)](#g-11-revoked-token-list-sperrliste)                  | pseudonym     | Cache, Arbeitsspeicher                    |
| G-12 | [PEP ASL Session Key (ASL-Sitzungen)](#g-12-pep-asl-session-key-asl-sitzungen)                                                          | pseudonym     | Arbeitsspeicher                           |
| G-13 | [Admin-Audit-Log](#g-13-admin-audit-log)                                                      | ja            | PDP-Datenbank                             |
| G-14 | [Security-Events und Angriffserkennung](#g-14-security-events-und-angriffserkennung)          | ja            | Telemetrie                                |
| G-15 | [Container- und Access-Logs](#g-15-container--und-access-logs)                                | ja            | Standardausgabe, Telemetrie               |
| G-16 | [Telemetriedaten und Logs an die gematik](#g-16-telemetriedaten-und-logs-an-die-gematik)                                  | ja            | Sende-Warteschlange, KPI-Speicher (Volumes) |
| G-17 | [Benachrichtigungs-E-Mails](#g-17-benachrichtigungs-e-mails)                                  | ja            | keine Speicherung                         |
| G-18 | [Daten des Notification Service](#g-18-daten-des-notification-service)                        | ja            | Notification-Datenbank                    |
| G-19 | [Technische Informationsobjekte des ZETA-Guards](#g-19-technische-informationsobjekte-des-zeta-guards) | nein | Secrets, HSM, ConfigMaps, Images, PDP-Datenbank |
|      | **ZETA-Client**                                                                               |               |                                           |
| C-1  | [OAuth Protected Resource Metadata und Well-known (Discovery-Daten)](#c-1-oauth-protected-resource-metadata-und-well-known-discovery-daten)               | nein          | SDK-Storage                               |
| C-2  | [Client Instance Key und DPoP Key](#c-2-client-instance-key-und-dpop-key) | pseudonym     | Hardware-Schlüsselspeicher, SDK-Storage   |
| C-3  | [Client-Registrierung und Attestierungszustand](#c-3-client-registrierung-und-attestierungszustand) | pseudonym     | SDK-Storage                               |
| C-4  | [Posture-Daten (Geräte- und Plattformdaten)](#c-4-posture-daten-geräte--und-plattformdaten)               | ja            | keine Speicherung                         |
| C-5  | [SMC-B-Zertifikat und SMC-B-Schlüssel](#c-5-smc-b-zertifikat-und-smc-b-schlüssel)                                                               | ja            | Arbeitsspeicher                           |
| C-6  | [Nutzeridentitätsdaten aus id_token und E-Mail (Offband-Kontaktinformation)](#c-6-nutzeridentitätsdaten-aus-id_token-und-e-mail-offband-kontaktinformation) | ja            | SDK-Storage (in Tokens)                   |
| C-7  | [Tokens](#c-7-tokens)                                                                         | ja            | SDK-Storage                               |
| C-8  | [ASL Session Key und Sticky-Session-Cookie](#c-8-asl-session-key-und-sticky-session-cookie)           | pseudonym     | SDK-Storage                               |
| C-9  | [Cache der Sperrprüfung](#c-9-cache-der-sperrprüfung)                                         | nein          | SDK-Storage                               |
| C-10 | [Notification-Konfiguration und Push-Schlüsselmaterial](#c-10-notification-konfiguration-und-push-schlüsselmaterial)                                                                | ja            | SDK-Storage                               |
| C-11 | [Logs des SDK](#c-11-logs-des-sdk)                                                            | ggf.          | Logger der Anwendung, Standardausgabe     |

## ZETA-Guard

### G-1 Nutzeridentitätsdaten aus SM(C)-B

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Aus dem SMC-B-Zertifikat des Subject Tokens im Token Exchange: Telematik-ID, ProfessionOID, Name (CN) und Organisation (O) der Institution, Seriennummer und das vollständige Zertifikat                                                                                                                                                                                                                                                                                |
| Zweck                    | Authentisierung der Institution, Prüfung von Zertifikatskette und Sperrstatus, Begrenzung der Registrierungen pro Nutzer (`SMCB_USER_MAX_CLIENTS`), Eingabe der Policy Engine, Claims im Access Token                                                                                                                                                                                                                                                                 |
| Art und Betroffene       | Personenbezogene bzw. institutionsbezogene Daten von Leistungserbringern; der Name kann der Name einer natürlichen Person sein (z. B. Einzelpraxis)                                                                                                                                                                                                                                                                                                                    |
| Speicherung und Löschung | **PDP-Datenbank:** Nutzerattribute `zetaguard.smcbuser.*` (Telematik-ID, ProfessionOID, Name, Organisation) und `zetaguard.user.*` (Anlage- und letzter Zugriffszeitpunkt); Benutzername, Namensfelder und eine synthetische E-Mail-Adresse bestehen aus einem mit geheimem Pepper gebildeten SHA-256-Hash der Telematik-ID, ebenso der Schlüssel der Tabelle `ZETA_USER_DATA` (Anlage- und letzter Zugriffszeitpunkt). **Sitzung:** dieselben Daten und das vollständige Subject Token als Sitzungsnotiz (siehe G-7). Der Nutzer wird gelöscht, wenn ihm kein Client mehr zugeordnet ist und sein letzter Zugriff länger als `SMCB_IDLE_USER_TTL` (Standard 1 Jahr) zurückliegt; Sitzungsnotizen enden mit der Sitzung. Der OCSP-Status wird bis zu 24 Stunden im Arbeitsspeicher gehalten |
| Weitergabe               | Policy Engine (OPA); OCSP-Responder des Zertifikatsausstellers (Seriennummer); Access Token (`sub` = Telematik-ID, `profession_oid`, `common_name`, `organization_name`) und damit an den Fachdienst (G-9)                                                                                                                                                                                                                                                    |

### G-2 Nutzeridentitätsdaten aus id_token (KVNR)

Nur im mobilen Client-Flow (`ZETA_OIDC_FLOW_ENABLED`, Vorschau), siehe
[Wie der mobile Client-Flow funktioniert](../Anleitungen/Wie_der_mobile_Client-Flow_funktioniert.md).

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
|--------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Aus dem ID-Token des sektoralen IDP: KVNR, Anzeigename, Geburtsdatum (nur mit Einwilligung des Nutzers), ProfessionOID, Organisation, `acr`/`amr`                                                                                                                                                                                                                                                                                                             |
| Zweck                    | Authentisierung des Versicherten, Zuordnung von Geräten und E-Mail-Adresse zur Identität, Eingabe der Policy Engine, Claims im Access Token (A_26973-03)                                                                                                                                                                                                                                                                                                    |
| Art und Betroffene       | Personenbezogene Daten von Versicherten                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Speicherung und Löschung | **PDP-Datenbank:** Nutzerattribute `zetaguard.mobileuser.*` (KVNR, Anzeigename, Geburtsdatum, ProfessionOID, Organisation; A_26973-02), bei jeder Anmeldung abgeglichen; ein nicht mehr geliefertes Geburtsdatum wird entfernt. Benutzername ist ein gepfefferter Hash der KVNR. Die Verknüpfung zum sektoralen IDP (dessen Nutzerkennung) liegt in der Tabelle `FEDERATED_IDENTITY`. **Sitzung:** dieselben Daten und `acr`/`amr` als Sitzungsnotiz. Gelöscht mit dem Nutzer (Bedingungen wie G-1) bzw. mit dem Sitzungsende |
| Weitergabe               | Policy Engine (OPA); Access Token (`sub` = KVNR, `common_name` = Anzeigename, `birthdate`, `acr`, `profession_oid`, `organization_name`) und damit an den Fachdienst (G-9). An den sektoralen IDP und den Federation Master gehen nur Protokolldaten des Anmeldeflusses (PAR, Code-Austausch) |

Ist der Spree Integrity Provider aktiviert, aber noch nicht betriebsbereit,
lehnt der Guard die Anmeldung ab, damit keine Nutzerdaten unverschlüsselt
gespeichert werden. Ist er gar nicht aktiviert, liegen die Attribute
unverschlüsselt in der Datenbank.

### G-3 E-Mail (Offband-Kontaktinformation) und One-Time-Passwort

Nur im mobilen Client-Flow.

Offband bedeutet „außerhalb des Bandes“ (Out-of-Band): Die E-Mail-Adresse ist ein zweiter Kommunikationsweg neben der Verbindung zwischen Client und Guard. Der Guard schickt einen Einmalcode dorthin; nur wer die Adresse lesen kann, kann ihn zurückmelden und damit die Bindung der Adresse an die Identität bestätigen. Die einmal bestätigte Adresse bleibt gebunden (Trust on First Use) und dient später der Wiederherstellung und der Benachrichtigung über Geräteänderungen.

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                      |
|--------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Gebundene E-Mail-Adresse der Identität, bei einer Änderung zusätzlich die vorgemerkte neue Adresse; sechsstelliger Einmalcode (OTP)                                                                                                                                                         |
| Zweck                    | Bindung eines zweiten Faktors an die Identität, Benachrichtigung des Nutzers über Geräte- und Adressänderungen (G-17), Herausgabe an den Fachdienst                                                                                                                                          |
| Art und Betroffene       | Personenbezogene Daten von Versicherten                                                                                                                                                                                                                                                     |
| Speicherung und Löschung | **PDP-Datenbank:** E-Mail-Adresse am Nutzer, vorgemerkte Adresse im Attribut `zetaguard.user.pending_email` bis zur Bestätigung. Gelöscht mit dem Nutzer. **Cache** für Einmalobjekte: Einmalcode mit einem Hash der Zieladresse, 300 Sekunden gültig, nach erfolgreicher Prüfung oder mit dem Löschen des Clients entfernt                   |
| Weitergabe               | SMTP-Server des Betreibers (Adresse und Einmalcode); maskierte Adresse (`email_hint`) an den Client; Klartext-Adresse an den per mTLS authentifizierten Fachdienst über `GET /realms/{realm}/zeta/userinfo/email`                                                                         |

### G-4 Client-Registrierungsdaten

Siehe [Wie die dynamische Client-Registrierung funktioniert](../Anleitungen/Wie_die_dynamische_Client-Registrierung_funktioniert.md)
und [Wie der Client-Lebenszyklus verwaltet wird](../Anleitungen/Wie_der_Client-Lebenszyklus_verwaltet_wird.md).

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Client-ID, `client_name`, Grant-Typen, Redirect-URIs (mobil), öffentlicher Client-Instanzschlüssel (JWKS); Attestierungsnachweise der Registrierung (Android-Key-Attestation-Zertifikatskette, Play-Integrity-Token, App-Attest-Objekt, ZETA-Attestierungs-Token) werden nur während der Anfrage geprüft und nicht gespeichert. Verwaltungsdaten in `ZETA_CLIENT_DATA`: Zuordnung zum Nutzer-Hash, Anmeldeweg, Attestierungstyp und -status, Anlage- und letzter Zugriffszeitpunkt, letzte Client-IP-Adresse (G-6) |
| Zweck                    | Trust On First Use, Nachweis des Schlüsselbesitzes (`private_key_jwt`, DPoP), Attestierung der Client-Software, Verwaltung von Client-Limit und Lebenszyklus                                                                                                                                                                                                                                                                                                                                                       |
| Art und Betroffene       | Der öffentliche Instanzschlüssel und die Client-ID identifizieren eine Client-Instanz eindeutig und sind daher als personenbeziehbar einzustufen; Betroffene sind Leistungserbringer bzw. Versicherte                                                                                                                                                                                                                                                                                                              |
| Speicherung und Löschung | **PDP-Datenbank:** Keycloak-Client mit Attributen und Tabelle `ZETA_CLIENT_DATA`. Gelöscht: unattestierte Registrierungen nach `CLIENT_REGISTRATION_TTL` (Standard 5 Minuten), inaktive Clients nach `SMCB_IDLE_CLIENT_TTL` (Standard 1 Jahr), der am längsten ungenutzte Client bei Überschreiten von `SMCB_USER_MAX_CLIENTS` (Standard 256), mobile Clients zusätzlich auf Wunsch des Nutzers (`DELETE /zeta/clients/{client_id}`)                                                                               |
| Weitergabe               | Security-Events mit der Client-ID (G-14); Client-ID, Plattform und Produktdaten im Access Token, in Telemetrie-Spans (`app.installation.id`) und an den Fachdienst (G-9)                                                                                                                                                                                                                                                                                                                                           |

### G-5 Policy Decision Input (gespeicherte Client- und Sitzungsdaten)

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                         |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | **Client-Daten** (A_26585-02): Plattform, Produkt-ID und -Version, Betriebssystem und Version, Gerätemodell, Zeitpunkt der letzten Attestierung. **Sitzungsdaten** (A_26586-01): die vollständige Eingabe der Policy Engine der letzten Anmeldung, u. a. IP-Adresse und vorherige IP-Adresse, Telematik-ID bzw. KVNR, ProfessionOID, Name, Client-ID, Gerätedaten, Scopes, Audience, `acr`/`amr`. Das Ergebnis der Entscheidung (**Policy Decision Output**: `allow` oder `deny` mit Token-Laufzeiten) speichert der Guard nicht, es erscheint nur im Decision-Log (G-16) |
| Zweck                    | Nachvollziehbarkeit der Zugriffsentscheidungen, Eingabe bei Token-Refresh                                                                                                                                                                                                                                      |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten                                                                                                                                                                                                                                               |
| Speicherung und Löschung | **PDP-Datenbank**, Tabelle `ZETA_CLIENT_DATA`; bei jeder erfolgreichen Anmeldung und jedem Token-Refresh überschrieben, gelöscht mit der Client-Registrierung (G-4). Die Tabelle wird vom Spree Integrity Provider nicht verschlüsselt                                                                         |
| Weitergabe               | Keine; die Eingabe der Policy Engine selbst geht an OPA und die OPA-Simulationsinstanz und, soweit das Policy-Bundle sie nicht maskiert, als Decision-Log an TI-SIEM (G-16)                                                                                                                                                                                    |

### G-6 Client-IP-Adresse (HTTP-Kontextdaten)

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                             |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | IP-Adresse des Clients (aus `Forwarded`, `X-Forwarded-For`, `X-Real-IP` oder der TCP-Verbindung)                                                                                                                                                                                                                                   |
| Zweck                    | Erkennung von Impossible Travel und IP-Wechseln (A_28828), Eingabe der Policy Engine, Angriffserkennung, Rate Limiting am Ingress                                                                                                                                                                                                  |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten                                                                                                                                                                                                                                                                   |
| Speicherung und Löschung | **PDP-Datenbank:** letzte IP-Adresse in der Tabelle `ZETA_CLIENT_DATA` und in den Sitzungsdaten (G-5), vom Spree Integrity Provider nicht verschlüsselt, bei jeder Anmeldung und jedem Token-Refresh überschrieben und mit dem Client gelöscht. **Sitzung:** bis zum Sitzungsende. **Ingress:** Rate-Limit-Zone im Arbeitsspeicher |
| Weitergabe               | Access Token (`ip_address`), Policy Engine, `Forwarded`-Header an den Fachdienst; nginx-Fehler-Log des PEP (G-15); Telemetrie-Attribute `client.address`, `ipAddress`, `zeta.client.ip` und `attackDetection.clientIP` (G-14, G-16)                                                                                                |

### G-7 Session-Daten und Session-Metadaten

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                         |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Keycloak-Benutzer- und Client-Sitzungen mit Sitzungsnotizen: Identitätsdaten (G-1, G-2), Client-IP-Adresse, vollständiges SMC-B-Subject-Token, vollständiges Client Statement samt Posture (C-4), Scopes, Audience, Sitzungsende. Keycloak selbst erfasst als IP-Adresse der Sitzung den Absender der TCP-Verbindung, also den vorgelagerten Proxy (Ingress bzw. PEP): Die Header `Forwarded` und `X-Forwarded-For` beachtet Keycloak nur mit der Einstellung `KC_PROXY_HEADERS`, die das Helm-Chart nicht setzt. Die ZETA-Erweiterungen ermitteln die Client-IP-Adresse dagegen selbst aus diesen Headern (G-6). Im mobilen Flow zusätzlich kurzlebige Anmeldesitzungen mit Broker-Zustand (PKCE-Verifier, Nonce, Redirect-URI), die nur im Cache liegen |
| Zweck                    | Token-Refresh, Durchsetzung des Sitzungsendes (A_25662), Widerruf                                                                                                                                                                                                                                                                                                                             |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten                                                                                                                                                                                                                                                                                                                              |
| Speicherung und Löschung | **Infinispan-Cache** und **PDP-Datenbank**: Keycloak persistiert Sitzungen samt Notizen standardmäßig in der Datenbank; mit externem Infinispan (`global.infinispanExternal`) schaltet das Chart diese Persistenz ab, die Sitzungen liegen dann nur im Arbeitsspeicher des Infinispan-Servers; die mitgelieferte Infinispan-Konfiguration speichert nichts dauerhaft. Die Lebensdauer bestimmen die Realm-Einstellungen (Standard der Terraform-Konfiguration: Idle und maximale Dauer je 24 Stunden) und die von OPA vergebenen Token-Laufzeiten; danach werden die Sitzungen entfernt. Sitzungstabellen werden vom Spree Integrity Provider nicht verschlüsselt |
| Weitergabe               | Keine                                                                                                                                                                                                                                                                                                                                                                                         |

### G-8 Tokens und Nachweise

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                     |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | **Access Token, Refresh Token und ID Token** mit `sub` (Telematik-ID bzw. KVNR), `client_id`, `profession_oid`, `common_name`, `organization_name`, `birthdate` (nur mobil mit Einwilligung), `acr` (nur mobil), `ip_address`, Produkt- und Plattformdaten, `scope`, `cnf.jkt`, `sid`; **DPoP Proof** mit öffentlichem DPoP-Schlüssel; **Client Assertion JWT** mit Client Statement; **PoPP Token** mit `actorId` (Kennung des handelnden Nutzers, bei SM(C)-B die Telematik-ID; sie muss dem `sub` des Access-Tokens entsprechen) |
| Zweck                    | Autorisierung, Bindung an den Client-Schlüssel (DPoP), Nachweis der Patientenpräsenz (PoPP)                                                                                                                                                                                                                                                                                                |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten                                                                                                                                                                                                                                                                                                                           |
| Speicherung und Löschung | Ausgestellte Tokens werden nicht gespeichert, nur im Arbeitsspeicher der jeweiligen Anfrage verarbeitet; das SMC-B-Subject-Token liegt als Sitzungsnotiz vor (G-7). Widerruft ein Client ein Access-Token, führt Keycloak dessen Token-ID bis zum Ablauf in der Tabelle `REVOKED_TOKEN`; ein widerrufenes Refresh-Token beendet die Client-Sitzung |
| Weitergabe               | An den Client; Inhalte an den Fachdienst (G-9). Erkennt der PEP Impossible Travel, meldet er das Access Token an den Revocation-Endpunkt des Authorization Servers                                                                                                                                                                                                                         |

### G-9 Vom PEP weitergegebene Daten

Siehe [Konfiguration des PEP HTTP Proxy](Konfiguration_des_PEP_Http_Proxy.md).

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Abgeleitete Daten aus G-1, G-2, G-4, G-6 und G-8, die der PEP nach erfolgreicher Prüfung als HTTP-Header weitergibt: Header `ZETA-User-Info` (immer: Kennung, ProfessionOID, Name, ggf. Organisation und Geburtsdatum), `ZETA-PoPP-Token-Content` (bei aktivem PoPP), `ZETA-Client-Data` (Client-ID, Plattform, Produkt-ID und -Version; für den Fachdienst optional, für die Endpunkte des Authorization Servers immer gesetzt), `ZETA-Access-Token-Content` (optional, standardmäßig aus: alle Claims, A_25669-01), `Forwarded` mit der Client-IP; dazu Header und Body der Client-Anfrage. `Authorization`, `DPoP` und `PoPP` werden standardmäßig entfernt |
| Zweck                    | Identifikation und Autorisierung im Fachdienst (A_26589-01)                                                                                                                                                                                                                                                                                                                                                                                            |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten                                                                                                                                                                                                                                                                                                                                                                                       |
| Speicherung und Löschung | Keine dauerhafte Speicherung im PEP; größere Bodies puffert nginx vorübergehend (siehe Fachdienst-Request und Fachdienst-Response in G-19)                                                                                                                                                                                                                                                                                                                                                                                                                               |
| Weitergabe               | Fachdienst; Notification Service (FdV-API, wertet nur die Kennung aus `ZETA-User-Info` aus); im mobilen Flow der Authorization Server für E-Mail-Bindung, E-Mail-Änderung und Geräteverwaltung (mit `ZETA-Client-Data`)                                                                                                                                                                                                                                                                                                                                                                                                        |

### G-10 Nonces und Replay-Schutz

| Kriterium                | Angabe                                                                                                                                                                                                                       |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Nonces des Authorization Servers (Attestierung, Token Exchange, DPoP-Nonce), `jti` von Client-Assertions und DPoP-Proofs, Zustandsreferenzen des mobilen Flows                                                              |
| Zweck                    | Schutz vor Wiedereinspielung                                                                                                                                                                                                 |
| Art und Betroffene       | Kein Personenbezug                                                                                                                                                                                                           |
| Speicherung und Löschung | Nonces im Arbeitsspeicher des Authorization Servers, einmalig verwendbar, Lebensdauer `NONCE_TTL` (Standard 1 Stunde); `jti` und Zustandsreferenzen im Infinispan-Cache für Einmalobjekte bis zum Ablauf des jeweiligen Tokens |
| Weitergabe               | Keine                                                                                                                                                                                                                        |

### G-11 Revoked Token List (Sperrliste)

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                   |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Sitzungs-ID (`sid`), Meldezeitpunkt, Ende der Sperre                                                                                                                                                                                                                                     |
| Zweck                    | Durchsetzen widerrufener Sitzungen am PEP                                                                                                                                                                                                                                                |
| Art und Betroffene       | Pseudonym; die Sitzungs-ID ist nur über den Authorization Server einer Person zuordenbar                                                                                                                                                                                                  |
| Speicherung und Löschung | Infinispan-Cache `zetaGuardRevocations` bis zum Ablauf des gemeldeten Tokens bzw. eine Stunde bei Sperren aus Keycloak-Ereignissen; im PEP im Shared Memory, abgelaufene Einträge werden entfernt, beim Neustart verworfen. Siehe [Sitzungen widerrufen](../Anleitungen/Wie_der_Client-Lebenszyklus_verwaltet_wird.md#sitzungen-widerrufen) |
| Weitergabe               | PEP (Server-Sent-Events-Stream)                                                                                                                                                                                                                         |

### G-12 PEP ASL Session Key (ASL-Sitzungen)

Nur bei aktiviertem ASL (Standard: aus).

| Kriterium                | Angabe                                                                                                                                                                                       |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Connection-ID (`ZETA-ASL-CID`), Sitzungsschlüssel, Handshake-Zustand, Zähler                                                                                                                  |
| Zweck                    | Verschlüsselter Kanal zwischen Client und PEP                                                                                                                                                |
| Art und Betroffene       | Pseudonym                                                                                                                                                                                    |
| Speicherung und Löschung | Shared Memory des PEP; Sitzungen nach `pep_asl_session_ttl` (Standard 24 Stunden), Handshakes nach `pep_asl_handshake_ttl` (Standard 5 Minuten); bei vollem Cache werden die ältesten verdrängt, beim Neustart alle verworfen |
| Weitergabe               | Die Connection-ID steht im Pfad der ASL-Anfragen (`/ASL/<cid>`) und damit in der Anfragezeile der nginx-Fehlermeldungen (G-15), nicht im Access-Log; in den Spans steht die Route `/ASL` (G-16). Der PEP leitet die entschlüsselte innere Anfrage über eine Loopback-Verbindung an sich selbst weiter. Der Span `inner_request` enthält Schema, Host und Port der inneren Anfrage; der Telemetriedaten-Service ersetzt Pfad und Query-String in den SERVER-Spans durch `REDACTED` (G-16). nginx-Fehlermeldungen (`error_log`) nennen die Anfragezeile; der Telemetriedaten-Service schwärzt sie vor dem Export, auf der Standardausgabe der Container stehen nur Fehlermeldungen ab Level `crit`, ungekürzt (G-15) |

### G-13 Admin-Audit-Log

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                          |
|--------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Administrative Änderungen am Realm über Admin-Konsole und Admin-API sowie Nutzeraktionen im mobilen Flow (Gerät hinzufügen, Gerät entfernen, E-Mail ändern): Zeitpunkt, Operation, Ressourcenpfad, ausführender Nutzer bzw. Client, gehashte Nutzerkennung, IP-Adresse der aufrufenden Verbindung (des vorgelagerten Proxys, siehe G-7), Hash-Verkettung. Registrierungen und Löschungen durch den Guard selbst (Ablauf, Verdrängung) erscheinen hier nicht, sondern nur als Security-Events (G-14) |
| Zweck                    | Manipulationssichere Nachvollziehbarkeit administrativer Änderungen                                                                                                                                                                                                                                                                                                                                            |
| Art und Betroffene       | Personenbezogene Daten von Administratoren sowie von Versicherten (pseudonymisierte Kennung, Client-ID)                                                                                                                                                                                                                                                                                                          |
| Speicherung und Löschung | **PDP-Datenbank**, Tabelle `ADMIN_EVENT_LOG` (hash-verkettet, siehe [Nachvollziehbarkeit](../Anleitungen/Wie_der_Client-Lebenszyklus_verwaltet_wird.md#nachvollziehbarkeit)). ZETA-Guard löscht diese Einträge nicht; eine Aufbewahrungsfrist legt der Betreiber fest. Keine Verschlüsselung durch den Spree Integrity Provider. Den Keycloak-eigenen Ereignisspeicher schaltet die Terraform-Konfiguration ab (`admin_events_enabled`, `events_enabled` = `false`) |
| Weitergabe               | Log des Authorization Servers (Operation und Ressourcenpfad)                                                                                                                                                                                                                                                                                                                                                    |

### G-14 Security-Events und Angriffserkennung

Siehe [Security-Events](Security-Events.md) und
[Telemetrie-Attribute](Telemetrie-Attribute.md).

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                         |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | **Security-Events** (`authn_*`): Client-ID, Grund, Nutzertyp, Betriebssystem, Registrierungszeitpunkt und -ergebnis. **Angriffserkennung** von Authorization Server und PEP: CAPEC-ID und -Name, Client-IP-Adresse, Nutzertyp, Herkunft (Komponente bzw. Codestelle) und ein Fehlertext; der Fehlertext kann Kennungen aus den geprüften Tokens enthalten (z. B. Schlüssel-Thumbprints, Audiences, Issuer-DN eines Zertifikats; bei einer PoPP-Abweichung nennt er die verglichenen Telematik-IDs nicht); Pfad und Query-String der Anfrage nennt er nicht (bei abweichendem DPoP-`htu` nur den Origin) |
| Zweck                    | Sicherheitsüberwachung durch die gematik (TI-SIEM), Security KPIs                                                                                                                                                                                                                                                                                                              |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten                                                                                                                                                                                                                                                                                                              |
| Speicherung und Löschung | Security-Events und Angriffserkennung gehen nur als Telemetrie (G-16) an den Telemetriedaten-Service (A_28960, A_28964). Keine Speicherung in ZETA-Guard außer der Sende-Warteschlange des Telemetriedaten-Service (G-16)                                                                                                                                                                                                                                                     |
| Weitergabe               | TI-SIEM; Angriffserkennungen des PEP als ERROR-Logs zusätzlich an TI-SIM. Der Telemetriedaten-Service entfernt sie aus den Log-Pipelines zum Observability-Backend des Betreibers (A_28960). Die Security-Events der Angriffserkennung des PEP gehen nur als Logs und nicht als Span-Events in die Traces. Der Fehlertext kann aber als Fehler-Event im Span der Anfragebearbeitung des PEP stehen; diesen internen Span und den Angriffs-Span des Authorization Server (Attribut `attackDetection.capecId`) verwirft der Telemetriedaten-Service zum Backend des Betreibers. `authn_authorization_code_invalid` und `authn_email_change` gehen nur an das Backend des Betreibers, nicht an TI-SIEM |

### G-15 Container- und Access-Logs

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                         |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | **Access-Logs** von Ingress und PEP: Zeitpunkt, HTTP-Methode (die Anfragezeile trägt kein Ziel, z. B. `"GET - HTTP/1.1"`), Status, übertragene Bytes, Laufzeiten, beim PEP zusätzlich der Absender (der Ingress) und die Trace-ID. Der Ingress schreibt die Client-IP-Adresse nicht ins Access-Log.<br><br>**HTTP-Access-Log des Authorization Servers:** standardmäßig aus (`authserver.accessLog.enabled: false`) und im Produktivbetrieb nicht einzuschalten. Wenn es an ist, schreibt es pro Anfrage eine Zeile im Keycloak-Format `common` (Remote-Adresse, Anfragezeile mit Pfad und Query-String, Status, Bytes) und damit u. a. `client_id`, `login_hint` und `state` aus den OIDC-Anfragen. Mit `authserver.accessLog.pattern` wählen Sie ein anderes Muster; auch dann können Pfade Kennungen tragen (`/zeta/clients/{client_id}`).<br><br>**Fehler-Log des PEP (nginx `error_log`):** Fehlermeldung, bei anfragebezogenen Fehlern zusätzlich Client-IP-Adresse (`client:`), Anfragezeile mit Pfad und Query-String (`request:`), Upstream-URL (`upstream:`), `host:` und `referrer:`; das Format gibt nginx fest vor.<br><br>**Anwendungslogs** (Betriebsmeldungen ohne Security-Events und Angriffserkennungen, siehe G-14; Umfang je nach Log-Level):<br>• **Standard (`INFO`):** gehashte Nutzerkennungen, die maskierte E-Mail-Adresse bei der Herausgabe an den Fachdienst, ein ungültig formatiertes Geburtsdatum (WARN), Antworttexte von OPA und sektoralem IDP bei Fehlern.<br>• **Nur auf `DEBUG`:** vollständige Eingabe der Policy Engine, Keycloak-Nutzer-IDs (Benachrichtigungen) und, wenn der Realm Details für Admin-Events aktiviert hat, deren Representation (kann Zugangsdaten und Client-Secrets enthalten).<br><br>Der Authorization Server läuft standardmäßig auf Log-Level `INFO` (`authserver.log.level`); DEBUG ist nur auf ausdrückliche Anforderung des Betreibers zu setzen und sollte in produktiven Umgebungen nicht aktiv sein |
| Zweck                    | Betrieb, Fehlersuche, Erkennung von Angriffen                                                                                                                                                                                                                                                                                                                                                                                                  |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten; Die Anfragezeile der nginx-Fehlermeldungen kann Pfade mit Kennungen enthalten, etwa Pushkeys auf der FdV-API des Notification Service                                                                                                                                                                                                                                                                                                      |
| Speicherung und Löschung | ZETA-Guard schreibt keine Logdateien, sondern auf die Standardausgabe; Speicherung und Löschung liegen beim Betreiber. Der Authorization Server sendet seine Logs zusätzlich als OTLP-Logs an den Telemetriedaten-Service, der PEP seine Modul-Logs ebenfalls per OTLP und seine Access- und Fehler-Logs per Syslog. Auf der Standardausgabe erscheinen vom nginx-Fehler-Log nur Meldungen ab Level `crit`                                                                                                                                                                                                                                               |
| Weitergabe               | Telemetriedaten-Service (G-16). Von dort gehen Logs mit Schweregrad ERROR an TI-SIM und alle Logs außer Security-Events, Angriffserkennungen und Decision-Logs an das Observability-Backend des Betreibers (A_28960). Das Access-Log des Authorization Servers (Logger `org.keycloak.http.access-log`) verwirft der Telemetriedaten-Service für das Observability-Backend des Betreibers auch dann, wenn Sie es einschalten (A_25744, A_27260); es steht nur auf der Standardausgabe des Authorization Servers und erreicht als INFO-Log auch TI-SIM nicht. Access-Logs des PEP gelangen nur in die Pipeline zum Observability-Backend des Betreibers; ihre Anfragezeile trägt kein Ziel, ein dennoch vorhandenes Ziel schwärzt der Telemetriedaten-Service (`"GET <redacted> HTTP/1.1"`, A_27260, A_25744). Die nginx-Fehlermeldungen des PEP gehen mit Schweregrad ERROR an TI-SIM und in dieselbe Pipeline zum Observability-Backend; Anfragezeile (`request:`), Upstream-URL (`upstream:`) und `referrer:` schwärzt der Telemetriedaten-Service in beiden Pipelines (A_27260), die Client-IP-Adresse (`client:`) nur in der Pipeline zum Observability-Backend des Betreibers (A_28960); zu TI-SIM bleibt sie erhalten (A_28783). Auf der Standardausgabe stehen nginx-Fehlermeldungen nur ab Level `crit`, dann ungekürzt |

### G-16 Telemetriedaten und Logs an die gematik

Siehe [Wie der Telemetriedaten-Service funktioniert](../Erklärungen/Wie_der_Telemetrie-Daten_Service_funktioniert.md).

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | **An TI-SIEM:** Security-Events und Angriffserkennung (G-14), **OPA-Decision-Logs** mit dem Ergebnis der Policy-Entscheidung (A_28867); welche Teile der Eingabe der Policy Engine sie zusätzlich enthalten, legt das von der gematik bereitgestellte Policy-Bundle fest (Maskierung über `system.log.mask`), ohne Maskierung ist es die vollständige Eingabe (u. a. IP-Adresse, Telematik-ID bzw. KVNR, ProfessionOID, Client-ID, Gerätedaten), Security KPIs, Spans von Authorization Server und PEP. **An TI-SIM:** Logs und Metriken des Resource Servers, Logs mit Schweregrad ERROR, Spans des PEP. Spans enthalten u. a. Client-IP-Adresse, Client-ID (`app.installation.id`), ProfessionOID, Produktdaten, User-Agent und die Route (`http.route`, der Name der nginx-Location), aber weder Pfad noch Query-String (`url.path` und `url.query` tragen `REDACTED`); das gilt bei ASL auch für die entschlüsselte innere Anfrage (G-12) |
| Zweck                    | Betriebs- und Sicherheitsüberwachung der TI durch die gematik (gemSpec_ZETA, A_28783, A_28793); Weitergabe so verändert, dass keine Profilbildung möglich ist (A_27260, A_25744)                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten. Der `redaction`-Prozessor schwärzt in Attributen und Log-Inhalten Token, E-Mail-Adressen, Schlüssel, Zertifikate, Zugangsdaten und weitere Muster, aber keine KVNR, Telematik-ID oder IP-Adressen. Die Client-ID ist bewusst von der Schwärzung ausgenommen                                                                                                                                                                                                                                                             |
| Speicherung und Löschung | Keine Datenhaltung im Telemetriedaten-Service. Die Sende-Warteschlange an TI-SIEM und TI-SIM liegt auf einem PersistentVolumeClaim (Standard 5 Gi), bis der Export gelingt; nach rund 30 Minuten erfolgloser Wiederholungen oder bei voller Warteschlange werden Daten verworfen. Bei aktivierter KPI-Persistenz (`kpiMetricsPersistence.enabled`) speichert ein Prometheus die KPI-Zähler (ohne Personenbezug) 7 Tage                                                                                                                                                                                 |
| Weitergabe               | gematik (TI-SIEM, TI-SIM); optional das Observability-Backend des Betreibers. Dorthin filtert der Telemetriedaten-Service Security-Events, Decision-Logs und Security KPIs aus den Logs und Metriken heraus und entfernt aus den Span-Attributen Client-IP-Adresse (`client.address`, `http.client_ip`, `ipAddress`, `zeta.client.ip`), Client-ID (`app.installation.id`, `zeta.client.id`, `kc.clientId`, `kc.details.client_assertion_*`), Nutzer-ID (`kc.userId`), Nutzertyp (`user.roles`), Produktdaten (`product.id`, `product.version`) und User-Agent (`user_agent.original`, `http.user_agent`); ProfessionOID (`profession.oid`) und Route bleiben. Verworfen werden die internen Spans des PEP und Spans mit `attackDetection.capecId` (siehe G-14), weitere Traces werden nicht gefiltert. In den SERVER-Spans des PEP ersetzt er für alle Empfänger `url.path` und `url.query` durch `REDACTED` und entfernt `http.target`, `url.full` und `http.url`; die Route (`http.route`) bleibt. Shared Signals (SSF/CAEP) übermittelt ZETA-Guard nicht; sie werden laut gemSpec_ZETA Kap. 4.7.2 bis auf Weiteres nicht unterstützt |

### G-17 Benachrichtigungs-E-Mails

Nur im mobilen Client-Flow.

| Kriterium                | Angabe                                                                                                              |
|--------------------------|---------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | E-Mail-Adresse, Client-Name des betroffenen Geräts, Art des Ereignisses                                             |
| Zweck                    | Benachrichtigung des Versicherten, wenn ein Gerät hinzugefügt oder entfernt oder die E-Mail-Adresse geändert wird (A_25750) |
| Art und Betroffene       | Personenbezogene Daten von Versicherten                                                                             |
| Speicherung und Löschung | Keine Speicherung in ZETA-Guard                                                                                     |
| Weitergabe               | SMTP-Server des Betreibers                                                                                          |

### G-18 Daten des Notification Service

Nur bei `notificationService.enabled: true` (Vorschau). Siehe
[Wie der Notification Service funktioniert](../Anleitungen/Wie_der_Notification_Service_funktioniert.md#datenhaltung-und-löschung).

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | **Notification-Konfiguration** (Pusher) je Nutzer: Nutzerkennung (KVNR bzw. Telematik-ID), je Gerät App-ID, Pushkey (Zustell-Token von APNs/FCM), Art, App- und Geräte-Anzeigename, Sprache, Profil-Tag, URL und Format des Push Gateway, Schlüsselmaterial für verschlüsselten Push (monatlich abgeleitetes Geheimnis und AES-Schlüssel) sowie die **Kanalzustände** des Geräts. **Zuordnungen** Pushkey → Nutzerkennungen. **Notification Events** (Benachrichtigungen des Fachdienstes): Nutzerkennung, Kanal, Priorität, Status, Annahmezeitpunkt, Referenz und **Notification Payload**. **Idempotenz-Belege** (ohne Nutzerkennung). **Historie** je Gerät (optional): Nutzerkennung, Pushkey, höchstens 50 Nachrichten mit Payload |
| Zweck                    | Zustellung von Push-Benachrichtigungen des Fachdienstes an die Geräte der Nutzer |
| Art und Betroffene       | Personenbezogene Daten von Versicherten bzw. Leistungserbringern; der Gerätename kann personenbezogen sein, den Inhalt der Payload bestimmt der Fachdienst |
| Speicherung und Löschung | **Notification-Datenbank** (standardmäßig ein eigenes CloudNativePG-Cluster, alternativ eine externe Datenbank). Benachrichtigungen und Idempotenz-Belege entstehen nur, wenn mindestens ein Gerät den Kanal aktiviert hat, und werden nach `NOTIFICATION_PERSISTENCE_RETENTION` (Standard 24 Stunden, A_29988) unlesbar und beim nächsten Purge-Lauf (Standard alle 5 Minuten) gelöscht. Pusher, Kanalzustände, Zuordnungen und Schlüsselmaterial haben kein Verfallsdatum: Sie werden nur gelöscht, wenn der Client den Pusher abmeldet oder das Push Gateway den Pushkey bei einer Zustellung als `rejected` meldet; eine Löschung bei Inaktivität oder beim Löschen der ZETA-Client-Registrierung gibt es nicht. Die Historie eines Geräts wird als Ganzes nach `notificationService.historyRetention` (Standard 30 Tage) ab ihrem ersten Eintrag gelöscht, ebenso, sobald der Nutzer den Pushkey nicht mehr hält. Die Zustellwarteschlange liegt nur im Arbeitsspeicher. **Ohne Sealing** (Standard) liegen alle Datensätze im Klartext vor, die Nutzerkennung auch im Primärschlüssel. **Mit Sealing** (HSM-gestützt, nur innerhalb einer VAU zulässig, A_29957) sind die Datensätze verschlüsselt und die Schlüssel per HMAC pseudonymisiert; Ablaufzeitpunkt und Keychain-ID bleiben lesbar |
| Weitergabe               | **Push Gateway** des App-Anbieters und von dort APNs bzw. FCM: Benachrichtigungs-ID, Priorität, App-ID, Pushkey, Format und Payload; bei `encryptionEnabled` ist nur die Payload Ende-zu-Ende-verschlüsselt, Referenz des Fachdienstes und Schlüsselkennung gehen im Klartext mit. Keine Nutzerkennung, keine Anzeigenamen. **Fachdienst:** Kanalstatus, ob und wie viele Geräte registriert sind, Annahmebestätigungen. **Client:** eigene Pusher (ohne Schlüsselmaterial) und Historie. **Telemetriedaten-Service:** Anwendungslogs und Metriken ohne Nutzerkennungen, Pushkeys oder Payloads |

### G-19 Technische Informationsobjekte des ZETA-Guards

Schlüssel, Zertifikate, Vertrauensanker, Images, Policies und Konfiguration, die der ZETA-Guard verarbeitet. Sie enthalten keine personenbezogenen Daten, soweit nicht ausdrücklich vermerkt, schützen aber personenbezogene Daten; ihren Schutz richtet der Betreiber nach dem Schutzbedarf des Fachdienstes aus. Die Angaben beschreiben die Standardwerte des Helm-Charts; ist ein Objekt optional oder setzt der Guard-Code es nicht selbst um, steht das in der Tabelle.

#### Schlüssel und Keychains

| Informationsobjekt | Inhalt und Zweck | Speicherung, Schutz und Lebensdauer | Weitergabe |
|--------------------|------------------|-------------------------------------|------------|
| Auth Server Token-Signaturschlüssel (PrK.AuthS.Sig) | Privater ES256-Schlüssel, mit dem der Authorization Server Access-, Refresh- und ID-Token sowie sein Entity Statement signiert | Standard: Realm-Schlüssel in der PDP-Datenbank (Terraform erzeugt ihn), nur mit Spree Integrity Provider spaltenverschlüsselt. Optional im HSM (`authserver.hsm.tokenSigning`, Standard aus): Dann liegt nur die Schlüssel-ID in Keycloak, die Signatur erfolgt über den HSM-Proxy, bei Ausfall ohne Software-Fallback (`failClosed`, Standard an). Eine Rotation setzt der Guard-Code nicht um, sie läuft über Terraform-Skripte | Der öffentliche Teil über JWKS; der private Schlüssel verlässt Datenbank bzw. HSM nicht |
| PEP Signaturschlüssel (PrK.PEP.Sig) | Privater Schlüssel, mit dem der PEP das ASL-Schlüsselpaket signiert (ECDSA-SHA256); dazu gehören Zertifikat und Kette (`signer_cert.pem`, `issuer_cert.pem`, `roots.json`) | Nur bei aktiviertem ASL (`pepproxy.asl_enabled`, Standard aus). Standard: Datei `signer_key.pem` aus dem vom Betreiber angelegten Secret `asl-identity`. Optional im HSM (`pepproxy.asl_hsm_key`, setzt `hsmProxyAddr` voraus). Keine automatische Rotation; der PEP warnt, wenn das Zertifikat in weniger als sieben Tagen abläuft | Zertifikat und Signatur an ASL-Clients; der Schlüssel bleibt im PEP bzw. HSM |
| PEP ASL-Schlüsselpaar (PrK/PuK.PEP.ASL) | Schlüsselpaar (ECDH P-256 und ML-KEM-768) für den ASL-Handshake mit dem Client, vom PEP-Signaturschlüssel signiert | Entsteht beim Start des PEP und liegt nur im Arbeitsspeicher, nicht im HSM und nicht auf dem Datenträger. 30 Tage gültig, keine automatische Rotation; ein Neustart erzeugt ein neues Paar | Der öffentliche Teil, signiert, an ASL-Clients |
| DB-Verschlüsselungsschlüssel (SymK.DB.Enc, KEK_DB) | Der Spree Integrity Provider verschlüsselt Spalten der PDP-Datenbank (AES-256-GCM) mit Schlüsseln aus einer Keychain. Ein Schlüssel im HSM (Key Encryption Key - KEK; `HSM_PROXY_KEK_ID`) schützt diese Keychain; einen einzelnen Datenbankschlüssel gibt es nicht | Nur mit `authserver.dbEnc.enabled` (Standard aus). Der KEK verlässt das HSM nie; geht er verloren, ist die Datenbank nicht mehr entschlüsselbar. Rotation über die Slots FUTURE, CURRENT und PREVIOUS, ein Crypto-Update-Provider verschlüsselt die Datenbank neu | Nur der HSM-Proxy sieht die Keychain-Schlüssel beim Entschlüsseln |
| HSM-Protected Keychain (AES/HMAC) | Keychain mit Verschlüsselungs- und HMAC-Schlüssel für den Spree Integrity Provider; ebenso die Keychain des Notification Service (G-18) | Spree: verschlüsselte Datei (`SPREE_KEYCHAIN_FILE`) oder Umgebungsvariable, beim Start über den HSM-Proxy entschlüsselt und danach nur im Arbeitsspeicher. Das Chart legt sie nicht an: Ein Init-Container (`keychainGenerator`) kann sie über den HSM-Proxy erzeugen und überschreibt keine vorhandene Datei. Notification Service: Keychain mit Versionen (`activeFrom`), beim ersten Zugriff entschlüsselt, im Arbeitsspeicher, beim Beenden überschrieben | Keine |
| Entity-Listener Integrity Key (HMAC) | HMAC-SHA-256-Schlüssel aus der Keychain für die Zeilen- und Tabellenprüfsummen der Keycloak-Datenbank | Wie die Keychain, nur im Arbeitsspeicher; Rotation mit der Keychain | Keine |
| Push-Schlüsselmaterial | Je Pusher ein monatlich abgeleitetes gemeinsames Geheimnis und ein AES-Schlüssel für den verschlüsselten Push (G-18, C-10) | In der Notification-Datenbank im Datensatz des Pushers, ohne Sealing im Klartext; verschwindet mit dem Pusher. Das Ausgangsgeheimnis, aus dem es abgeleitet wird, speichert der Dienst nicht | Keine. Das SDK erzeugt das Ausgangsgeheimnis und übermittelt es bei der Pusher-Registrierung; beide Seiten leiten daraus dasselbe Material ab (C-10) |
| Notification-Service-Data Encryption Key (DEK) | Schlüssel, mit dem der Notification Service bei aktivem Sealing seine Datensätze verschlüsselt (AES-256-GCM, Schlüssel je Datensatz per HKDF abgeleitet) | Teil der Keychain des Notification Service, nur im Arbeitsspeicher; ein Job prüft die Rotation stündlich. Nur mit `notificationService.sealing.enabled` (Standard aus, nur in einer VAU zulässig, A_29957) | Keine |
| Pseudonymisierungs-HMAC-Schlüssel | Schlüssel, aus dem der Notification Service bei aktivem Sealing die Speicher-IDs per HMAC pseudonymisiert | Teil derselben Keychain | Keine |
| HSM-Proxy-Key-ID und Zugriffscredentials | Schlüssel-IDs, mit denen Guard-Komponenten Schlüssel im HSM ansprechen (`HSM_PROXY_KEY_ID`, `HSM_PROXY_TOKEN_KEY_ID`, `HSM_PROXY_KEK_ID`, `pepproxy.hsmTlsKeyId`, `asl_hsm_key`); die IDs sind keine Geheimnisse. Berechtigungen und Pairing liegen im HSM-Proxy außerhalb des Guards | Helm-Values und Umgebungsvariablen. Die Java-Clients (Authorization Server, Notification Service) kennen keine Zugangsdaten und sprechen unverschlüsseltes gRPC; mTLS nach A_28830 ist dort noch nicht umgesetzt. Der PEP verbindet sich ohne `pepproxy.hsmProxyPlainTextAccepted` (Standard aus) nur mit einer Loopback-Adresse unverschlüsselt und braucht sonst eine `https://`-Adresse; er kann auch mTLS (`HSM_PROXY_CA`, `HSM_PROXY_CLIENT_CERT`, `HSM_PROXY_CLIENT_KEY`), das Chart bietet keine Property, um sie zu setzen (nur `pepproxy.extraVolumes` für die Zertifikatsdateien) | An den HSM-Proxy |
| HSM-Proxy-Request und Response-Daten | gRPC-Aufrufe der Guard-Komponenten an den HSM-Proxy (Sign, GetPublicKey, Encrypt, Decrypt, GetCertificate). Der Proxy sieht beim Verschlüsseln und Entschlüsseln die Schlüssel im Klartext und beim Signieren die Daten bzw. Digests | Der Guard speichert sie nicht. Der Kanal ist bei unverschlüsseltem gRPC nur durch Cluster-Netz, Service Mesh und NetworkPolicies geschützt. Der Notification Service startet mit aktivem Sealing nur, wenn der Betreiber das unverschlüsselte gRPC ausdrücklich akzeptiert (`notificationService.hsm.plainTextAccepted`) | An den HSM-Proxy des Betreibers |
| Gematik-OIDC-Access-Token | Tokens, mit denen Guard-Komponenten auf gematik-Dienste zugreifen: ein Google-OIDC-ID-Token für TI-SIEM und TI-SIM (Telemetrie-Export) und ein OAuth-Access-Token für den Abruf des OPA-Bundles | Kubernetes-Secrets `ti-siem-token`, `ti-sim-token` (nur mit `gematikConnectionEnabled`, Standard an) und `opa-gcp-token` (nur mit Workload Identity Federation). Das Chart legt sie ohne Inhalt an; ein Job schreibt sie nach jeder Installation und jedem Upgrade, CronJobs erneuern sie (TI-SIEM alle 30, OPA alle 45 Minuten) und überschreiben die alten; ein Token gilt etwa eine Stunde | Telemetriedaten-Service und OPA; als Bearer-Token an die gematik |
| Workload-Identity-Subject-Token | Projiziertes ServiceAccount-Token (eine Stunde gültig) des Jobs und der CronJobs, die die gematik-Tokens schreiben und erneuern; es wird bei Google STS gegen ein kurzlebiges Token getauscht | Nur als Datei im Container des Jobs bzw. CronJobs, in keinem Secret; vom Kubelet erneuert | An Google STS |
| Kubernetes-/ZETA-Guard-IDP-Schlüssel | Schlüssel, mit dem der OIDC-Issuer des Kubernetes-Clusters das Workload-Token signiert. Ihn verwaltet der Betreiber des Clusters; einen eigenen IDP-Schlüssel enthält der Guard nicht | Beim Cluster-Betreiber; das Chart setzt nur die Verweise auf den Workload-Identity-Pool (`gematik.workloadIdentityFederation`) | Der öffentliche Teil an Google, das das Token damit prüft |

#### TLS, Zertifikate und Vertrauensanker

| Informationsobjekt | Inhalt und Zweck | Speicherung, Schutz und Lebensdauer | Weitergabe |
|--------------------|------------------|-------------------------------------|------------|
| Ingress TLS-Schlüssel (PrK.Ingress.TLS) | Privater Schlüssel (ECDSA P-256) des TLS-Zertifikats für den öffentlichen Hostnamen | Standard: Kubernetes-Secret `zeta-guard-tls`, von cert-manager erzeugt und erneuert (nur mit `issuer` oder `clusterIssuer`; sonst legt der Betreiber das Secret an). Optional im HSM (`nginxIngressHsm`, Standard aus) | Nur an die Ingress-Pods |
| PEP TLS-Schlüssel (PrK.PEP.TLS) | Privater Schlüssel, falls der PEP selbst TLS terminiert (Port 8443) | Nur im HSM: Ohne `pepproxy.hsmProxyAddr` (Standard leer) gibt es am PEP keinen TLS-Listener. Schlüssel-ID `pepproxy.hsmTlsKeyId` (Standard `tls.p256`); der Schlüssel verlässt das HSM nicht, Rotation im HSM | Keine |
| Auth Server TLS-Schlüssel (PrK.AuthS.TLS) | Privater Schlüssel, falls der Authorization Server selbst TLS terminiert | Optional und standardmäßig aus (TLS endet am Ingress): als Secret (`authserver.tls.certSecretName`) oder im HSM (`authserver.hsm.tls`) | Keine |
| TLS-Zertifikat (C.Ingress.TLS, C.PEP.TLS) | Öffentliches X.509-Zertifikat für die TLS-Terminierung (Hostname, öffentlicher Schlüssel) | Ingress: Secret `zeta-guard-tls`, cert-manager erneuert es. PEP: Datei (`pepproxy.hsmTlsCert`, Standard `tls.p256.pem`), vom Betreiber bereitzustellen; keine Rotation im Chart | An jeden TLS-Client |
| Service-Mesh-mTLS-Identitäten | Workload-Zertifikate für mTLS zwischen Guard-Komponenten | Nur mit Istio (`global.istio.enabled`, Standard aus): Das Chart setzt `PeerAuthentication` im Modus STRICT, die Zertifikate stellt und erneuert die Istio-Steuerungsebene selbst. Ohne Mesh sind die Verbindungen im Cluster unverschlüsselt | Nur an die Gegenstellen im Mesh |
| TI Root CA / TSL / Komponenten-PKI-Zertifikate | Vertrauensanker für die Prüfung von TI-Zertifikaten (SMC-B, OCSP-Signer, TPM-Hersteller, ASL-Signer). Guard: Der Provisioning Processor legt sie als Keystores (`smcb-trust-roots.p12`, `tpm-trust-roots.p12`, `ocsp-signers.p12`) und als `roots.json` in `/var/trust-data` ab. Client: Das SDK lädt für ASL die Liste `roots.json` von `download.tsl.ti-dienste.de` | Guard: pod-lokales Volume, täglich aktualisiert (`provisioningProcessor.schedule`, Zeitzone Europe/Berlin); das Passwort der Keystores (Secret `pdp-truststores-pw`) schützt nur öffentliche Zertifikate; der PEP nutzt `roots.json` nur bei aktiviertem ASL. SDK: nur im Arbeitsspeicher, nach 24 Stunden neu geladen | Authorization Server, PEP und OPA über das gemeinsame Volume |
| Provisioning-Daten | Ergebnis des Provisioning Processors: TSL, `roots.json`, TPM-Hersteller-Stammzertifikate, Apple- und Google-Vertrauensanker, Federation-Master-URL (optional) und der Signaturschlüssel für OPA-Bundles | Pod-lokales Volume, bei jedem Lauf neu geschrieben. Das Provisioning-Image bezieht der Processor aus der gematik-Registry und prüft seine cosign-Signatur | Authorization Server, PEP und OPA über das gemeinsame Volume |
| Signaturzertifikate für Provisioning Container | Zertifikatskette, mit der der Provisioning Processor die cosign-Signatur des Provisioning-Images prüft. Das Chart prüft damit nur dieses Image; eine Prüfung der Anwendungs-Images enthält es nicht | Kubernetes-Secret, vom Betreiber bereitzustellen (`imageTrustCertchainSecretRef`, Pflichtwert; Demo: `gematik-image-signer-test`); keine Rotation | Nur Init-Container von Authorization Server, PEP und OPA |
| Federation Entity Statements | Entity Statement des Authorization Servers (`/.well-known/openid-federation`), signiert mit dem aktiven Realm-Schlüssel, Inhalt aus `ENTITY_STATEMENT_*` (u. a. Kontaktadresse des Betreibers). Der Guard ruft außerdem die Statements des Federation Masters und des sektoralen IDP ab | Das eigene Statement entsteht bei jeder Anfrage und ist eine Stunde gültig; fremde Statements liegen im Arbeitsspeicher, höchstens fünf Minuten. Die Federation-Master-URL stammt aus den Provisioning-Daten (`provisioningProcessor.federationMaster`, Standard aus) | Sektoraler IDP und Federation Master |
| JWKS des Authorization Servers | Öffentliche Schlüssel (`/realms/{realm}/protocol/openid-connect/certs`) zur Prüfung der Token-Signaturen | Der PEP hält sie im Arbeitsspeicher und prüft alle 300 Sekunden per bedingtem Abruf, bei unbekannter Schlüssel-ID sofort. Das SDK ruft sie nicht ab | Öffentlich; Abruf durch PEP und beliebige Clients |
| PoPP JWKS | Öffentliche Schlüssel des PoPP-Servers zur Prüfung von PoPP-Tokens; der PEP liest sie aus dem Entity Statement des PoPP-Servers. Nur mit `pepproxy.nginxConf.poppIssuer` (Standard leer, PoPP aus) | Arbeitsspeicher des PEP, alle 300 Sekunden aktualisiert | Keine |

#### Images, Policies und Konfiguration

| Informationsobjekt | Inhalt und Zweck | Speicherung, Schutz und Lebensdauer | Weitergabe |
|--------------------|------------------|-------------------------------------|------------|
| ZETA OCI Images | Container-Images der Komponenten (Authorization Server, PEP, Ingress, OPA, Telemetriedaten-Service, Notification Service, Provisioning Processor, Keychain-Generator); die Versionen legt das Chart fest | Registry der gematik (`global.registry_host`) oder eine eigene Registry, Zugang über `imagePullSecrets`. Das Chart verifiziert die Signatur der Anwendungs-Images nicht | An die Betreiber |
| Daten-/Provisioning-Images | Signierte Datencontainer: das Provisioning-Image mit den Vertrauensankern und das OPA-Policy-Bundle als OCI-Artefakt. Weitere Konfigurations- oder Truststore-Images gibt es nicht | Provisioning-Image: beim Start bezogen, cosign-Signatur geprüft, per Digest festgelegt. Bundle: siehe OPA Bundle | Provisioning Processor und OPA |
| ZETA-Guard Plugin-Code (Keycloak-Adapter) | Die kompilierten Keycloak-Erweiterungen (Token Exchange, Client-Registrierung, Sperrliste, Admin-Events, HSM-Anbindung u. a.) | Im Image des Authorization Servers eingebaut (`/opt/keycloak/providers`), in keinem Secret oder ConfigMap; Lebensdauer wie das Image | Nur Pods des Authorization Servers |
| OPA Policies | Rego-Regeln der Policy Engine: Entscheidung über die Token-Ausstellung anhand von ProfessionOID, Produkt, Version, Scopes und Audience; Ergebnis `allow` mit Token-Laufzeiten oder `deny` | Standard: aus dem OPA-Bundle der gematik-Registry (das Chart verweist auf ein Test-Bundle, die produktiven Policies liegen nicht im Chart). Fallback: ein Allow-All-Stub im ConfigMap `opa-policy`, nur wenn `opa.bundle.enabled=false` | An die Policy Engine; der Authorization Server fragt sie und die Simulationsinstanz ab |
| OPA Bundle | Signiertes OCI-Artefakt aus Policies und PIP-Daten; aktiv `latest`, Simulation `latest-sim` | OPA lädt es alle 60 Sekunden von `opa.bundle.url`; Zugang per Token (`opa-gcp-token`) oder Secret. Zwischenspeicher `/var/opa` als emptyDir, beim Pod-Neustart verloren; ist die Registry dann nicht erreichbar, trifft OPA keine Entscheidung (Antwort 503) | Nur OPA-Pods |
| OPA Bundle Signaturen | Signatur des Bundles; OPA prüft sie mit dem öffentlichen Schlüssel aus den Provisioning-Daten (`opa.bundle.verification`, Standard aktiv, Algorithmus ES256) | Die Signatur ist Teil des Bundles. Die `keyId` ist ein Pflichtwert (ab Chart 2.0.5 bricht das Chart ohne sie ab); der Schlüssel wird bei jedem Pod-Start neu geladen. Den privaten Signaturschlüssel hält der Herausgeber, nicht der Guard | Nur OPA |
| PIP-Daten | Datenbasis der Policy: erlaubte Produkte und Versionen, Professionen, Audiences, Scopes und Token-Laufzeiten, als JSON im selben Bundle | Wie das OPA Bundle; im Arbeitsspeicher von OPA | Nur OPA |
| Guard-Konfiguration | Konfigurationsobjekte des Charts: ConfigMaps (`pep-nginx-conf`, `pep-well-known`, `opa-policy`, `opa-config`, `opa-simulation-config`) und Helm-Values (PEP-Routing, PoPP/ASL, OPA, Egress, Telemetrie). Geheimnisse liegen in Secrets (siehe unten) | Kubernetes-ConfigMaps bzw. Helm-Release; Lebensdauer wie das Release | An die jeweiligen Komponenten |
| Egress-Allow-List / Network Policy-Daten | IP-Blöcke je Ziel (`egress.*`, z. B. PIP, PoPP, Telemetrie), aus denen das Chart Egress-NetworkPolicies erzeugt | Kubernetes-NetworkPolicies, nur mit `networkPolicy.enabled` (Standard aus) | An Kubernetes |
| Component Configurations (Protocol-Mapper / Auth-Flows) | Von Terraform angelegte Keycloak-Konfiguration: Protocol-Mapper für die Token-Claims, Audience-Mapper, Scopes, Client-Policy-Profil, Registrierungs-Policy und die Anbindung des sektoralen IDP | PDP-Datenbank. Geheimnisse wie das Client-Secret zum sektoralen IDP liegen als Secret | Keine |
| Keycloak Realm-Settings / Konfiguration | Einstellungen des Realms `zeta-guard`, die Terraform setzt: Signaturalgorithmus ES256, Rotation der Refresh-Tokens ohne Wiederverwendung, Sitzungsdauer (Standard 24 Stunden idle und maximal), SMTP-Server, Event-Listener, Client-Policies. Die Token-Laufzeiten bestimmt OPA, nicht der Realm | PDP-Datenbank | Keine |

#### Datenbankschutz, Fehlerobjekte und Durchleitung

| Informationsobjekt                           | Inhalt und Zweck                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | Speicherung, Schutz und Lebensdauer                                                                                                                                                                                                                                                        | Weitergabe             |
|----------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------|
| Geschützte Datenfelder (Encrypted DB Fields) | Felder der Keycloak-Datenbank, die der Spree Integrity Provider verschlüsselt (AES-256-GCM): E-Mail-Adresse des Nutzers, Nutzer- und Client-Attribute, Zugangsdaten, Client-Secret, Realm-, Komponenten- und Servereinstellungen (u. a. Schlüsselkonfiguration). Nur mit Zeilenprüfsumme, ohne Verschlüsselung: u. a. `FEDERATED_IDENTITY`, `REVOKED_TOKEN`, Realm, Rollen und Authentifizierungsabläufe. Nicht abgedeckt: `ZETA_CLIENT_DATA` (u. a. letzte Client-IP-Adresse), `ZETA_USER_DATA`, `ADMIN_EVENT_LOG` und die Sitzungstabellen | PDP-Datenbank; nur mit aktivierter Spaltenverschlüsselung (`authserver.dbEnc.enabled`, Standard aus). Enthält personenbezogene Daten (G-1 bis G-4)                                                                                                                                         | Keine                  |
| Entity Listener Hash-Chain-Daten             | Prüfsummen des Spree Integrity Providers: ein HMAC je Zeile und je Tabelle eine MuHash-Aggregation über die IDs der Zeilen. Sie erkennen hinzugefügte oder gelöschte Zeilen. Es ist keine Kette; die hash-verkettete Liste `ADMIN_EVENT_LOG` ist ein anderes Plugin (G-13)                                                                                                                                                                                                                                                                   | PDP-Datenbank (`SPREE_ROW_CHECKSUM`, `SPREE_TABLE_CHECKSUM`); nur mit aktivierter Integritätsprüfung (Standard aus)                                                                                                                                                                        | Keine                  |
| Database Schema Extensions                   | Zusatztabellen des Spree Integrity Providers (`SPREE_ROW_CHECKSUM`, `SPREE_TABLE_CHECKSUM`, `SPREE_CONFIGURATION`, `SPREE_TABLE_CRYPTO_UPDATE`); einige Spalten (E-Mail-Adresse, Client-Secret) sind für den Chiffretext verlängert                                                                                                                                                                                                                                                                                                          | PDP-Datenbank, mit Liquibase angelegt, sobald das Plugin aktiv ist                                                                                                                                                                                                                         | Keine                  |
| Fehlerdetails / JSON-Fehlerobjekte           | Strukturierte Fehlerantworten: Authorization Server `{error, error_description}` am Token-Endpunkt bzw. `application/problem+json` in der Client-Verwaltung; PEP `{error, error_description, error_uri}` mit Header `zeta-error-origin: pep`; Notification Service `{errorCode, errorDetail}`. Fehlertexte können Werte der Anfrage enthalten, im PEP z. B. Typ, Algorithmus oder Thumbprint eines Tokens; bei einer PoPP-Abweichung nennt der PEP die verglichenen Telematik-IDs nicht                                                                                                                                                                                                     | Nicht gespeichert; der Fehlertext des PEP geht zusätzlich in die Angriffserkennung (G-14). Der Notification Service hält `errorDetail` bewusst allgemein, damit Pushkey und Schlüsselmaterial nicht austreten                                                                              | An den Client          |
| Fachdienst-Request und Fachdienst-Response   | Fachliche HTTP-Anfragen und -Antworten zwischen Client und Fachdienst mit den Daten des Fachdienstes, ggf. Gesundheitsdaten (personenbezogen, den Inhalt bestimmt der Fachdienst). Der PEP prüft Header und Token, liest den Body aber nicht und verändert ihn nicht. Nur mit ASL entschlüsselt er den Body im Arbeitsspeicher und reicht die innere Anfrage über Loopback weiter (G-12)                                                                                                                                                     | Keine dauerhafte Speicherung. Der Body wird nicht geloggt. Größere Bodies puffert nginx vorübergehend in `/tmp`; das ist ein emptyDir auf dem Datenträger des Knotens, nicht im Arbeitsspeicher. Eine eigene Größenbegrenzung legt das Chart nicht fest, es gelten die nginx-Standardwerte | Fachdienst bzw. Client |

#### Kubernetes Secrets

Das Objekt „Kubernetes Secrets“ umfasst alle Secrets des Charts. Sie enthalten Geheimnisse, aber keine personenbezogenen Daten.

Secrets, die das Chart anlegt:

| Secret | Inhalt | Genutzt von | Konfigurierbar |
|--------|--------|-------------|----------------|
| `authserver-admin` | Benutzername und Passwort des Keycloak-Administrators | Authorization Server | `authserver.admin.secretRef`; das Passwort ist bei der Installation Pflicht |
| `pdp-truststores-pw` | Passwort der Truststore-Dateien (schützt nur öffentliche Zertifikate) | Authorization Server | `authserver.truststoresSecretRef` |
| `genesis-hash` | Startwert der Hash-Kette des Admin-Audit-Logs (G-13) | Authorization Server | `authserver.genesisHashSecretRef`; bei der Installation Pflicht, nicht ändern, sonst bricht die Kette |
| `smcb-hashing-pepper` | Pepper für die Hash-Benutzernamen (G-1, G-2) | Authorization Server | `authserver.smcbHashingPepperSecretRef`; bei der Installation Pflicht, ein Wechsel entwertet vorhandene Hashes |
| `authserver-additional-cas`, `notification-service-additional-cas` | Zusätzliche CA-Zertifikate (öffentlich) | Authorization Server, Notification Service | Nur wenn Zertifikate inline gesetzt sind |
| `hsm-tls` | Öffentliche Zertifikate des HSM-Simulators | Testumgebung | Nicht konfigurierbar |
| `ti-siem-token`, `ti-sim-token` | Token für den Telemetrie-Export (vom Chart ohne Inhalt angelegt; ein Job schreibt Platzhalter und erstes Token, CronJobs erneuern es) | Telemetriedaten-Service | Nur mit `gematikConnectionEnabled` |
| `opa-gcp-token` | Token zum Abruf des OPA-Bundles | OPA | Nur mit `opa.bundle.enabled` und Workload Identity Federation |
| `zeta-guard-tls`, `zeta-guard-admin-tls` | TLS-Zertifikat und -Schlüssel des Ingress (cert-manager) | Ingress | `issuer`, `clusterIssuer`, `adminTlsSecretName` |

Secrets, die der Betreiber bereitstellt:

| Secret | Inhalt | Genutzt von | Konfigurierbar |
|--------|--------|-------------|----------------|
| `asl-identity` | `signer-cert`, `signer-key`, `issuer-cert` für ASL, optional `ocsp-signer-cert` | PEP | Name fest; `signer-key` entfällt mit `asl_hsm_key`, `ocsp-signer-cert` nur mit `aslOcspSignerCert` |
| `imageTrustCertchainSecretRef` | Zertifikatskette zur Prüfung des Provisioning-Images | Authorization Server, PEP, OPA | Pflichtwert |
| Datenbank-Zugang | Benutzername und Passwort der PDP- bzw. Notification-Datenbank | Authorization Server, Notification Service | `authserverDb.kcDbSecretName`, `notificationService.db.secretName`; im Standardmodus legt der CloudNativePG-Operator sie an |
| `infinispan-admin` | Zugangsdaten des externen Infinispan | Authorization Server | `global.infinispanExternal.admin.secretName` |
| `imagePullSecrets` | Zugang zur Image-Registry | alle Komponenten | ja |
| Provisioning-Zugang | Registry-Zugang und Registry-CA für das Provisioning-Image | Provisioning Processor | `provisioningProcessor.registryCredentialsSecretRef` und CA-Verweis |
| Bundle-Zugang | Token für den Abruf des OPA-Bundles ohne Workload Identity | OPA | `opa.bundle.credentials.secretRef` |
| TLS und mTLS | Zertifikat und Schlüssel des Authorization Servers (`authserver.tls.certSecretName`), mTLS-Identität zum sektoralen IDP (`authserver.sekidp.mtls`), mTLS zum Push Gateway (`notificationService.pushGateway.mtls`) | Authorization Server, Notification Service | ja |

## ZETA-Client

Der ZETA-Client ist das ZETA-SDK, eingebettet in ein Primärsystem oder eine
App. Wo und wie das SDK speichert, hängt von der Plattform und der
`StorageConfig` ab, siehe
[Wie Sie das ZETA-SDK integrieren](../Anleitungen/Wie_Sie_das_ZETA_SDK_integrieren.md#storage)
und [Sichere Konfiguration des ZETA SDK](../SichereKonfigurationdesZETASDK.md).
Kurz zusammengefasst:

- **SDK-Storage** (Client-Storage und SDK-Cache): Das SDK legt seine Daten je Resource (Fachdienst) getrennt
  im SDK-Storage ab, auf Android, JVM und den Desktop-Plattformen
  verschlüsselt. Bei einer eigenen `StorageConfig` verantwortet die Anwendung
  die Verschlüsselung. Ausgenommen von der Trennung sind die Schlüssel im
  Hardware-Schlüsselspeicher von Android und iOS, die sich alle SDK-Instanzen
  einer App teilen.
- **iOS:** Der Standard-Speicher hält alle Daten unverschlüsselt nur im
  Arbeitsspeicher; ohne eigene `StorageConfig` gehen sie mit dem Ende der App
  verloren. Dauerhaft bleiben nur die Schlüssel in Secure Enclave und App
  Attest.
- **Keine Telemetrie:** Das SDK enthält keine Telemetrie-, Analyse- oder
  Crash-Reporting-Funktionen. Es überträgt Daten nur an ZETA-Guard, den
  Fachdienst, die Plattformdienste der Attestierung (Google Play Integrity,
  Apple App Attest), die OCSP-Responder bzw. CRL-Verteilpunkte und, bei
  TPM-Attestierung, an den konfigurierten Attestierungsdienst. Für ASL lädt es
  zusätzlich die Liste der TI-Root-CAs von `download.tsl.ti-dienste.de`.

Die Löschfunktionen des SDK wirken nur lokal (siehe
[Client-seitige Abmeldung](../Anleitungen/Wie_der_Client-Lebenszyklus_verwaltet_wird.md#client-seitige-abmeldung)):

- `logout()` löscht Tokens, DPoP-Schlüssel, ASL-Sitzung samt
  Zertifikats-Cache und das `zeta_route`-Cookie,
- `clearRegistration()` zusätzlich Registrierung und Discovery-Daten,
- `forget()` zusätzlich Instanzschlüssel, Attestierungszustand, Cache der
  Sperrprüfung und lokale Push-Daten. Die Schlüssel im
  Hardware-Schlüsselspeicher löscht `forget()` damit für alle SDK-Instanzen
  der App; ausgenommen ist der App-Attest-Schlüssel auf iOS, den die Plattform
  nicht löschen lässt,
- `close()` löscht das `zeta_route`-Cookie.

Serverseitig entfernt das SDK eine Registrierung nur im mobilen Flow über
`deleteClient()`; für die eigene Instanz ruft es danach `clearRegistration()`
auf.

### C-1 OAuth Protected Resource Metadata und Well-known (Discovery-Daten)

| Kriterium                | Angabe                                                                                              |
|--------------------------|-----------------------------------------------------------------------------------------------------|
| Inhalt                   | Inhalte der `.well-known`-Dokumente von PEP, Authorization Server und ggf. Notification Service mit Abrufzeitpunkt und ETag |
| Zweck                    | Auffinden von Endpunkten und Fähigkeiten des Fachdienstes                                           |
| Art und Betroffene       | Kein Personenbezug                                                                                  |
| Speicherung und Löschung | SDK-Storage; nach höchstens 24 Stunden neu abgerufen, bis dahin bleibt der alte Stand gespeichert; gelöscht mit `clearRegistration()` und `forget()` |
| Weitergabe               | Keine                                                                                               |

### C-2 Client Instance Key und DPoP Key

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                       |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Schlüsselpaar der Client-Instanz (als Software-Schlüssel mit Erzeugungszeitpunkt), DPoP-Schlüsselpaar, bei hardwarebasierter Attestierung (Android, Apple-Plattformen) zusätzlich der Attestierungsschlüssel                                                                                                                                                                                                                                                                                                       |
| Zweck                    | Authentisierung der Client-Instanz (`private_key_jwt`), Bindung der Tokens (DPoP), Attestierung                                                                                                                                                                                                                                                                                                                                             |
| Art und Betroffene       | Der öffentliche Schlüssel identifiziert die Client-Instanz eindeutig und ist personenbeziehbar                                                                                                                                                                                                                                                                                                                                               |
| Speicherung und Löschung | **Instanzschlüssel:** bei hardwarebasierter Attestierung im Hardware-Schlüsselspeicher (Android Keystore mit StrongBox bzw. TEE, Secure Enclave), von allen SDK-Instanzen der App gemeinsam genutzt; sonst als Software-Schlüssel im SDK-Storage. Gelöscht mit `forget()`. **DPoP-Schlüssel:** auf allen Plattformen als Software-Schlüssel im SDK-Storage, gelöscht mit `logout()`. Auf der JVM legt das SDK beide Schlüsselpaare, sofern verfügbar, im Schlüsselbund des Betriebssystems ab |
| Weitergabe               | Nur die öffentlichen Schlüssel: an ZETA-Guard bei der Registrierung (G-4) und in jedem DPoP-Proof (auch an den PEP)                                                                                                                                                                                                                                                                                                                          |

### C-3 Client-Registrierung und Attestierungszustand

| Kriterium                | Angabe                                                                                                                                                                       |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Registrierungsantwort je Authorization Server (Client-ID, `client_name`, JWKS, Redirect-URIs, Status, ggf. weitere vom Server gelieferte Felder); Attestierungszustand (Typ, Key-ID, Attestierungsobjekt bzw. Zertifikatskette, ZETA-Attestierungs-Token) |
| Zweck                    | Wiederverwendung der Registrierung, erneute Registrierung ohne erneute Plattform-Attestierung (Fast Path)                                                                   |
| Art und Betroffene       | Pseudonym; identifiziert die Client-Instanz. Den `client_name` legt die Anwendung fest                                                                                      |
| Speicherung und Löschung | SDK-Storage; Registrierung gelöscht mit `clearRegistration()`, Attestierungszustand mit `forget()`                                                                          |
| Weitergabe               | ZETA-Guard (G-4)                                                                                                                                                             |

### C-4 Posture-Daten (Geräte- und Plattformdaten)

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Client Statement mit Client-ID, Plattform, Posture-Typ, Zeitpunkt der Attestierung und einer Posture mit Produkt-ID und -Version sowie je Plattform: **Android:** API-Level, Sicherheits-Patch- und Mainline-Patch-Level, Hersteller, Produkt, Modell, Board, Verschlüsselungsstatus des Speichers, Unterstützung von Verified Boot, Gerätesperre, Biometrie- bzw. Gerätecode-Fähigkeit, Passwortkomplexität, Nonce, mit dem Attestierungsschlüssel signierte Prüfsumme, optional Play-Integrity-Token. **Apple:** Systemname und -version, Gerätemodell, App-Attest-Key-ID, Attestierungsobjekt (Zertifikatskette, Receipt, Authenticator-Daten) und Assertion. **Software (JVM, Desktop, mobile Geräte ohne Hardware-Attestierung):** Betriebssystem und Version, Architektur, öffentlicher Instanzschlüssel, Attestierungs-Challenge. **TPM:** Betriebssystem und Version, Architektur, Attestierungsschlüssel, TPM-Quote, Event-Log, EK-Zertifikatskette |
| Zweck                    | Nachweis der Integrität von Gerät und Client-Software gegenüber ZETA-Guard (Attestierung, A_26585-02)                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Art und Betroffene       | Gerätedaten; mit der Client-ID personenbeziehbar. Die EK-Zertifikatskette identifiziert das TPM und damit das Gerät eindeutig                                                                                                                                                                                                                                                                                                                                                                                              |
| Speicherung und Löschung | Bei jeder Token-Anfrage neu erhoben, nicht gespeichert                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Weitergabe               | ZETA-Guard (G-5, G-7); Google Play Integrity und Apple App Attest im Rahmen der Plattform-Attestierung; bei TPM-Attestierung der von der Anwendung konfigurierte Attestierungsdienst                                                                                                                                                                                                                                                                                                                                         |

### C-5 SMC-B-Zertifikat und SMC-B-Schlüssel

Nur in Primärsystemen mit SMC-B-Anmeldung.

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                 |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | SMC-B-Zertifikat (Telematik-ID, ProfessionOID, Name, Organisation) und die mit der SMC-B erzeugte Signatur über das Subject Token; die Telematik-ID wird `sub` des Subject Tokens                                                                                                                       |
| Zweck                    | Authentisierung der Institution beim Token Exchange (G-1)                                                                                                                                                                                                                                              |
| Art und Betroffene       | Personen- bzw. institutionsbezogene Daten von Leistungserbringern                                                                                                                                                                                                                                      |
| Speicherung und Löschung | Nicht vom SDK gespeichert. Den Zugriff auf die SMC-B stellt die Anwendung bereit: entweder über eine eigene Konnektor-Anbindung (`CustomSmcbTokenProvider`) oder über einen PKCS#12-Keystore (`SmbTokenProvider`). Im zweiten Fall hält das SDK Pfad bzw. Inhalt des Keystores, Alias und Passwort für die Laufzeit im Arbeitsspeicher und lädt Zertifikat und Schlüssel bei jedem Token Exchange neu |
| Weitergabe               | ZETA-Guard                                                                                                                                                                                                                                                                                             |

### C-6 Nutzeridentitätsdaten aus id_token und E-Mail (Offband-Kontaktinformation)

Nur im mobilen Client-Flow (Vorschau), siehe
[Wie Sie den mobilen Client-Flow mit dem ZETA-SDK umsetzen](../Anleitungen/Wie_Sie_den_mobilen_Client-Flow_mit_dem_ZETA_SDK_umsetzen.md).

| Kriterium                | Angabe                                                                                                                                                                                                                                                                  |
|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | KVNR, Anzeigename und ggf. Geburtsdatum (in den Tokens, C-7); E-Mail-Adresse und Einmalcode; maskierte Adresse (`email_hint`); PKCE-Verifier, `state` und `nonce` des Anmeldeflusses; Liste der Client-Instanzen (Geräte) der Identität                                |
| Zweck                    | Anmeldung über den sektoralen IDP, Bindung und Änderung der E-Mail-Adresse, Verwaltung der eigenen Geräte                                                                                                                                                              |
| Art und Betroffene       | Personenbezogene Daten von Versicherten                                                                                                                                                                                                                                 |
| Speicherung und Löschung | Nicht gespeichert: E-Mail-Adresse und Einmalcode fragt das SDK über den `OtpCallback` der App ab bzw. erhält sie als Parameter (`changeEmail`, `verifyEmailChange`); PKCE-Verifier, `state` und `nonce` liegen nur im Arbeitsspeicher. Identitätsdaten nur als Teil der Tokens |
| Weitergabe               | ZETA-Guard (G-3); die Anmeldung beim sektoralen IDP erfolgt im Browser bzw. in dessen App                                                                                                                                                                              |

### C-7 Tokens

| Kriterium                | Angabe                                                                                                                                                       |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Access- und Refresh-Token mit den Claims aus G-8 und ihre Ablaufzeitpunkte; im mobilen Flow zusätzlich ein Access-Token für die Geräte- und E-Mail-Verwaltung und das kurzlebige E-Mail-Binding-Token; Tokens für den Notification Service |
| Zweck                    | Zugriff auf den Fachdienst, die Client-Verwaltung und den Notification Service über den PEP                                                                  |
| Art und Betroffene       | Personenbezogene Daten von Leistungserbringern bzw. Versicherten                                                                                             |
| Speicherung und Löschung | SDK-Storage, gelöscht mit `logout()`, `clearRegistration()` und `forget()`. E-Mail-Binding-Token und Tokens des Notification Service nur im Arbeitsspeicher; letztere löschen die drei Funktionen nicht, sie verfallen mit ihrem Ablauf oder dem Ende des Prozesses |
| Weitergabe               | ZETA-Guard (PEP, Authorization Server)                                                                                                                       |

### C-8 ASL Session Key und Sticky-Session-Cookie

| Kriterium                | Angabe                                                                                                                                   |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | ASL-Connection-ID und Sitzungsschlüssel; Zertifikate des ASL-Servers samt Ausstellerkette; Wert des Cookies `zeta_route`                 |
| Zweck                    | Verschlüsselter Kanal zum PEP; Zuordnung zur selben Guard-Instanz                                                                        |
| Art und Betroffene       | Pseudonym                                                                                                                                |
| Speicherung und Löschung | SDK-Storage; gelöscht mit `logout()`, `clearRegistration()`, `forget()` und `close()`. Bei Aufrufen an den Fachdienst speichert das SDK den Wert jedes gesetzten Cookies an dieser Stelle, also auch Cookies des Fachdienstes; die internen Clients halten andere Cookies nur im Arbeitsspeicher |
| Weitergabe               | PEP                                                                                                                                      |

### C-9 Cache der Sperrprüfung

| Kriterium                | Angabe                                                                                                                   |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | OCSP- und CRL-Antworten zu TLS- und ASL-Serverzertifikaten                                                               |
| Zweck                    | Prüfung des Sperrstatus der Serverzertifikate                                                                            |
| Art und Betroffene       | Kein Personenbezug                                                                                                       |
| Speicherung und Löschung | SDK-Storage; wiederverwendet höchstens `revocationCacheDuration` (Standard und Minimum 3600 Sekunden) bzw. bis `nextUpdate`, abgelaufene Einträge bleiben bis `forget()` gespeichert |
| Weitergabe               | Keine; Anfragen gehen an die OCSP-Responder bzw. CRL-Verteilpunkte der Zertifikatsaussteller                             |

### C-10 Notification-Konfiguration und Push-Schlüsselmaterial

Nur auf Android und iOS mit dem Notifications-Modul (Vorschau), siehe
[Wie Sie das SDK-Notifications-Modul verwenden](../Anleitungen/Wie_Sie_das_SDK_Notifications-Modul_verwenden.md).

| Kriterium                | Angabe                                                                                                                                                                                                                                                         |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | **Gespeichert:** lokaler Pusher (Pushkey, App-ID) und Schlüsselmaterial für die Entschlüsselung (gemeinsames Geheimnis und AES-Schlüssel je Monat). **Übertragen:** Pusher-Registrierung mit Pushkey, App-ID, Geräte- und App-Anzeigename, Sprache, Profil-Tag, URL des Push Gateway, Ausgangsgeheimnis für die Schlüsselableitung und Schlüssel-ID; Kanalzustände. **Abgerufen:** Pusher aller Geräte des Nutzers (mit Anzeigenamen), Historie |
| Zweck                    | Empfang und Entschlüsselung von Push-Benachrichtigungen des Fachdienstes                                                                                                                                                                                       |
| Art und Betroffene       | Personenbezogene Daten des Gerätenutzers; Inhalt der Benachrichtigungen bestimmt der Fachdienst. Den Gerätenamen legt die Anwendung fest                                                                                                                       |
| Speicherung und Löschung | Pusher und Schlüsselmaterial im SDK-Storage, gelöscht mit `forget()` (nur lokal) bzw. `deletePusher` (serverseitig und lokal). Kanalzustände, entschlüsselte Benachrichtigungen und Historie speichert das SDK nicht, sondern übergibt sie der App          |
| Weitergabe               | Notification Service (G-18). Den Pushkey erhält die App von APNs bzw. FCM; das SDK kommuniziert nicht selbst mit diesen Diensten                                                                                                                              |

### C-11 Logs des SDK

| Kriterium                | Angabe                                                                                                                                                                                                                                                                                                                                                                                     |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Inhalt                   | Log-Meldungen des SDK. Auf `ERROR` (Standard) Fehlertexte, ggf. mit Fehlermeldungen des Servers, dem `client_name` und der vollständigen Request-URL; auf `DEBUG` zusätzlich u. a. die maskierte E-Mail-Adresse und der Wert des `zeta_route`-Cookies. Das HTTP-Logging (`HEADERS`, `BODY`, `ALL`) protokolliert `Authorization`- und `DPoP`-Header sowie Request- und Response-Bodies; es gibt diese erst ab SDK-Log-Level `INFO` aus |
| Zweck                    | Fehlersuche                                                                                                                                                                                                                                                                                                                                                                                |
| Art und Betroffene       | Je nach Log-Level personenbezogen                                                                                                                                                                                                                                                                                                                                                          |
| Speicherung und Löschung | Übergabe an den `ZetaLogger` der Anwendung bzw. an die Standardausgabe; beim Löschen des Cookies schreibt das SDK zusätzlich unabhängig vom Log-Level eine Zeile mit dem Speicherschlüssel (Fachdienst-Host und Scopes) auf die Standardausgabe. Speicherung und Löschung verantwortet die Anwendung. Im Produktivbetrieb ist HTTP-Logging zu deaktivieren (siehe [Sichere Konfiguration des ZETA SDK](../SichereKonfigurationdesZETASDK.md#2-logging))                                                                                                              |
| Weitergabe               | Keine durch das SDK                                                                                                                                                                                                                                                                                                                                                                        |

## Index der Informationsobjekte

Alle Informationsobjekte von ZETA-Guard und ZETA-Client in alphabetischer Reihenfolge, mit dem Abschnitt, in dem sie beschrieben sind.

| Informationsobjekt | Abschnitt |
|---|---|
| Access Token | [G-8](#g-8-tokens-und-nachweise), [C-7](#c-7-tokens) |
| Attestation Keys | [C-2](#c-2-client-instance-key-und-dpop-key), [C-3](#c-3-client-registrierung-und-attestierungszustand) |
| Attestierungsdaten / Client Statement | [G-4](#g-4-client-registrierungsdaten), [C-4](#c-4-posture-daten-geräte--und-plattformdaten) |
| Auth Server TLS-Schlüssel PrK.AuthS.TLS | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Auth Server Token-Signaturschlüssel PrK.AuthS.Sig | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Client Assertion JWT | [G-8](#g-8-tokens-und-nachweise), [G-10](#g-10-nonces-und-replay-schutz) |
| Client Attributes (OAuth2-Client-Registrierung) | [G-4](#g-4-client-registrierungsdaten) |
| Client Instance Key Private PrK.Client.Sig | [C-2](#c-2-client-instance-key-und-dpop-key) |
| Client Instance Key Public PuK.Client.Sig | [G-4](#g-4-client-registrierungsdaten), [C-2](#c-2-client-instance-key-und-dpop-key) |
| Client-Konfigurationsdaten pro Guard | [C-3](#c-3-client-registrierung-und-attestierungszustand) |
| Client-Registrierungsdaten | [G-4](#g-4-client-registrierungsdaten) |
| Client-Storage und SDK-Cache | [ZETA-Client](#zeta-client) |
| Component Configurations (Protocol-Mapper / Auth-Flows) | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Database Schema Extensions | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Daten-/Provisioning-Images | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| DB-Verschlüsselungsschlüssel SymK.DB.Enc (KEK_DB) | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| DPoP Key Private Prk.DPoP.Sig | [C-2](#c-2-client-instance-key-und-dpop-key) |
| DPoP Key Public PuK.DPoP.Sig | [C-2](#c-2-client-instance-key-und-dpop-key), [G-8](#g-8-tokens-und-nachweise) |
| DPoP Proof | [G-8](#g-8-tokens-und-nachweise), [G-10](#g-10-nonces-und-replay-schutz) |
| E-Mail (Offband-Kontaktinformation) | [G-3](#g-3-e-mail-offband-kontaktinformation-und-one-time-passwort), [C-6](#c-6-nutzeridentitätsdaten-aus-id_token-und-e-mail-offband-kontaktinformation) |
| Egress-Allow-List / Network Policy-Daten | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Entity Listener Hash-Chain-Daten | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Entity-Listener Integrity Key – HMAC | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Fachdienst-Request | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Fachdienst-Response | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Federation Entity Statements | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Fehlerdetails / JSON-Fehlerobjekte | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Gematik-OIDC-Access-Token | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Geschützte Datenfelder (Encrypted DB Fields) | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Guard-Konfiguration | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| HSM-Protected Keychain (AES/HMAC) | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| HSM-Proxy-Key-ID und Zugriffscredentials | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| HSM-Proxy-Request und Response-Daten | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| HTTP-Kontextdaten | [G-6](#g-6-client-ip-adresse-http-kontextdaten), [G-15](#g-15-container--und-access-logs), [G-16](#g-16-telemetriedaten-und-logs-an-die-gematik) |
| Ingress TLS-Schlüssel PrK.Ingress.TLS | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| JWKS des Authorization Servers | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Keycloak Realm-Settings / Konfiguration | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Kubernetes Secrets | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Kubernetes-/ZETA-Guard-IDP-Schlüssel | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| KVNR | [G-2](#g-2-nutzeridentitätsdaten-aus-id_token-kvnr) |
| Notification Events | [G-18](#g-18-daten-des-notification-service) |
| Notification Payload | [G-18](#g-18-daten-des-notification-service), [C-10](#c-10-notification-konfiguration-und-push-schlüsselmaterial) |
| Notification-Konfiguration | [G-18](#g-18-daten-des-notification-service), [C-10](#c-10-notification-konfiguration-und-push-schlüsselmaterial) |
| Notification-Service-Data Encryption Key (DEK) | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards), [G-18](#g-18-daten-des-notification-service) |
| Nutzeridentitätsdaten aus id_token | [G-2](#g-2-nutzeridentitätsdaten-aus-id_token-kvnr) |
| Nutzeridentitätsdaten aus SM(C)-B | [G-1](#g-1-nutzeridentitätsdaten-aus-smc-b) |
| OAuth Protected Resource Metadata und Well-known | [C-1](#c-1-oauth-protected-resource-metadata-und-well-known-discovery-daten) |
| One-Time-Passwort, Verifikationscode | [G-3](#g-3-e-mail-offband-kontaktinformation-und-one-time-passwort), [C-6](#c-6-nutzeridentitätsdaten-aus-id_token-und-e-mail-offband-kontaktinformation) |
| OPA Bundle | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| OPA Bundle Signaturen | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| OPA Policies | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| PEP ASL Session Key SymK.PEP.ASL | [G-12](#g-12-pep-asl-session-key-asl-sitzungen), [C-8](#c-8-asl-session-key-und-sticky-session-cookie) |
| PEP ASL-Schlüsselpaar PrK/PuK.PEP.ASL | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards), [G-12](#g-12-pep-asl-session-key-asl-sitzungen) |
| PEP Signaturschlüssel PrK.PEP.Sig | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| PEP TLS-Schlüssel PrK.PEP.TLS | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Personenbezogene Gesundheitsdaten | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| PIP-Daten | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Policy Decision Input | [G-5](#g-5-policy-decision-input-gespeicherte-client--und-sitzungsdaten), [G-16](#g-16-telemetriedaten-und-logs-an-die-gematik) |
| Policy Decision Output | [G-5](#g-5-policy-decision-input-gespeicherte-client--und-sitzungsdaten) |
| PoPP JWKS | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| PoPP Token | [G-8](#g-8-tokens-und-nachweise) |
| Posture-Daten | [C-4](#c-4-posture-daten-geräte--und-plattformdaten) |
| Provisioning-Daten | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Pseudonymisierte Nutzerreferenzen im Notification Service | [G-18](#g-18-daten-des-notification-service) |
| Pseudonymisierungs-HMAC-Schlüssel | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards), [G-18](#g-18-daten-des-notification-service) |
| Push-Schlüsselmaterial | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards), [G-18](#g-18-daten-des-notification-service), [C-10](#c-10-notification-konfiguration-und-push-schlüsselmaterial) |
| Refresh Token | [G-8](#g-8-tokens-und-nachweise), [C-7](#c-7-tokens) |
| Revoked Token List | [G-11](#g-11-revoked-token-list-sperrliste), [G-8](#g-8-tokens-und-nachweise) |
| Security KPIs | [G-14](#g-14-security-events-und-angriffserkennung), [G-16](#g-16-telemetriedaten-und-logs-an-die-gematik) |
| Service-Mesh-mTLS-Identitäten | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| Session-Daten | [G-7](#g-7-session-daten-und-session-metadaten) |
| Session-Metadaten (Keycloak Session State) | [G-7](#g-7-session-daten-und-session-metadaten) |
| Signaturzertifikate für ZETA Images | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| SMC-B-Schlüssel | [C-5](#c-5-smc-b-zertifikat-und-smc-b-schlüssel) |
| SMC-B-Zertifikat | [G-1](#g-1-nutzeridentitätsdaten-aus-smc-b), [C-5](#c-5-smc-b-zertifikat-und-smc-b-schlüssel) |
| Subject Token SMC-B | [G-1](#g-1-nutzeridentitätsdaten-aus-smc-b), [G-8](#g-8-tokens-und-nachweise), [C-5](#c-5-smc-b-zertifikat-und-smc-b-schlüssel) |
| Telemetriedaten und Logs | [G-14](#g-14-security-events-und-angriffserkennung), [G-15](#g-15-container--und-access-logs), [G-16](#g-16-telemetriedaten-und-logs-an-die-gematik) |
| TI Root CA / TSL / Komponenten-PKI-Zertifikate | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| TLS - Private Key - PrK.Ingress.TLS und/oder PrK.PEP.TLS | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| TLS-Zertifikat - C.Ingress.TLS und/oder C.PEP.TLS | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| TOFU-/Client-Management-Zustandsdaten | [G-4](#g-4-client-registrierungsdaten) |
| TOFU-Vertrauensdaten: F1 verifizierte E-Mail Adresse | [G-3](#g-3-e-mail-offband-kontaktinformation-und-one-time-passwort) |
| Workload-Identity-Subject-Token | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| ZETA OCI Images | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| zeta-client-data Header | [G-9](#g-9-vom-pep-weitergegebene-daten) |
| ZETA-Guard Plugin-Code (Keycloak-Adapter) | [G-19](#g-19-technische-informationsobjekte-des-zeta-guards) |
| zeta-popp-token-content Header | [G-9](#g-9-vom-pep-weitergegebene-daten) |
| zeta-user-info Header | [G-9](#g-9-vom-pep-weitergegebene-daten) |
