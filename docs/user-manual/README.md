<img align="right" width="250" height="47" src="assets/images/Gematik_Logo_Flag.png"/> <br/>

# ZETA Produkthandbuch

## Einführung und Übersicht

Der ZETA-Guard und der ZETA-Client bzw. das ZETA-SDK sind essenzielle
Bestandteile der Telematikinfrastruktur 2.0. Sie schützen die fachlichen
Ressourcen gegen unautorisierte Zugriffe.

Dieses Produkthandbuch beschreibt die einzelnen Komponenten und zeigt, wie Sie
sie integrieren, betreiben und fachlich nutzen.

### Dokumenteninformation

| Version | Stand    | Zusammenfassung der Änderungen                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
|---------|----------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 0.2.x   | 29.12.25 | Einarbeitung Kommentare                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 0.3.0   | 11.02.26 | Update auf ZETA release 0.3.0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 0.3.1   | 20.02.26 | Update auf ZETA release 0.3.1 Dokumentation zum Service Mesh                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 0.4.0   | 19.03.26 | Update auf ZETA release 0.4.0 OpenShift-Kompatibilität, Observability-Backends, ASL-Schlüssel, Ressourcenverwaltung, horizontale Skalierung, Helm 4-Quickstart, CloudNativePG-Datenbankdokumentation                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| 0.4.2   | 24.03.26 | Update auf ZETA release 0.4.2 C++ native client with cross-platform Makefile, extended HTTP CRUD and WebSocket STOMP API                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 0.5.0   | 02.04.26 | Update auf ZETA release 0.5.0 OpenShift-Ingress-to-Route (ersetzt OpenShift-Route), Terraform mit optionalem K8s-Backend, No-Travel-Option des PEP, ASL- und Telemetrie-TLS-Konfiguration aktualisiert                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 1.0.0   | 04.05.26 | Update auf ZETA release 1.0.0 Sicherheitsleistungen Guard-Betreiber, Client-Hersteller, Egress-NetworkPolicies, Client Build-Beschreibungen                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 1.0.1   | 13.05.26 | Überschrift für Releases 1.0.0 und 1.0.1 in Release Notes ergänzt.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 1.2.0   | 11.06.26 | Update auf ZETA release 1.2.0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 1.2.1   | 22.06.26 | Ergänzung eines Sicherheitshinweises und kleiner Umformulierungen                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 1.3.0   | 28.08.26 | Provisioning-Registry (CA aus Secret/ConfigMap, Zugangsdaten, `extraEnv`/`extraVolumes`); cert-manager-`issuer` für Ingress-TLS; Well-Known-Endpunkte dokumentiert; konfigurierbarer DNS-Egress-Peer (OpenShift); OPA: privates Bundle mit eigener CA, Bundle-Healthcheck, `rolloutRestart`; Truststore-Reload im laufenden Betrieb; `telemetryGatewayHost`; mTLS zum Resource Server ohne Service Mesh; SMC-B-OCSP-Timeouts und `ocspFailClosed`; Telemetrie: Filterung, Attribut-Referenz, TI-SIEM; Troubleshooting-Anleitung; separater Admin-Hostname und Admin-API-Absicherung; Terraform-Hinweise im Quickstart (Zeitpunkt, RBAC, lokaler Modus); `kubeVersion >=1.32`; Known Issues auf Top-Level; mobiler Client-Flow (GesundheitsID über SekIDP, E-Mail-Bindung; standardmäßig deaktiviert); Konfiguration für VAU-Betriebsszenarien (Verschlüsselung und Integritätsprüfung der Authserver-Datenbank); Konfiguration für externen Infinispan für Authserver; Notification Service (Vorschau: Funktionsweise, Konfigurations-Referenz, Versand aus dem Fachdienst, SDK-Notifications-Modul); dynamische Client-Registrierung und Client-Lebenszyklus dokumentiert; mobiler Client-Flow aus SDK-Sicht; Plattform-/Feature-Matrix des SDK |
| 1.3.1   | 28.08.26 | Korrektur der ReleaseNotes Version                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 1.3.2   | 16.09.26 | Update auf ZETA release 1.3.2: Update-/Migrationsanleitung inkl. Pflichtschritt beim Update von 1.3.0/1.3.1 (Liquibase-Migration `ZETA_USER_DATA`/`ZETA_CLIENT_DATA`); Notification Service `db.kind` und variantenspezifische Image-Tags; `opa.logDecisions` standardmäßig aus; keine sicherheitsbezogenen Signale mehr in den `dienst_hersteller`-Pipelines; Audience-Scope muss jetzt gesetzt werden, kein Default-Wert mehr; Terraform 1.11 oder neuer erforderlich; die Keycloak-Admin-Zugangsdaten landen nicht mehr im Terraform-State und werden über `TF_VAR_keycloak_username`/`TF_VAR_keycloak_password` bzw. `scripts/kc-admin-env.sh` bereitgestellt                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 1.3.3   | 21.09.26 | Hotfix-Release: Komponenten-Release-Notes um PEP Proxy 1.3.3 und Helm-Chart 1.3.3 ergänzt (Härtung der Ziel-URL-Validierung bei ASL-Subrequests); Handbuch sonst unverändert gegenüber 1.3.2                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 1.3.6   | 23.11.26 | Update auf den Stand Helm-Chart 1.3.6 (Authserver 1.3.4, PEP 1.3.5): `pepRevocationUrl`, `pepInternalUrl`/`pep_pdp_url` und `hostAliases`; Schema von `hsmProxyAddr` und `hsmProxyPlainTextAccepted`; `pep_jwks_max_lifetime`; ASL-Session-Cache und `403` bei unbekannter `cid`; konfigurierbares Entity Statement; gehärtete Client-Registrierung und Token-Ausstellung (nur Authorization Code Flow, TPM-Attestierung aus, nicht genutzte Keycloak-Features aus); `master`-Realm auf dem Haupthostnamen gesperrt; Datenbank-Failover des Authservers; `ocspFailClosed` standardmäßig `true`; Pflichtwert `opa.simulation.bundle.resource`; SMTP-TLS und -Authentisierung; opt-in Scope-Abgleich; Session-Limits des Realms; OCSP-Egress-Kategorien; neue Abschnitte „Besonderheiten beim Update auf Chart 1.3.6“                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 1.3.7   | 25.11.26 | Hotfix-Release: Komponenten-Release-Notes um Authserver 1.3.5, PEP Proxy 1.3.6 und Helm Chart 1.3.7 ergänzt (OpenJDK 21.0.13.1 im Authserver wegen CVE-2026-114938, Schutz gegen HTTP Request Smuggling im ASL-Relay des PEP, nginx 1.31.9 und NIC 5.8.0 mit nginx-ingress-Subchart 2.9.0, keychain-generator 2.0.4-1); Handbuch sonst unverändert gegenüber 1.3.6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 1.3.8   | 03.12.26 | Hotfix-Release: Helm 1.3.8, PEP 1.3.7, authserver 1.3.6 |
| 2.0.1   | 28.10.26 | Update auf ZETA release 2.0.1 (Komponenten 2.0.0, Helm-Chart 2.0.1): Release Notes der Komponenten; Besonderheiten beim Update auf 2.0.x; Client-Management über den PEP; Notification Service mit mTLS der RS-API, Sealing/HSM und verschlüsseltem Push; Federation Master über den Provisioning Processor; Speicherung der SekIDP-Nutzerdaten und `userinfo/email` mit mTLS; Sperre des `master`-Realms auf dem Haupthostnamen; einheitliche Security Contexts; SBOM-Referenz; Verhalten des Authservers bei Ausfall der PDP-Datenbank; SDK-Dokumentation auf ZETA-SDK 2.0.0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2.0.2   | 03.11.26 | Update auf ZETA release 2.0.2 (Helm-Chart 2.0.2, Authserver und Notification Service 2.0.1): Release Notes der Komponenten; Keychain, Keychain-Generator und Schlüsselrotation für das Sealing des Notification Service (entfernt: `hsm.kek.*`, `sealing.dekCacheSize`); Entity Statement mit `federation_entity` und festen `redirect_uris`; nicht genutzte Keycloak-Features deaktiviert; Härtung der CronJobs (OPA-Rollout-Restart, Token-Renewer); Sicherheitsanforderungen an Client-Hersteller überarbeitet; OID für `oid_zeta-guard` korrigiert                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 2.0.4   | 13.11.26 | Update auf ZETA release 2.0.4 (Helm-Chart 2.0.4, Authserver 2.0.2, PEP Proxy 2.0.1, Notification Service 2.0.2): Release Notes der Komponenten; Besonderheiten beim Update (Datenbank-Volume 32Gi, Token Exchange `400` statt `403`, Client-Registrierung ohne `PUT`/`DELETE`, Schema der HSM-Proxy-Adresse, unbekannte ASL-`cid` mit `403`); ASL-Session-Cache des PEP und `pep_jwks_max_lifetime`; E-Mail-Bindung und fremde Pusher im Notification Service; Telemetrie-Attribut `user.roles`; Sicherheitsbetrachtungen und sichere Konfiguration des SDK; Test der Apps mit BrowserStack; Istio-CNI nach Knoten-Neustart                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2.0.5   | 23.11.26 | Referenz Informationsobjekte (A_28459, A_28463); Security-Events und Angriffserkennungen ausschließlich über OTel; Schwärzung von Pfaden in der Telemetrie                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 2.0.6   | 25.11.26 | Hotfix-Release: Komponenten-Release-Notes um Authserver 2.0.3 und Helm Chart 2.0.5/2.0.6 ergänzt (Entity Statement immer mit dem HSM-Schlüssel signiert, wenn HSM-Token-Signing konfiguriert ist, ANFTI2-1107; OpenJDK 21.0.13.1 im Authserver wegen CVE-2026-114938; OPA-Bundle-Signaturprüfung bei leerer `keyId` nicht mehr übersprungen); Update-Hinweise zur Pflicht von `opa.bundle.verification.keyId` und zur HSM-Token-Signierung ohne Rückfall auf Software-Schlüssel; Verhalten bei HSM-Ausfall und Schlüssel des Entity Statements dokumentiert; Korrektur der Beispiel-OID `REQUIRED_ROLE_OID` im Demo-Client                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| 2.0.7   | 30.11.26 | Update auf ZETA release 2.0.7 (Helm-Chart 2.0.7, Authserver 2.0.4, PEP Proxy 2.0.2, Notification Service 2.0.3): Release Notes der Komponenten; Besonderheiten beim Update (Security-Events nur per OTLP, PEP-Image und Chart gemeinsam ausrollen, `zeta-error-origin` nur bei `401`/`403`, OCSP fail-closed, Request-Bodys bis 50m, `ecdsa-generated` bei HSM-Token-Signierung, Fehlercode `invalid_otp`, unbekannte Felder im Notification Service); `pepproxy.nginxConf.clientMaxBodySize` und Timeouts der HTTP-Clients des PEP (ANFTI2-1103, ANFTI2-1104); `pepproxy.extraEnv` und Standard von `RUST_TRACE`; Terraform-Variablen `sync_existing_client_scopes`; Keycloak-Standard-Events nicht mehr im Log |
| 2.0.8   | 16.12.26 | Update auf ZETA release 2.0.8 (Helm-Chart 2.0.8, Authserver 2.0.5, PEP Proxy 2.0.3): Release Notes der Komponenten; Besonderheiten beim Update (kein Update im Bestand: Keycloak-Datenbank, Datenbank des Notification Service und Terraform-State vor der Installation leeren bzw. löschen; Required Actions im Realm deaktiviert; SMTP-Passwort nicht mehr im Terraform-State); Informationsobjekte G-14: das Security-Event `zeta.attack_detected` des PEP erscheint nicht mehr als Span-Event in den Traces (A_28960, A_28964); eigene Audience für das reduzierte E-Mail-Binding-Token (`pepproxy.emailBindingResourceSuffix`, Terraform-Variable `email_binding_resource_suffix`); Shared Secret zwischen PEP und Authserver; `pepproxy.aslOcspSignerCert`; Token-Secrets ohne `data` (ANFTI2-1069) |

Detaillierte Informationen finden sich in den [Release Notes des Produkthandbuchs](ReleaseNotes.md).

## Inhaltsverzeichnis

- [Einführung und Übersicht](#einführung-und-übersicht)
- [Über dieses Dokument: Zielgruppe, Scope und verwendete Versionen](#über-dieses-dokument-zielgruppe-scope-und-verwendete-versionen)
- [Architektur-Übersicht](#architektur-übersicht)
- [Fachdienst-Hersteller](#fachdienst-hersteller-1)
- [Fachdienst-Betreiber](#fachdienst-betreiber-1)
- [Primärsystem-Hersteller](#primärsystem-hersteller-1)
- [Sicherheitsbetrachtung](#sicherheitsbetrachtungen)
- [Known Issues](#known-issues)
- [Index / Schnellzugriff](#index--schnellzugriff)
- [License](#license)

## Über dieses Dokument: Zielgruppe, Scope und verwendete Versionen

Dieses Dokument richtet sich an mehrere Zielgruppen:

### Fachdienst-Hersteller

Dieser Bereich richtet sich an Hersteller von Fachdiensten, die mit ZETA-Guard
betrieben werden müssen. Er beschreibt, wie Sie den ZETA-Guard in einen
Fachdienst integrieren, und geht besonders auf Test-Setups ein: Mit ihnen prüfen
Sie den Fachdienst über die gesamte Kette vom Client über ZETA-SDK und
ZETA-Guard hinweg und damit auch das Zusammenspiel von Fachdienst und
ZETA-Guard.

### Fachdienst-Betreiber

Dieser Bereich richtet sich an Betreiber von Fachdiensten, die den ZETA-Guard
integrieren. Er stellt verschiedene Produktionssetups vor und zeigt, wie Sie
ZETA-Guard konfigurieren und betreiben.

### Primärsystem-Hersteller

Dieser Bereich richtet sich an Hersteller von Primärsystemen (also
Praxisverwaltungssystemen, Krankenhausinformationssystemen oder
Apothekenmanagementsystemen), die einen ZETA-Client integrieren müssen, um mit
ZETA auf die TI-2.0-Dienste zuzugreifen. Er beschreibt vor allem, wie Sie das
ZETA-SDK in einen bestehenden Fachdienst-Client integrieren und wie Sie
Testsetups aufsetzen und nutzen.

## Architektur-Übersicht

Die ZETA-Komponenten sitzen zwischen den fachlichen Clients und den
Fachdiensten. Sie ermöglichen den sicheren Zugriff auf geschützte Ressourcen
über ein ungeschütztes Netzwerk (Internet).

![High Level Architekturübersicht](assets/images/ZETA-AOD-High-Level.png)

Die ZETA-Komponenten fügen sich dabei möglichst transparent zwischen Client und
Fachdienst ein und stellen zugleich die nötigen Sicherheitsniveaus für die
Kommunikation mit geschützten Ressourcen bereit.

Das folgende Diagramm zeigt die interne ZETA-Architekturübersicht mit einem
Fokus auf die zu betreibenden Komponenten.

![ZETA-Architekturübersicht](assets/images/ZETA-Architektur_gemSpec_ZETA_V1.3.0_CC.svg)

Die folgenden Bereiche behandeln die Besonderheiten für die oben genannten
Zielgruppen.

## Fachdienst-Hersteller

Fachdienst-Hersteller stellen die Software her, die zur Bereitstellung und
zum Betrieb eines Fachdienstes nötig ist. Dies können zum Beispiel Hersteller
von VSDM-2.0-Diensten oder des PoPP-Dienstes sein. In späteren Ausbaustufen der
TI 2.0 können weitere Fachdienste hinzukommen.

Informationen spezifisch für Fachdienst-Hersteller finden sich in
[Readme für Fachdienst-Hersteller](ReadMeFachdienstHersteller.md).

## Fachdienst-Betreiber

Fachdienst-Betreiber nutzen die Software der Fachdienst-Hersteller, ebenso
wie die verpflichtend zu nutzenden ZETA-Guard-Komponenten, um einen fachlichen
Dienst bereitzustellen.

Informationen spezifisch für Fachdienst-Betreiber finden sich in
[Readme für Fachdienst-Betreiber](ReadMeFachdienstBetreiber.md).

## Primärsystem-Hersteller

Primärsystem-Hersteller binden das ZETA-SDK in ihre Primärsystemanwendungen
ein, um Dienste der TI 2.0 aufzurufen.

Informationen spezifisch für Primärsystem-Hersteller finden sich in
[Readme für Primärsystem-Hersteller](ReadMePrimaersystemHersteller.md).

## Hersteller Mobiler Anwendungen

App-Hersteller binden das ZETA-SDK in ihre Apps
ein, um Dienste der TI 2.0 aufzurufen.

Informationen spezifisch für App-Hersteller finden sich in
[Readme für App-Hersteller](ReadMeMobileClientHersteller.md).

## Sicherheitsbetrachtungen

Die ZETA Komponenten müssen in Anwendungen und Dienste der verschiedenen Hersteller eingebunden werden,
sie stehen nicht frei im Raum. Daher müssen die Hersteller und Anbieter bei der Integration
entsprechende Sicherheitsanforderungen erfüllen. Diese sind hier - zusätzlich zu den Verlinkungen
in den Zielgruppenspezifischen Kapitel - noch einmal aufgeführt:

### Sicherheitsanforderungen

Die gematik- und BSI-Anforderungen, und in Folge die OWASP-Anforderungen, die bei der Nutzung der
ZETA-Komponenten zu erfüllen sind, sind zum Teil nur durch die Hersteller und Anbieter umsetzbar,
und müssen dort - ggf. - auch über Gutachten oder EvTs nachgewiesen werden.

Die folgenden Anforderungen sind durch die Hersteller bzw. Anbieter umzusetzen:

- [Sicherheitsanforderungen an ZETA-Guard Betreiber](SicherheitsanforderungenZETAGuardBetreiber.md)
- [Sicherheitsanforderungen an Client Hersteller](SicherheitsanforderungenClientHersteller.md)

### Informationsobjekte

Die von ZETA Guard und ZETA Client verwalteten Informationsobjekte sind
auf [dieser Seite](Referenzen/Informationsobjekte.md) dokumentiert.

###  Sichere Konfigurationen

Für die praktische Umsetzung müssen die ZETA Komponenten auf eine sichere Weise konfiguriert werden.
Hier werden Konfigurationshinweise zum SDK und dem ZETA Guard aufgezeigt:

- [Sichere Konfiguration des SDK](SichereKonfigurationdesZETASDK.md)
- Hinweise zur sicheren Konfiguration des ZETA Guard sind den Referenzen für die Konfiguration der einzelnen Komponenten des ZETA Guard zu entnehmen.

### Wartungs- und Updateinformationen

Wartungs- und Featurereleases werden in Abstimmung mit der gematik veröffentlicht.
Dies betrifft auch Hotfix-Releases, die kurzfristige Sicherheitsthemen beheben.
Die Kommunikation findet über die gematik-Prozesse und -Kommunikationskanäle statt.

Der aktuelle Stand ist im [Confluence der gematik](https://wiki.gematik.de/spaces/RUAAS/pages/708027719/TI+2.0+VSDM+2.0+ZETA+und+PoPP) dokumentiert.

## Known Issues

Dieses Kapitel beschreibt übergreifende Known Issues und Won't-Fix-Einträge.

- Das SDK geht nicht korrekt mit Pfad-Anteilen in der URL des AS-Well-Known um.
  Daher werden die Authserver-URLs ohne Pfad definiert. (WONTFIX)

## Index / Schnellzugriff

Dieses Produkthandbuch enthält zum einen Anleitungen unter
[Anleitungen](Anleitungen/), zum anderen Referenzen unter
[Referenzen](Referenzen/), die die einzelnen Komponenten von ZETA-Guard,
ZETA-SDK und ZETA-Testclient im Detail erklären. Die Referenzen wandern
möglicherweise künftig in die Repositories der jeweiligen Subkomponenten.

Als Einstieg eignen sich folgende Dokumente besonders gut:

* Für ein testweises Installieren eines ZETA-Guard:
  [ZETA-Guard-Quickstart für lokales Deployment](Anleitungen/ZETA_Guard_Quickstart.md)
* Für das Einrichten des ZETA-Demo-Clients:
  [Wie Sie den ZETA-Demo-Client ausführen](Anleitungen/Wie_Sie_den_ZETA_Demo_client_ausführen.md)
* Für das Integrieren des ZETA-Client-SDK:
  [Wie Sie das ZETA-SDK integrieren](Anleitungen/Wie_Sie_das_ZETA_SDK_integrieren.md)
* Für das Bauen des ZETA-Testdrivers (ein ZETA-Client, der als Proxy dient):
  [Wie Sie den Testdriver bauen](Anleitungen/Wie_Sie_den_Testdriver_bauen.md)
* Für das Ausführen des ZETA-Testdrivers:
  [Wie Sie den Testdriver nutzen](Anleitungen/Wie_Sie_den_Testdriver_nutzen.md)
* Für das Testen der ZETA-Client-Apps (Android/iOS) auf echten Geräten in BrowserStack:
  [Wie Sie die ZETA-Apps mit BrowserStack testen](Anleitungen/Wie_Sie_die_ZETA_Apps_mit_BrowserStack_testen.md)
* Wie Sie einen Ende-zu-Ende-Integrationstest ausführen:
  [Wie Sie einen Ende-zu-Ende-Integrationstest ausführen](Anleitungen/Wie_Sie_einen_Ende_zu_Ende_Integrationstest_ausführen.md)
* Wie Sie den ZETA-Guard-Cluster lokal in einem `KIND`-Setup ausführen:
  [Wie Sie den Cluster lokal mit KIND aufsetzen](Anleitungen/Wie_Sie_den_Cluster_lokal_mit_KIND_aufsetzen.md)
* Konfigurationshinweise für den ZETA-Guard:
  [Konfigurationshinweise](Referenzen/Konfigurationshinweise.md)
* [Sicherheitsanforderungen an den Client-Hersteller](SicherheitsanforderungenClientHersteller.md)
* [Sichere_Konfiguration_des_ZETA_SDK](SichereKonfigurationdesZETASDK.md)

Für den produktiven Betrieb des ZETA-Guard empfehlen sich zusätzlich folgende
Dokumente:

* Leitszenarien des Deployments des ZETA-Guard für unterschiedliche Fachdienste:
  [Deploymentszenarien](Referenzen/Deploymentszenarien.md)
* Konfiguration des ZETA-Guard mit Details zu allen relevanten Komponenten:
  [Wie Sie ZETA-Guard in Kubernetes konfigurieren](Anleitungen/Wie_Sie_ZETA_Guard_in_Kubernetes_konfigurieren.md)
* [Wie Sie Telemetrie des Resource Servers an die gematik schicken](Anleitungen/Wie_Sie_Telemetrie_des_Resource_Servers_an_die_gematik_schicken.md)
* [Wie Sie ein Observability-Backend anschließen](Anleitungen/Wie_Sie_ein_Observability-Backend_an_ZETA-Guard_anschließen.md)
* [Troubleshooting & Debugging](Anleitungen/Troubleshooting_und_Debugging.md)
* [Sicherheitsanforderungen an den Betreiber des ZETA-Guard](SicherheitsanforderungenZETAGuardBetreiber.md)
* Verarbeitete Daten für Sicherheits- und Datenschutzkonzepte:
  [Informationsobjekte von ZETA-Guard und ZETA-Client](Referenzen/Informationsobjekte.md)

Für die Vorschau-Funktionen (mobile Clients und Push-Benachrichtigungen):

* Wie die dynamische Client-Registrierung am ZETA-Guard abläuft:
  [Wie die dynamische Client-Registrierung funktioniert](Anleitungen/Wie_die_dynamische_Client-Registrierung_funktioniert.md)
* Wie Client-Registrierungen ablaufen, verdrängt oder widerrufen werden:
  [Wie der Client-Lebenszyklus verwaltet wird](Anleitungen/Wie_der_Client-Lebenszyklus_verwaltet_wird.md)
* Funktionsweise und Konfiguration des Notification Service:
  [Wie der Notification Service funktioniert](Anleitungen/Wie_der_Notification_Service_funktioniert.md) und
  [Konfiguration des Notification Service](Referenzen/Konfiguration_des_Notification_Service.md)
* Versand von Benachrichtigungen aus dem eigenen Fachdienst:
  [Wie Sie Benachrichtigungen aus dem Fachdienst versenden](Anleitungen/Wie_Sie_Benachrichtigungen_aus_dem_Fachdienst_versenden.md)
* SDK-Sicht auf mobilen Client-Flow und Notifications-Modul:
  [Wie Sie den mobilen Client-Flow mit dem ZETA-SDK umsetzen](Anleitungen/Wie_Sie_den_mobilen_Client-Flow_mit_dem_ZETA_SDK_umsetzen.md) und
  [Wie Sie das SDK-Notifications-Modul verwenden](Anleitungen/Wie_Sie_das_SDK_Notifications-Modul_verwenden.md)

## License

(C) EY Strategy and Transactions GmbH, 2025, licensed for gematik GmbH

Apache License, Version 2.0

See the [LICENSE](LICENSE) for the specific language governing permissions and limitations under the License

### Additional Notes and Disclaimer from gematik GmbH

1. Copyright notice: Each published work result is accompanied by an explicit statement of the license conditions for use. These are regularly typical conditions in connection with open source or free software. Programs described/provided/linked here are free software, unless otherwise stated.
2. Permission notice: Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
    1. The copyright notice (Item 1) and the permission notice (Item 2) shall be included in all copies or substantial portions of the Software.
    2. The software is provided "as is" without warranty of any kind, either express or implied, including, but not limited to, the warranties of fitness for a particular purpose, merchantability, and/or non-infringement. The authors or copyright holders shall not be liable in any manner whatsoever for any damages or other claims arising from, out of or in connection with the software or the use or other dealings with the software, whether in an action of contract, tort, or otherwise.
    3. We take open source license compliance very seriously. We are always striving to achieve compliance at all times and to improve our processes. If you find any issues or have any suggestions or comments, or if you see any other ways in which we can improve, please reach out to: ospo@gematik.de
3. Please note: Parts of this code may have been generated using AI-supported technology. Please take this into account, especially when troubleshooting, for security analyses and possible adjustments.

