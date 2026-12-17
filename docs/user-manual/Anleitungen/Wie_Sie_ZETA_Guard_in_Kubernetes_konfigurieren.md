# Wie Sie ZETA-Guard in einem Kubernetes-Cluster installieren und konfigurieren

---

Status: In Arbeit

Zielgruppe: Systemadministratoren der Anbieter

_Inhalt: Beschreibung der erforderlichen Hardware und Software, mögliche
Betriebssysteme und -Versionen, vorausgesetzte Software-Umgebung wie etwa
Standardbibliotheken und Laufzeitsysteme. Erläuterung der Prozeduren zur
Installation, außerdem zur Pflege (Updates) und De-Installation, bei kleinen
Produkten eine Readme-Datei. Zielgruppe sind Administratoren beim Anwender, die
die Software nicht zwangsläufig unmittelbar selbst nutzen müssen._

---

## Inhaltsverzeichnis

- [Überblick](#überblick)
- [Voraussetzungen](#voraussetzungen)
- [Überblick über die Konfiguration des ZETA-Guard](#überblick-über-die-konfiguration-des-zeta-guard)
  - [Empfehlungen für das Konfigurationsmanagement](#empfehlungen-für-das-konfigurationsmanagement)
- [Vorgehen bei der Installation](#vorgehen-bei-der-installation)
- [Übersicht zu den wichtigsten Konfigurationsparametern der einzelnen Komponenten](#übersicht-zu-den-wichtigsten-konfigurationsparametern-der-einzelnen-komponenten)
  - [1. Ingress-Controller und Ingress konfigurieren](#1-ingress-controller-und-ingress-konfigurieren)
  - [2. Egress konfigurieren](#2-egress-konfigurieren)
  - [3. Management Service (ArgoCD) installieren und konfigurieren](#3-management-service-argocd-installieren-und-konfigurieren)
  - [4. Telemetriedaten-Service (OpenTelemetry Collector) konfigurieren](#4-telemetriedaten-service-opentelemetry-collector-konfigurieren)
  - [5. Notification Service konfigurieren](#5-notification-service-konfigurieren)
  - [6. Policy Decision Point konfigurieren](#6-policy-decision-point-konfigurieren)
    - [6.1 PDP-Datenbank (PostgreSQL) installieren und konfigurieren](#61-pdp-datenbank-postgresql-installieren-und-konfigurieren)
    - [6.2 Policy Engine (OPA) konfigurieren](#62-policy-engine-opa-konfigurieren)
    - [6.3 Authorization Server (Keycloak) konfigurieren](#63-authorization-server-keycloak-konfigurieren)
    - [6.4 Provisioning Processor (Image-Vertrauenskette) konfigurieren](#64-provisioning-processor-image-vertrauenskette-konfigurieren)
  - [7. Policy Enforcement Point (nginx) konfigurieren](#7-policy-enforcement-point-nginx-konfigurieren)
  - [8. Service Mesh konfigurieren](#8-service-mesh-konfigurieren)
  - [9. mTLS zum Resource Server ohne Service Mesh](#9-mtls-zum-resource-server-ohne-service-mesh)
  - [10. Besonderheiten VAU und Keycloak-Datenbank](#10-besonderheiten-vau-und-keycloak-datenbank)
  - [11. Externer Infinispan für horizontale Skalierung des Authservers](#11-externer-infinispan-für-horizontale-skalierung-des-authservers)
- [Querschnittliche Konzepte](#querschnittliche-konzepte)

## Überblick

![Abbildung Zero Trust-Architektur der TI 2.0](../assets/images/deployment_szenarien/ZETA-Guard-Logisches-Deployment.png)

## Voraussetzungen

* ein Kubernetes-Cluster
    * mindestens in Version 1.32 (entspr. OpenShift 4.19 oder neuer)
    * mit Helm in Major Version 4
    * mit den folgenden Operatoren in den empfohlenen Versionen:
      * PostgreSQL-Operator: 1.28.x
      * Istio Revision: 1.28.x
      * Istio-CNI: 1.28.x
      * cert-manager: 1.20.x
    * in dem sich _Resource Server_ und _Application Authorization Backend_
      befinden
    * mit einem Ingress-Controller
    * mit Zugang zu einer anbietereigenen Container Registry
        * für den Testbetrieb kann in Absprache mit der gematik direkt die
          Container Registry der gematik verwendet werden
    * Persistent Volumes müssen verfügbar sein — im Standard mit AccessMode
      `ReadWriteOnce`; bietet Ihr Speichersystem nur `ReadWriteMany`, stellen Sie
      den PVC des Telemetry-Gateways über
      `telemetryGatewaySendingQueuePVCAccessModes` darauf um (siehe
      [4. Telemetriedaten-Service konfigurieren](#4-telemetriedaten-service-opentelemetry-collector-konfigurieren))
    * Netzwerkzugang zu diversen externen Diensten
      (siehe [Egress konfigurieren](#2-egress-konfigurieren))
    * eine geeignete Imagesignaturprüfung z. B. via Kyverno (signierte Images
      kommen in späterem Meilenstein)
    * mit Gateway API CRDs
* eine lokale, cachende OCI-Registry
* alle Dienste aus der Liste
  der [Abhängigkeiten unten](#abhängigkeiten--erforderliche-konfiguration)
* einen [OpenTelemetry-Collector](https://opentelemetry.io/docs/collector/)

Optionale Voraussetzungen:

* Falls Sie den mitgelieferten Ingress-Controller nicht verwenden: ein
  geeigneter Ingress-Controller
* Falls das ZETA eigene Service Mesh nicht verwendet wird: eine alternative
  Lösung die TLS Kommunikation der ZETA-Komponenten untereinander sicherstellt

## Überblick über die Konfiguration des ZETA-Guard

Zentraler Dreh- und Angelpunkt von Konfiguration und Installation des
ZETA-Guard ist das [ZETA-Guard-Helm-Chart][ZGchrtHelm]. Daneben stehen die
[PDP-Terraform-Templates][ZGchrtTf], die die Konfiguration des PDP abdecken und
das Helm-Chart insoweit ergänzen. Terraform läuft dabei wahlweise mit
Kubernetes-Backend (State im Cluster) oder im lokalen Modus (State auf der
Festplatte, ohne dass Terraform selbst Cluster-Zugang braucht).

Beide Konfigurationswerkzeuge gehören praktisch zum ZETA-Guard und werden
zusammen mit ihm gepflegt.

Nicht zu verwechseln mit den [PDP-Terraform-Templates][ZGchrtTf] sind die
optionalen [Terraform-Templates][ZGclusterTf] zum beispielhaften Aufsetzen eines
geeigneten Kubernetes-Clusters.

### Empfehlungen für das Konfigurationsmanagement

* Bauen Sie Ihr eigenes Helm-Chart, das das ZETA-Guard-Helm-Chart als
  Subchart nutzt. So können Sie Anpassungen an Ihre eigenen Bedürfnisse und
  Infrastruktur konsistent managen.
* Setzen Sie einen CD-Server in Verbindung mit einem Versionskontrollsystem für
  die Konfigurationsdateien ein (→ GitOps). Der ZETA-Guard beinhaltet zukünftig
  ArgoCD als optionale Komponente.

## Vorgehen bei der Installation

Letztlich besteht die Installation aus den zwei Schritten `helm upgrade --install`
und `terraform apply`, wie im [Quickstart](ZETA_Guard_Quickstart.md)
beschrieben.
Damit sind dann alle Komponenten des ZETA-Guard installiert.

Im Folgenden soll auf die Konfiguration der einzelnen Komponenten etwas mehr
im Detail eingegangen werden. Ergänzend dazu gibt es die
[Referenzdokumente](../Referenzen/Referenz_des_Helm_Charts.md).

## Übersicht zu den wichtigsten Konfigurationsparametern der einzelnen Komponenten

### 1. Ingress-Controller und Ingress konfigurieren

In dem Cluster muss ein [Ingress-Controller][K8s Ingress Controllers]
installiert sein und erlaubter [Ingress][K8s Ingress] definiert werden.
Das ZETA-Guard-Helm-Chart beinhaltet einen optionalen
Ingress-Controller ([F5 nginx-ingress](https://docs.nginx.com/nginx-ingress-controller/),
im Folgenden NIC). Drei Values steuern das unabhängig voneinander:

* `nginx-ingress.enabled` — installiert den mitgelieferten NIC.
* `nginxIngressEnabled` — rendert die F5-spezifischen Annotationen an den
  Ingress-Ressourcen. Der Value installiert **nichts**; für einen fremden
  Ingress-Controller ist er auf `false` zu setzen.
* `ingressEnabled` — erzeugt die Ingress-Ressourcen des Charts überhaupt.

Wird ein fremder Ingress-Controller eingesetzt, sind einige der am
mitgelieferten NIC konfigurierten Funktionen dort nachzubilden. Welche das sind
und welche Einstellungen ersatzlos entfallen können, beschreibt
[Wie Sie einen eigenen Ingress-Controller verwenden](Wie_Sie_einen_eigenen_Ingress_Controller_verwenden.md).

Der eingesetzte Ingress-Controller muss die Kubernetes-APIs
für [Ingresses](https://kubernetes.io/docs/concepts/services-networking/ingress/)
und [Gateways](https://kubernetes.io/docs/concepts/services-networking/gateway/)
unterstützen.

Die Verwaltung der TLS-Zertifikate obliegt dem Anbieter und erfolgt in der Regel
über Kubernetes-Secrets oder eine HSM-Anbindung.

Bei Verwendung von mehreren ZETA-Guards in unterschiedlichen Namespaces ist es
möglich, über Ingress-Classes die Ingress-Controller der jeweiligen
Installationen voneinander zu isolieren. In jedem Namespace müssen die Values
`ingressClassName` und `nginx-ingress.controller.ingressClass.name` auf
denselben, Cluster-weit einzigartigen Namen gesetzt werden. Bei mehreren
Namespace-spezifischen Ingress-Controllern sollte jeder Ingress-Class-Name den
Namespace-Namen enthalten.

Für OpenShift-Umgebungen wird der OpenShift-Ingress-to-Route-Controller
unterstützt. Dabei wird `openshiftIngress.enabled` auf `true` gesetzt, womit
die Ingress-Ressourcen automatisch um TLS-Blöcke ergänzt werden. OpenShift
erzeugt daraus edge-terminated Routes mit TLS-Redirect.
Weitere Details finden sich unter
[OpenShift-Kompatibilität](ZETA_OpenShift_Kompatibilität.md).

#### Client-seitige Forwarding-Header verwerfen

Der Authorization Server ermittelt die IP-Adresse des Clients aus den Headern
`Forwarded` (RFC 7239), `X-Forwarded-For` und `X-Real-IP` — in dieser
Reihenfolge — und erst danach aus der TCP-Quelladresse der Verbindung. Diese
Adresse wird als `ip_address`-Claim in das Access-Token geschrieben; der PEP
vergleicht sie bei aktivierter No-Travel-Prüfung
(`pepproxy.nginxConf.noTravel`) mit der Adresse jeder einzelnen Anfrage.

Der mitgelieferte Ingress-Controller verwirft diese Header deshalb an der
Außengrenze, sodass ausschließlich er selbst die Client-Adresse bestimmt.
Nötig ist das, weil er `X-Forwarded-For` mit `$proxy_add_x_forwarded_for`
bildet — also an einen vom Client mitgeschickten Wert *anhängt* — und
`Forwarded` überhaupt nicht setzt. Ohne das Verwerfen der eingehenden Header
wären beide Werte vom Client kontrollierbar.

**Wird ein anderer Ingress-Controller eingesetzt
(`nginxIngressEnabled: false`), muss der Betreiber dieses Verwerfen selbst
sicherstellen** — am Ingress-Controller oder am davorliegenden Load Balancer,
in jedem Fall an der Außengrenze der Installation. Andernfalls kann ein Client
seine IP-Adresse frei wählen und damit die No-Travel-Prüfung sowie ein
IP-basiertes Rate Limit (siehe nächster Abschnitt) umgehen; zusätzlich sind
die Client-IP-Adressen in Access-Logs und SIEM-Meldungen dann nicht mehr
belastbar.

Zu verwerfen sind alle eingehenden Header, aus denen sich eine Client-Adresse
ableiten lässt:

* `Forwarded`, `X-Forwarded-For`, `X-Forwarded-Host`, `X-Forwarded-Port`,
  `X-Forwarded-Proto`, `X-Forwarded-Scheme`, `X-Forwarded-Server`,
  `X-Forwarded-Ssl`, `X-Original-Forwarded-For`
* `X-Real-IP`, `Client-IP`, `X-Client-IP`, `X-Cluster-Client-IP`,
  `True-Client-IP`
* CDN- und Cloud-spezifische Varianten wie `CF-Connecting-IP`,
  `CF-Connecting-IPv6`, `CF-Pseudo-IPv4`, `Fastly-Client-IP`,
  `Fly-Client-IP`, `X-Azure-ClientIP`, `X-Azure-SocketIP`, `X-ProxyUser-Ip`
* `X-Envoy-External-Address` und `X-Envoy-Internal`, falls Verkehr über einen
  Service-Mesh-Sidecar an den Ingress gelangen kann
* `Via` — keine Adresse, aber ebenso wenig vertrauenswürdig

Die Referenzimplementierung dieser Liste steht im Helm-Value
`nginx-ingress.controller.config.entries.http-snippets` (Direktive
`more_clear_input_headers` des Moduls
[headers-more](https://github.com/openresty/headers-more-nginx-module)).

> **Vorgelagerter vertrauenswürdiger Proxy:** Steht vor dem Ingress ein
> Reverse Proxy oder Load Balancer, dessen Forwarding-Header übernommen werden
> sollen, verschiebt sich die Außengrenze dorthin — das Verwerfen der
> eingehenden Header muss dann an *diesem* Proxy erfolgen. Am Ingress werden
> die betreffenden Header dann nicht verworfen, sondern kontrolliert
> ausgewertet (bei nginx über `set-real-ip-from` und `real-ip-header`, bei
> anderen Controllern über das jeweilige Äquivalent).

Damit die ermittelte Adresse tatsächlich die des Clients ist, darf die
Quelladresse außerdem nicht durch SNAT verloren gehen; der mitgelieferte
Ingress-Controller setzt dafür `service.externalTrafficPolicy: Local`.

#### Rate Limit einrichten

Am Ingress ist es möglich, ein Rate Limit einzurichten. Dazu müssen über den
Helm-Chart-Value `ingressMinionAnnotations` Annotationen an den Ingress
hinzugefügt werden. Die Semantik der Annotationen ist
[hier](https://docs.nginx.com/nginx-ingress-controller/configuration/ingress-resources/advanced-configuration-with-annotations/#rate-limiting)
beschrieben.

Beispielhaft könnte ein Limit von 20 Anfragen pro Sekunde über 10 Minuten,
gemessen anhand der Client-IP-Adresse, wie folgt aussehen:

```yaml
ingressMinionAnnotations:
    nginx.org/limit-req-rate: "20r/s"
    nginx.org/limit-req-key: "${binary_remote_addr}"
    nginx.org/limit-req-zone-size: "10m"
```

Dies ist stark anwendungsabhängig. Deshalb müssen die standardmäßig
konfigurierten Werte vermutlich auf die konkrete Installation angepasst werden.

### 2. Egress konfigurieren

Der ausgehende Netzwerkverkehr der ZETA-Guard-Pods kann über optionale
[Network-Policies][K8s Network Policies] von Kubernetes auf explizit
freigegebene Ziele eingeschränkt werden. Das ZETA-Guard-Helm-Chart stellt dafür
vorkonfigurierte Egress-NetworkPolicies für alle ZETA-Guard-Pods bereit.

Die Aktivierung und IP-Konfiguration ist beschrieben in:
[Wie Sie Egress-NetworkPolicies konfigurieren](Wie_Sie_Egress_NetworkPolicies_konfigurieren.md).

Bekannte, valide Egress-Ziele außerhalb des Clusters sind insbesondere:

* TI-Dienste
    * OCSP-Responder der TI-TSL (d. h. der Responder im Internet, nicht im
      TI-1.0-Netz)
    * TI-Monitoring (gematik-Telemetriedaten-Empfänger, OTLP)
    * TI-SIEM
    * Federation Master
    * Federated IDP bzw. sektorale IDPs
* ZETA-spezifische TI-Dienste
    * ZETA-Artifact-Registry (OPA-Bundles, Container-Images)
    * ZETA-PIP und -Service
* anbietereigene Dienste
    * Anbieter-interne Artifact Registry
    * Dienstanbieter-Monitoring
    * Dienstanbieter-SIEM
* weitere Dienste
    * PoPP-Dienst
    * Clientsystem-Notification-Service(s) – Apple Push Notifications, Firebase
    * E-Mail-Confirmation-Code – Mailversand

### 3. Management Service (ArgoCD) installieren und konfigurieren

Der Management Service ist optional; das ZETA-Guard-Helm-Chart bringt ihn als
abwählbare Komponente mit. Über die Values schalten Sie ihn an oder aus
(`management_service.enabled: true`).

* _Kommt mit späterem Meilenstein_
* _Ggf. mit Zugang zur UI für Administratoren einrichten_

#### Verwandte Dokumentation

* [ArgoCD – Installation](https://argo-cd.readthedocs.io/en/stable/operator-manual/installation/)
* [ArgoCD – Declarative Setup](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/)
* [ArgoCD – Metrics](https://argo-cd.readthedocs.io/en/stable/operator-manual/metrics/)

### 4. Telemetriedaten-Service (OpenTelemetry Collector) konfigurieren

ZETA-Guard umfasst mehrere OpenTelemetry-Collectoren, die Logs, Metriken und
Traces aller ZETA-Guard-Komponenten empfangen bzw. einsammeln. Es gibt einen
zentralen Collector – das Telemetry-Gateway – das die gesammelte Telemetrie von
ZETA-Guard und Resource Server verarbeitet und an die Monitoring- und
SIEM-Dienste der TI weiterleitet.

Sie müssen die Verbindung vom Resource Server zum Telemetry-Gateway und die
Verbindung vom Telemetry-Gateway zu den Monitoring- und SIEM-Diensten der TI
herstellen. Optional können Sie das Telemetry-Gateway auch an ein eigenes
Observability-Backend anschließen, um Logs, Metriken und Traces einfach einsehen
zu können.

Setzen Sie dabei `global.clusterFQDN` auf den öffentlichen FQDN Ihres Dienstes:
Der Wert wird als `server.address`-Attribut auf alle an TI-SIEM und TI-SIM
exportierten Daten gestempelt und identifiziert Ihren Dienst gegenüber der
gematik. Der Chart-Standard ist der Platzhalter `"REPLACE ME"` — bleibt er
stehen, meldet sich Ihr Dienst mit dieser Platzhalter-Kennung.

Standardmäßig erreichen die ZETA-Guard-Komponenten das Telemetry-Gateway über
seinen Kurznamen (`<release>-telemetry-gateway`), der über den DNS-Search-Path des
Pods aufgelöst wird. In manchen Clustern lässt sich dieser Kurzname nicht auflösen
(das Cluster-DNS wendet den Search-Path nicht auf den Resolver des Exporters an, das
Gateway liegt in einem anderen Namespace, oder die Cluster-Domain ist nicht
`cluster.local`) – dann erreicht die Telemetrie das Gateway nicht. Setzen Sie in
diesem Fall den Helm-Wert `telemetryGatewayHost` auf den voll qualifizierten
Hostnamen des Telemetry-Gateways, z. B.
`zeta-guard-telemetry-gateway.<namespace>.svc.cluster.local`. Dieser eine Wert lenkt
alle Telemetrie-Ziele gemeinsam um (PEP-OTLP und -Syslog, OPA-OTLP,
Authserver-OTLP). Da es ein Helm-Wert ist, bleibt die Einstellung über Chart-Updates
hinweg erhalten – ein manuelles Anpassen der gerenderten Manifeste (ConfigMaps)
entfällt, was im Produktionsbetrieb ohnehin nicht zulässig ist. Es wird nur der
Hostname gesetzt; die Ports sind fest.

Der Wert ändert ausschließlich die **Adresse**, unter der das Telemetry-Gateway
erreicht wird, niemals das Ziel: Telemetrie muss immer an das Telemetry-Gateway
gehen, da dessen `redaction`-Prozessor sowie die Filter `filter/ti_sim` und
`filter/ti_siem` in seinen Pipelines liegen und nicht umgangen werden dürfen. Ein
eigenes Observability-Backend binden Sie über einen zusätzlichen Exporter
**innerhalb** des Telemetry-Gateways an (siehe unten verlinkte Anleitung), nicht
durch Umbiegen der sendenden Komponenten. Betreiben Sie das Telemetry-Gateway
außerhalb dieses Charts, müssen Sie den ausgehenden Netzwerkverkehr dorthin
zusätzlich freigeben: die Egress-NetworkPolicies von PEP, OPA, OPA-Simulation und
Authserver erlauben als Ziel nur einen `opentelemetry-collector`-Pod im selben
Namespace.

Das Telemetry-Gateway persistiert die Sending-Queues der beiden Exporter, die an
die gematik senden (`otlp_grpc/ti_siem` und `otlp_grpc/ti_sim`), in einem
PersistentVolumeClaim — angenommene Telemetrie übersteht damit einen
Pod-Neustart. Nur diese beiden tragen in der Chart-Voreinstellung
`sending_queue.storage: file_storage`; alle übrigen Exporter puffern
ausschließlich im Speicher. Drei Values steuern diesen PVC:

| Value                                         | Standard                              | Wirkung       |
|-----------------------------------------------|---------------------------------------|---------------|
| `telemetryGatewaySendingQueuePVCResources`    | `requests.storage: 5Gi`               | Größe des PVC |
| `telemetryGatewaySendingQueuePVCAccessModes`  | `[ReadWriteOnce]`                     | AccessModes   |
| `telemetryGatewaySendingQueuePVCStorageClass` | `""` (Feld entfällt → Default-Klasse) | StorageClass  |

`ReadWriteOnce` passt zum Single-Replica-Deployment auf Block-Storage. Bietet Ihr
Speichersystem nur ein Shared Filesystem an oder benötigen Sie aus anderen Gründen
`ReadWriteMany` (Azure Files, CephFS, NFS), setzen Sie beide Values gemeinsam — RWX
verlangt in der Regel auch eine passende StorageClass:

```yaml
telemetryGatewaySendingQueuePVCAccessModes:
    - ReadWriteMany
telemetryGatewaySendingQueuePVCStorageClass: ocs-storagecluster-cephfs
```

Ohne Angabe einer StorageClass verwendet der PVC die Default-StorageClass des
Clusters; kann diese von Ihren Nodes nicht angebunden werden oder bedient sie die
gewünschten AccessModes nicht, bleibt das Gateway dauerhaft in `ContainerCreating`
(`FailedAttachVolume`). Setzen Sie dann
`telemetryGatewaySendingQueuePVCStorageClass` auf eine kompatible StorageClass.
Beachten Sie, dass die PVC-Spezifikation unveränderlich ist: Ein bereits mit
falscher StorageClass oder falschem AccessMode angelegter PVC muss einmalig
gelöscht werden, bevor das nächste Upgrade ihn neu anlegt; dabei verwerfen Sie
die noch nicht exportierte Telemetrie in der Queue.

`ReadWriteMany` hebt außerdem die Einschränkung auf, die dem Rollout-Default des
Gateways (`telemetry-gateway.rollout.rollingUpdate.maxSurge: 0`) zugrunde liegt:
Ein `ReadWriteOnce`-PVC kann nicht gleichzeitig am alten und am neuen Pod hängen.
Auf RWX-Storage können Sie den Rollout wieder aufweiten, damit das Gateway
während eines Upgrades erreichbar bleibt.

Die In-Cluster-Verbindungen zum Telemetry-Gateway sind unverschlüsselt; ihre
Absicherung übernimmt das Service Mesh (siehe
[8. Service Mesh konfigurieren](#8-service-mesh-konfigurieren)). Ohne Service Mesh
sichern Sie sie wie in
[Wie Sie Telemetrie des Resource Servers an die gematik schicken](Wie_Sie_Telemetrie_des_Resource_Servers_an_die_gematik_schicken.md)
beschrieben ab; die mTLS-Pflicht gilt dort für Verbindungen zu
ZETA-Guard-**externen** Diensten.

Detaillierte Anleitungen finden Sie hier:

* [Wie Sie Telemetrie des Resource Servers an die gematik schicken](Wie_Sie_Telemetrie_des_Resource_Servers_an_die_gematik_schicken.md)
* [Wie Sie ein Observability-Backend an ZETA-Guard anschließen](Wie_Sie_ein_Observability-Backend_an_ZETA-Guard_anschließen.md)

#### Verwandte Dokumentation

* [OpenTelemetry with Kubernetes][OTelK8s]
* [OpenTelemetry Collector Chart][OTelColChrt]
* [OpenTelemetry – Collector – Configuration][OTelColCnfg]

### 5. Notification Service konfigurieren

Der Notification Service (Umsetzungsstufe 2) ist eine **Vorschau-Komponente**
und im Helm-Chart standardmäßig deaktiviert. Er wird über
`notificationService.enabled: true` eingeschaltet und dann als
Split-Deployment ausgerollt: eine `-rs`-Variante für die
Resource-Server-API (clusterintern vom Fachdienst aufgerufen) und eine
`-fdv`-Variante für die Client-API hinter dem PEP (`/push/v1/…`). Beide
Varianten teilen sich eine eigene CNPG-Datenbank (`notification-db`),
getrennt von der PDP-Datenbank.

Zwei Werte sind Pflicht — ohne sie startet der Dienst nicht:

```yaml
notificationService:
    enabled: true
    env:
        pushGatewayAllowedBaseUrls:
            - "https://push-gateway.example/push/v1/"
        channelsAllowed: "epa.documents.new,epa.consent.changed"
```

* `env.pushGatewayAllowedBaseUrls` — Allowlist der Push-Gateway-Basis-URLs;
  die `data.url` registrierter Pusher muss exakt einem Eintrag entsprechen.
* `env.channelsAllowed` — statische Allowlist der Benachrichtigungskanäle.

Die optionale Nachrichten-Historie (`notificationService.historyEnabled`)
erfordert zusätzlich die Terraform-Variable `notification_history_enabled` —
die beiden Schalter sind nicht gekoppelt. Ihre Aufbewahrungsfrist legt
`notificationService.historyRetention` fest (Standard 30 Tage, siehe
[Konfiguration des Notification Service](../Referenzen/Konfiguration_des_Notification_Service.md#nachrichten-historie-historyenabled)).

Die Ende-zu-Ende-Verschlüsselung der Push-Payload zum Push Gateway
(`notificationService.env.encryptionEnabled`, Standard `false`) ist eine
Betreiber-Entscheidung pro Instanz (A_29968) und für ePA- und
E-Rezept-Instanzen Pflicht, siehe
[Datenschutz: Sealing, HSM und verschlüsselter Push](../Referenzen/Konfiguration_des_Notification_Service.md#datenschutz-sealing-hsm-und-verschlüsselter-push).

Alle weiteren Werte (Datenbankmodus, mTLS und Truststore zum Push Gateway,
Well-Known-Dokument, Ressourcen, Einschränkungen des aktuellen Stands) sind
beschrieben in:

* [Konfiguration des Notification Service](../Referenzen/Konfiguration_des_Notification_Service.md)
* [Wie der Notification Service funktioniert](Wie_der_Notification_Service_funktioniert.md)

#### Abhängigkeiten / erforderliche Konfiguration

* Ein erreichbares Push Gateway des App-Anbieters (die Anbindung an
  APNs/Firebase erfolgt im Push Gateway, nicht im ZETA-Guard)
* Bei `db.mode: cloudnative` (Standard): der CloudNativePG-Operator
* Bei aktivierten Egress-NetworkPolicies: Freigabe des Wegs zum Push Gateway

### 6. Policy Decision Point konfigurieren

#### 6.1 PDP-Datenbank (PostgreSQL) installieren und konfigurieren

Keycloak benötigt eine [PostgreSQL-Datenbank][Pstgrs17], die in der Regel über
den
[CloudNativePG-Operator][PstgrsOp] bereitgestellt wird – idealerweise einmal
clusterweit (z. B. im Namespace `cnpg-system`). Für größere Deploymentszenarien
mit Multicluster ist der Vorgang ggf. abweichend.

Hinweis (Ownership/Conflicts): CloudNativePG installiert clusterweite Ressourcen
(CRDs/Webhooks/ClusterRoles). Vermeiden Sie mehrere Helm-Releases des Operators
in verschiedenen Namespaces, da dies zu Ownership/Conflicts führt.
Installieren Sie stattdessen genau einen Operator clusterweit.

Die Datenbank wird als Active-Passive eingesetzt. Durch den gut abgestimmten
Einsatz eines verteilten Second-Level-Datenbankcaches im PDP skaliert dies
trotzdem gut.

Ein Wechsel oder Neuaufbau des Primaries ist für den Authserver kein
Verbindungsabbruch mit Fehlermeldung: die ClusterIP `keycloak-db-rw` bleibt
gültig, während die Weiterleitung auf eine nicht mehr existierende Pod-IP zeigt,
und es wird kein TCP-Reset gesendet. Die Verbindungen laufen also ins Leere,
statt zu scheitern. Das Chart fängt das ab — über ein begrenztes Socket-Timeout
und begrenzte Verbindungsvalidierung, die tote Verbindungen erkennen, verwerfen
und ersetzen. Details und Diagnose:
[Datenbank nicht erreichbar / Authserver antwortet nicht](Troubleshooting_und_Debugging.md#datenbank-nicht-erreichbar--authserver-antwortet-nicht).

#### 6.2 Policy Engine (OPA) konfigurieren

Jede OPA-Instanz muss Policies vom PIP abfragen und Metriken für das Monitoring
bereitstellen.

Zur Veranschaulichung dienen Deployment- und Service-Definitionen in
folgendem [Helm-Chart][ZGchrtOPA] als Beispiel.

OPA kann horizontal skaliert werden. Die Anzahl der Replikate wird über den
Helm-Value `opa.replicaCount` (Standard: `1`) gesteuert. Für die
Simulation-Instanz gilt entsprechend `opa.simulation.replicaCount` (Standard:
`1`).

Beispiel:

```yaml
opa:
    replicaCount: 2
    simulation:
        replicaCount: 2
```

##### Verwandte Dokumentation

* [How to Deploy OPA][OPAdplymnt]
* [Deploying OPA on Kubernetes][OPAdplymntK8s]
* [OPA – Configuration][OPAcnfg]
    * [OPA – Monitoring – OpenTelemetry][OPAmntrg]
    * [OPA – Security][OPAscrty]
    * [OPA – Privacy][OPAprvcy]

##### Abhängigkeiten / erforderliche Konfiguration

* PIP stellt Policy-Bundles und Bundle-Signer-Zertifikate bereit

#### 6.3 Authorization Server (Keycloak) konfigurieren

Keycloak muss mit seiner Datenbank und seinem OPA verbunden sein und von
außerhalb des Clusters erreichbar sein. Die externe Erreichbarkeit wird über
die Ingress-Konfiguration gesteuert (siehe
[Ingress-Controller und Ingress konfigurieren](#1-ingress-controller-und-ingress-konfigurieren)).
Das Helm-Chart erzeugt eine Ingress-Ressource für den Authorization Server,
deren Verhalten über `ingressEnabled`, `ingressClassName` und ggf.
`openshiftIngress` konfiguriert wird.

Die Installation erfolgt über den Helm-Chart. Zusätzlich zur Konfiguration im
Helm-Chart erfolgt ein großer Teil der Konfiguration zur Laufzeit des deployten
Keycloak und wird mittels Terraform vorgenommen.

Der Authorization Server kann horizontal skaliert werden. Die Anzahl der
Replikate wird über den Helm-Value `authserver.replicaCount` (Standard: `1`)
gesteuert.

```yaml
authserver:
    replicaCount: 2
```

Ab vier Knoten ist ein Tuning des Keycloak-internen Infinispan-Caches angeraten.

###### TLS-Konfiguration des Authorization Service

Der Authorization Service unterstützt mehrere Betriebstopologien für TLS, die
über Helm-Values gesteuert werden:

| Topologie                | Beschreibung                                                                                           | Helm-Values                                                               |
|--------------------------|--------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| Ingress TLS (Standard)   | TLS wird am Ingress-Controller terminiert. Keycloak läuft intern ohne TLS.                             | Standard — keine zusätzlichen Values erforderlich                         |
| Pod-Level TLS via Secret | Keycloak terminiert TLS selbst. Zertifikat und Schlüssel werden aus einem Kubernetes-Secret gemountet. | `authserver.tls.enabled: true`, `authserver.tls.certSecretName: <secret>` |
| Pod-Level TLS via HSM    | Keycloak terminiert TLS selbst. Schlüssel und Zertifikat werden über den HSM-Proxy per gRPC bezogen.   | `authserver.hsm.enabled: true`, `authserver.hsm.tls.enabled: true`        |

Für die HSM-basierte TLS-Konfiguration sind zusätzlich der gRPC-Endpunkt des
HSM-Proxy sowie die Key-ID zu konfigurieren:

```yaml
authserver:
    hsm:
        enabled: true
        endpoint: "hsm-proxy:50051"
        tls:
            enabled: true
            keyId: "zeta-guard-keycloak-tls-es256-v1.p256"
```

Bei aktivierter TLS-Terminierung im Authorization Service
(`authserver.hsm.tls.enabled` oder `authserver.tls.enabled`) wird dieser auf
Port 8443 (HTTPS) erreichbar.

###### ECC-exklusives JWKS

Die JWKS-Endpunkte der Realms
(`/auth/realms/<realm>/protocol/openid-connect/certs`) dürfen ausschließlich
ECC-Schlüssel (ES256 / P-256) enthalten — RSA-Schlüssel sind nicht zulässig.

Keycloak legt beim Initialisieren eines Realms automatisch Default-Key-Provider
an, darunter `rsa-generated` (RS256-Signatur) und `rsa-enc-generated`
(RSA-OAEP-Verschlüsselung). Diese erscheinen im JWKS-Endpunkt. Betroffen sind
sowohl der `zeta-guard`-Realm als auch der `master`-Realm.

Die Terraform-Konfiguration (`terraform apply`) stellt daher
nach jeder Ausführung für **beide** Realms sicher:

1. ein ES256-Schlüsselprovider (ECDSA, P-256) ist vorhanden,
2. `defaultSignatureAlgorithm` ist auf `ES256` gesetzt (im `master`-Realm wird
   dabei von `RS256` umgestellt — dies betrifft auch die Token der
   Admin-Console / Admin-API),
3. anschließend werden alle RSA-Key-Provider entfernt.

Diese Bereinigung läuft unabhängig davon, ob HSM-Token-Signierung
aktiviert ist.

> Hinweis: Da der Admin-Token vom `master`-Realm signiert wird, authentisiert
> sich das Konfigurationsskript nach der Umstellung des `master`-Realms neu,
> bevor es dessen RSA-Schlüssel löscht.

**Verifikation (je Realm):**

```bash
curl -sk https://<hostname>/auth/realms/zeta-guard/protocol/openid-connect/certs \
  | jq '.keys[].kty'
curl -sk https://<hostname>/auth/realms/master/protocol/openid-connect/certs \
  | jq '.keys[].kty'
```

Erwartetes Ergebnis: ausschließlich `"EC"`-Einträge, kein `"RSA"`.

> Ist `authserver.adminHostname` gesetzt, verwenden Sie für die zweite Abfrage
> den **Admin-Hostnamen**: Auf dem Haupthostnamen ist `/auth/realms/master`
> gesperrt und antwortet mit `403` (siehe
> [Admin-API-Absicherung](../Referenzen/Referenz_des_Helm_Charts.md#admin-api-absicherung)).

###### HSM-basierte Token-Signierung

Neben der TLS-Konfiguration kann der Authorization Service auch JWT-Token
(Access-Tokens, ID-Tokens, Refresh-Tokens) mit einem HSM-verwalteten Schlüssel
signieren. Der private Schlüssel verlässt dabei niemals das HSM — die
Signatur-Operation wird per gRPC an den HSM-Proxy delegiert.

Die Konfiguration erfolgt in zwei Schritten:

**Schritt 1 — HSM und Token-Signierung in Helm aktivieren:**

```yaml
authserver:
    hsm:
        enabled: true
        endpoint: "hsm-proxy:50051"
        tokenSigning:
            enabled: true
            keyId: "zeta-guard-keycloak-token-es256-v1.p256"
```

Dies setzt die Umgebungsvariablen `HSM_PROXY_ENDPOINT` und
`HSM_PROXY_TOKEN_KEY_ID` auf dem Authorization-Server-Pod.

**Schritt 2 — KeyProvider via Terraform registrieren:**

Nach dem Deployment wird der HSM-KeyProvider über Terraform im Realm
registriert. Dazu werden die folgenden Variablen in der Stage-spezifischen
`tfvars`-Datei gesetzt:

```hcl
# <stage>.tfvars
hsm_token_signing_enabled  = true
hsm_token_signing_endpoint = "hsm-sim:50051"
hsm_token_signing_key_id   = "zeta-guard-keycloak-token-es256-v1.p256"
```

Anschließend wird die Terraform-Konfiguration angewendet (siehe
[Quickstart – PDP konfigurieren](ZETA_Guard_Quickstart.md#2-pdp-konfigurieren)
für die vollständige Anleitung zur Backend-Initialisierung und Ausführung):

```bash
terraform -chdir=terraform/authserver apply \
  -var-file=../../<values-dir>/<stage>.tfvars \
  -auto-approve
```

Die Admin-Zugangsdaten kommen aus `TF_VAR_keycloak_username` /
`TF_VAR_keycloak_password`, nicht über `-var`. Im Kubernetes-Modus füllen Sie sie
vorher mit `. terraform/authserver/scripts/kc-admin-env.sh <namespace>` aus dem
Secret `authserver-admin`.

**Verifikation:**

```bash
curl -sk https://<hostname>/auth/realms/zeta-guard/protocol/openid-connect/certs \
  | jq '.keys[] | select(.use == "sig") | {kid, alg}'
```

Erwartetes Ergebnis: ein einzelner ES256-Signaturschlüssel vom HSM
(`"alg": "ES256"`, `"use": "sig"`), keine RSA-Signaturschlüssel (`RS256`). Der
HSM-Schlüssel ist am Algorithmus `ES256` erkennbar. In der
Keycloak-Admin-Konsole ist der Provider unter
**Realm Settings** → **Keys** → **Providers** als `hsm-token-signing` sichtbar.

| Terraform-Variable                       | Beschreibung                                                | Standard |
|------------------------------------------|-------------------------------------------------------------|----------|
| `hsm_token_signing_enabled`              | HSM-basierten ES256-KeyProvider registrieren                | `false`  |
| `hsm_token_signing_endpoint`             | gRPC-Endpunkt des HSM-Proxy                                 | `""`     |
| `hsm_token_signing_key_id`               | Schlüssel-ID im HSM                                         | `""`     |
| `hsm_token_signing_priority`             | Provider-Priorität (höher gewinnt)                          | `"200"`  |
| `hsm_token_signing_remove_software_keys` | Software-Signaturschlüssel nach HSM-Registrierung entfernen | `true`   |

**Verhalten bei nicht erreichbarem HSM (ab Authserver 2.0.3):** Kann der
Authorization Server den HSM-Schlüssel beim Laden nicht abrufen, stellt der
KeyProvider einen Platzhalter ohne Schlüsselmaterial bereit (kid
`hsm-unavailable-<Komponenten-ID>`, nicht im JWKS veröffentlicht). Keycloak
weicht damit nicht auf einen verbliebenen Software-Schlüssel aus: Die
Token-Signatur schlägt fehl, und der Token-Exchange antwortet mit `503`
(`temporarily_unavailable`, `Retry-After: 30`). Der nächste Versuch lädt den
Schlüssel erneut. Die Umgebungsvariable
`KC_SPI_KEYS_ZETA_HSM_TOKEN_SIGNING_FAIL_CLOSED=false` am Authserver-Container
stellt das frühere Verhalten wieder her.

**Entity Statement:** Ist im Realm ein `hsm-token-signing`-Provider registriert,
signiert der Authorization Server das Entity Statement
(`.well-known/openid-federation`) immer mit dessen Schlüssel, unabhängig von
der Provider-Priorität. Ist der HSM-Schlüssel nicht verfügbar, antwortet der
Endpunkt mit `503`. Ohne HSM-Token-Signierung signiert wie bisher der aktive
ES256-Schlüssel (`ecdsa-generated`).

###### Session-Laufzeit und Refresh-Token

Hinter jedem Refresh-Token steht eine Keycloak-Session. Die Gültigkeitsdauer des
Refresh-Tokens gibt die Policy Decision vor (`ttl.refresh_token`, A_28527). Die
Session endet spätestens mit Ablauf des ersten Refresh-Tokens nach der vollständigen
Authentifizierung; eine Rotation verlängert sie nicht (A_25662). Der Authorization
Server begrenzt jedes Refresh-Token zusätzlich auf die Session-Limits des Realms.
Sind diese kürzer als die TTL der Policy, endet die Session vorzeitig und der Client
muss früher einen neuen Token-Exchange durchführen.

| Terraform-Variable         | Beschreibung                                                  | Standard |
|----------------------------|---------------------------------------------------------------|----------|
| `sso_session_idle_timeout` | Maximale Inaktivität einer Session (Go-Duration, z. B. `24h`) | `"24h"`  |
| `sso_session_max_lifespan` | Maximale Gesamtdauer einer Session (Go-Duration)              | `"24h"`  |

Beide Werte müssen mindestens der größten Refresh-Token-TTL entsprechen, die die
Policy ausstellt. Die Standardwerte passen zur Default-Policy (`86400` Sekunden).

##### Abhängigkeiten / erforderliche Konfiguration

* Der externe Hostname muss konfiguriert werden:
    * in Helm via `authserver.hostname=auth.example.com.internal`
    * in Terraform via
        * `keycloak_url = "https://zeta-dev.westeurope.cloudapp.azure.com/auth"`
* Terraform kann im Kubernetes-Modus (`use_kubernetes = true`, Standard) oder im
  lokalen Modus (`use_kubernetes = false`) betrieben werden. Im lokalen Modus
  wird der Kubernetes-Provider weder konfiguriert noch überhaupt benötigt: die
  generierte Konfiguration enthält dann keinen `kubernetes_*`-Block, sodass
  `terraform init` das Provider-Plugin nicht herunterlädt. Cluster-Zugang ist
  in diesem Modus nicht erforderlich.
  Details
  siehe [Quickstart – PDP konfigurieren](ZETA_Guard_Quickstart.md#2-pdp-konfigurieren).
* Terraform **1.11 oder neuer** wird benötigt: Die Variablen
  `keycloak_username` und `keycloak_password` sind `ephemeral` deklariert (ab
  1.10), damit die Admin-Zugangsdaten nicht im Terraform-State landen, und das
  Client-Secret des SMC-B-Identity-Providers sowie das SMTP-Passwort des Realms
  (`smtp_auth_password`) nutzen ein Write-only-Argument (ab 1.11). Beide
  Zugangsdaten-Variablen sind in beiden Betriebsmodi erforderlich,
  müssen bei jedem Terraform-Aufruf erneut bereitgestellt werden und landen auch
  nicht in einer mit `terraform plan -out=…` gespeicherten Plandatei. Terraform
  liest das Secret `authserver-admin` nicht selbst; `scripts/kc-admin-env.sh`
  füllt die Variablen daraus. Details siehe
  [Quickstart – Terraform-Variablen definieren](ZETA_Guard_Quickstart.md#terraform-variablen-definieren).
* Die Terraform-Variable `audience_scope_name` legt den Namen des Audience-Scopes
  fest. Sie ist **erforderlich** und hat keinen Standardwert — ein Apply ohne sie
  schlägt fehl.
    * **Wichtig:** Der Audience-Scope trägt die Protocol-Mapper, die die vom PEP
      geforderten Access-Token-Claims setzen (`aud`, `profession_oid`, `client_id`,
      `ip_address`, `product_id`, `product_version`, `common_name`, `organization_name`).
      Der Client **muss** diesen Scope anfragen. Gibt ein Fachdienst einen bestimmten
      Scope-Namen vor — z. B. verlangt das VSDM `scope=vsdservice` (A_26744) — muss
      `audience_scope_name` auf diesen Wert gesetzt werden, und der Scope darf **nicht**
      zusätzlich in `pdp_scopes` stehen (doppelter Scope-Name → Fehler beim Apply).
      Andernfalls enthält das ausgestellte Token diese Claims nicht und der PEP weist die
      Anfrage **vor** der Policy-Auswertung ab (z. B. `missing field 'aud'`). Pro Realm
      existiert genau ein Audience-Scope — der hier gesetzte Name ist der einzige, der
      angelegt wird.

##### Shared Secret zwischen PEP und Authserver

Die Client-Management- und E-Mail-Endpunkte des Authorization Servers
übernehmen den Aufrufer aus dem Header `zeta-client-data`, den der PEP nach der
Token-Prüfung setzt. Damit eine Anfrage, die den Authserver am PEP vorbei
erreicht, diesen Header nicht selbst vorgeben kann, glaubt ihn der Authserver
nur zusammen mit einem Shared Secret im Header `zeta-pep-auth`.

Das Helm-Chart erzeugt dieses Secret selbst. Bei einem Deployment mit
`helm install` und `helm upgrade` ist nichts zu konfigurieren:

* Bei der ersten Installation legt das Chart das Kubernetes-Secret
  `pep-authserver-shared-secret` mit einem zufälligen Wert (48 Zeichen) an.
  Bei jedem Upgrade liest es den vorhandenen Wert per `lookup` und behält ihn
  bei.
* Der Authserver erhält den Wert als Umgebungsvariable
  `KC_SPI_REALM_RESTAPI_EXTENSION__ZETA__PEP_SHARED_SECRET`, der PEP als
  eingebundene nginx-Datei `pep-auth.conf`. Der PEP schickt den Header nur an
  den Authserver, nicht an die Fachdienste.
* Der Ingress verwirft einen von außen mitgeschickten `zeta-pep-auth`-Header.

Ohne Secret oder mit falschem Secret antworten die Endpunkte mit `401`; das
Startlog des Authservers warnt dann mit
`No PEP shared secret configured (pepSharedSecret)`.

**Helm-Chart und Authserver-Image gehören zusammen:** Ein Authserver-Image mit
dieser Prüfung lehnt ohne das Secret jede Client-Management- und
E-Mail-Anfrage ab. Aktualisieren Sie Helm-Chart und Image deshalb gemeinsam,
und setzen Sie die Umgebungsvariable selbst, wenn Sie den Authserver ohne das
Chart betreiben.

**Rotation:** Setzen Sie in `authserver.pepSharedSecret` einen neuen Wert oder
löschen Sie das Secret `pep-authserver-shared-secret`, führen Sie ein
Helm-Upgrade aus und starten Sie Authserver und PEP neu. Beide lesen den Wert
nur beim Start. Bei einem selbst verwalteten Secret
(`authserver.pepSharedSecretRef`) ändern Sie dort beide Keys und starten danach
beide neu.

> **Hinweis für GitOps-Werkzeuge:** `lookup` liefert ohne Cluster-Zugriff
> (`helm template`, `--dry-run`, GitOps-Werkzeuge wie Argo CD) kein Ergebnis.
> Das Chart erzeugt dann bei jedem Rendern einen neuen Wert. Authserver und PEP
> erhalten zwar denselben Wert, laufende Pods behalten aber den alten, bis sie
> neu starten. Geben Sie das Secret in diesem Fall selbst vor: als Wert in
> `authserver.pepSharedSecret` oder als Verweis auf ein selbst verwaltetes
> Secret in `authserver.pepSharedSecretRef` — siehe
> [Referenz des Helm-Charts](../Referenzen/Referenz_des_Helm_Charts.md#shared-secret-zwischen-pep-und-authserver).

##### Admin-API absichern

Die Keycloak-Admin-REST-API (`/auth/admin/*`) muss vor öffentlichem Zugriff
geschützt werden, ebenso der `master`-Realm (`/auth/realms/master/*`), in dem das
Admin-Access-Token ausgestellt wird. Das Helm-Chart bietet eine integrierte
Absicherung über einen separaten Admin-Hostnamen (`authserver.adminHostname`):
Nur die Pfade `/auth/admin` und `/auth/realms/master` werden auf dem
Haupthostnamen an den PEP-Proxy geroutet und dort mit `403` gesperrt — alle
übrigen `/auth/*`-Pfade, darunter der `zeta-guard`-Realm, gehen direkt an den
Authserver. Ausgenommen sind dort die Client-Management- und E-Mail-Pfade der
`zeta`-Ressource, die über den PEP laufen. Ein dedizierter Admin-Ingress
ermöglicht Terraform und CI/CD-Pipelines den Zugang über den Admin-Hostnamen;
die Authserver-Konfiguration heftet zusätzlich die Frontend-URL des
`master`-Realms an diesen Hostnamen, damit der Browser-Login der Admin Console
nicht auf den gesperrten Pfad läuft. Die `zeta`-Ressource (Client-Management,
E-Mail-Bindung und -Änderung, `userinfo/email`) ist auf dem Admin-Hostnamen in
allen Realms gesperrt; sie dient keinem Admin-Zweck. Die Pfadtabellen stehen in
[Wie Sie einen eigenen Ingress-Controller verwenden](Wie_Sie_einen_eigenen_Ingress_Controller_verwenden.md#f5-spezifische-struktur).

Die Lösung ist ingress-controller-unabhängig und funktioniert mit F5 NIC,
nginx-Ingress, OpenShift Routes und GKE Ingress, da sie nur
Standard-Ingress-Pfad-Routing voraussetzt.

In der PDP-Konfiguration zeigt `keycloak_url` dann auf den Admin-Hostnamen.
Alles, was Terraform sonst aus dieser URL ableiten würde und öffentlich sein
muss, ist deshalb explizit zu setzen: `audience` (Audience der Access-Tokens)
und — bei aktivem mobilen Client-Flow (`enable_sekidp = true`) —
`sekidp_client_id` (öffentlicher Issuer des Realms, über den der sektorale IDP
das Entity Statement des Guards lädt).

Details und Konfigurationsbeispiele finden sich in der
[Helm-Chart-Referenz – Admin-API-Absicherung](../Referenzen/Referenz_des_Helm_Charts.md#admin-api-absicherung).

###### Datenbankverbindung und Benutzer-Credentials für die PDP-Datenbank

Das Helm-Chart unterstützt einen Datenbankmodus für Testsetups mit einer
Postgres-Instanz über ein Legacy-Bitnami-Helm-Chart und einen
produktivtauglichen Modus auf Basis des [CloudNativePG-Operators][PstgrsOp].

Für die Verwendung des Operators ist `databaseMode: cloudnative` als Helm-Value
zu setzen. Das Helm-Chart erzeugt eine CNPG-`Cluster`-Ressource im
Release-Namespace, und der Operator stellt die Datenbank bereit. Die
Verbindungsparameter sind konfigurierbar:

```yaml
databaseMode: cloudnative
cloudnativeDbUrl: "jdbc:postgresql://keycloak-db-rw:5432/keycloak"
cloudnativeDbSecretName: "keycloak-db-app"
cloudnativeDbSchema: "public"
```

Die Standardwerte verweisen auf den vom CloudNativePG-Operator erzeugten Service
und das zugehörige Secret. Passen Sie diese an, wenn Sie eine abweichende
Datenbankinstanz verwenden (z. B. bei eigenem CNPG-Cluster-Namen oder bei
Nutzung eines externen PostgreSQL-Dienstes im CloudNativePG-Modus).

Es ist möglich, eine externe Datenbank für den PDP zu konfigurieren. Dazu ist
einerseits `databaseMode: external` zu setzen. Andererseits werden untenstehende
Helm-Values eingerichtet, die entsprechend den Keycloak-Umgebungsvariablen für
diesen Zweck verwendet werden. Siehe dazu
[hier](https://www.keycloak.org/server/db#_configuring_a_database).

| Helm-Value                    | Keycloak-Entsprechung | Bemerkung                                                                                                                                                                                     |
|-------------------------------|-----------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `authserverDb.kcDb`           | `KC_DB`               |                                                                                                                                                                                               |
| `authserverDb.kcDbUrl`        | `KC_DB_URL`           |                                                                                                                                                                                               |
| `authserverDb.kcDbSecretName` | `KC_DB_USERNAME`      | Hierbei ist im Helm-Value der Name eines Secrets zu konfigurieren. Aus dem Secret wird das Feld `username` ausgelesen und dieses in die entsprechende Keycloak-Umgebungsvariable geschrieben. |
| `authserverDb.kcDbSecretName` | `KC_DB_PASSWORD`      | Hierbei ist im Helm-Value der Name eines Secrets zu konfigurieren. Aus dem Secret wird das Feld `password` ausgelesen und dieses in die entsprechende Keycloak-Umgebungsvariable geschrieben. |
| `authserverDb.kcDbSchema`     | `KC_DB_SCHEMA`        |                                                                                                                                                                                               |

Zusätzliche JDBC-Parameter gehören **nicht** in `KC_DB_URL_PROPERTIES`: Keycloak
ignoriert diese Option, sobald `db-url` gesetzt ist — und das Chart setzt sie
immer. Nutzen Sie stattdessen `authserver.db.urlProperties`; die Werte werden als
Query-Parameter an die URL angehängt und haben bei pgjdbc Vorrang vor den
Verbindungseigenschaften des Images. `connectTimeout` und `targetServerType` sind
dabei nicht zulässig und werden beim Rendern abgewiesen, weil Keycloak beide
selbst setzt und die Injektion überspringt, sobald einer der Namen in der URL
auftaucht.

##### Verwandte Dokumentation

* [Keycloak – Kubernetes][KyclkK8s]
* [Configuring Keycloak][KyclkCnfg]
* [Keycloak – Configuring the database][KyclkDtbs]
* [Keycloak – Tracking instance status with health checks][KyclkHlth]

#### 6.4 Provisioning Processor (Image-Vertrauenskette) konfigurieren

Der **Provisioning Processor** ist ein Init-Container, der beim Start der Pods
von Authserver, PEP-Proxy, OPA und OPA-Simulation ausgeführt wird. Er lädt das
Provisioning-Daten-Image aus der Registry und prüft dessen cosign-Signatur gegen
die gematik-Zertifikatskette.

**Das Provisioning-Daten-Image ist umgebungsspezifisch und muss von Betreibern
gesetzt werden.** Das Chart ist mit dem Image der RU/RUDEV-Umgebung vorbelegt
(Registry `gematik-pt-zeta-test`). Für TU und PU ist
`provisioningProcessor.provisioningContainer` auf das Image der jeweiligen
Umgebung zu setzen — zusammen mit der dazu passenden Vertrauenskette für die
Signaturprüfung (`imageTrustCertchainSecretRef`, siehe unten):

| Umgebung   | Provisioning Container (`provisioningProcessor.provisioningContainer`)                                 | Vertrauensanker (CA Trustchain)                                                                               |
|------------|--------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------|
| RU / RUDEV | `europe-west3-docker.pkg.dev/gematik-pt-zeta-test/zeta-provisioning/zeta-guard-provisioning:latest`    | [`test/ca-chain.pem`](https://github.com/gematik/zeta/blob/main/zeta-guard-prv-signing-key/test/ca-chain.pem) |
| TU         | `europe-west3-docker.pkg.dev/gematik-pt-zeta-test/zeta-provisioning-tu/zeta-guard-provisioning:latest` | [`test/ca-chain.pem`](https://github.com/gematik/zeta/blob/main/zeta-guard-prv-signing-key/test/ca-chain.pem) |
| PU         | `europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-provisioning/zeta-guard-provisioning:latest`    | [`prod/ca-chain.pem`](https://github.com/gematik/zeta/blob/main/zeta-guard-prv-signing-key/prod/ca-chain.pem) |

(Stand der Tabelle: 14.07.2026)

```yaml
provisioningProcessor:
    # Beispiel: Produktivumgebung (PU)
    provisioningContainer: "europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-provisioning/zeta-guard-provisioning:latest"
```

Anstelle des Tags `:latest` kann das Image auch auf einen Digest festgelegt
werden (`…/zeta-guard-provisioning@sha256:…`).

Für diese Signaturprüfung muss ein Kubernetes-Secret mit dem Namen, der in
`imageTrustCertchainSecretRef` konfiguriert ist, im Deployment-Namespace
vorhanden sein. Das Secret muss den Key `certchain.pem` mit der PEM-kodierten
X.509-Zertifikatskette (CA- und Zwischenzertifikate, kein Leaf-Zertifikat)
enthalten:

```bash
kubectl create secret generic my-image-signer \
  --from-file=certchain.pem=/path/to/gematik-certchain.pem \
  --namespace NAMESPACE
```

```yaml
imageTrustCertchainSecretRef: my-image-signer
```

Das Secret wird in allen vier Deployments als Volume `image-trustchain` unter
`/var/image-trustchain/certchain.pem` eingebunden. Das Helm-Chart bricht beim
Rendern mit einem Fehler ab, wenn `imageTrustCertchainSecretRef` nicht gesetzt
ist.

Die Zertifikatskette ist von der gematik zu beziehen; die Bezugsquelle je
Umgebung steht in der Tabelle oben. Für Testumgebungen stellt das Helm-Chart
unter `templates/gematik-image-signer-test.yaml` ein vorgefertigtes Secret mit
Test-CA-Zertifikaten bereit (`gematik-image-signer-test`) und verwendet dieses
auch als Vorbelegung von `imageTrustCertchainSecretRef`.

> **Wichtig:** Das Test-Secret enthält Testzertifikate (GEM.KOMP-CA61 TEST-ONLY
> und GEM.RCA7 TEST-ONLY) und darf **nicht** in Produktivumgebungen verwendet
> werden. Es passt zur Test-Vertrauenskette (RU/RUDEV und TU); für die PU ist
> ein eigenes Secret mit der Produktiv-Kette anzulegen und zu referenzieren.

Details zur Konfiguration und zur Spiegelung in eigene Registries finden sich
in:

* [Helm-Chart-Referenz — Cosign-Vertrauenskette](../Referenzen/Referenz_des_Helm_Charts.md#cosign-vertrauenskette-für-image-verifikation)
* [Wie Sie eine eigene OCI-Registry verwenden](Wie_Sie_eine_eigene_OCI_Registry_verwenden.md)

### 7. Policy Enforcement Point (nginx) konfigurieren

Zur Veranschaulichung der Installation und Konfiguration des HTTP-Proxys eignet
sich die Deployment-Definition in [diesem Helm-Chart][ZGchrtNGNX].

Für die korrekte Funktion des PEP sind folgende Konfigurationswerte
entscheidend:

* `pepproxy.nginxConf.pepIssuer` ist der öffentliche Issuer der Access-Tokens,
  die der Authorization Server ausstellt. Der PEP nutzt ihn zur
  Token-Validierung: Er ist der `iss`, den er in jedem Access-Token erwartet.
  Üblicherweise hat er die Form
  `https://<authserver_name>/auth/realms/zeta-guard`.
* `pepproxy.nginxConf.pepInternalUrl` ist die Adresse, über die der PEP den
  Authorization Server erreicht, um OIDC-Discovery und JWKS abzurufen.
  Standardmäßig ist der Wert leer; beide Abrufe folgen dann dem öffentlichen
  `pepIssuer` und verlassen den Cluster. Empfohlen ist die **clusterinterne**
  Adresse `http://authserver/auth/realms/zeta-guard` (PEP-Image ab 2.0.0),
  bei abweichendem Kontextpfad entsprechend angepasst — der Realm-Name
  `zeta-guard` selbst ist unveränderlich. Die Token-Validierung ändert sich in
  keinem Fall.

  Den Cluster zu verlassen ist dabei weniger ein Vertraulichkeits- als ein
  Verfügbarkeits- und Angriffsflächenproblem: Discovery-Dokument und JWKS sind
  öffentliche Daten, aber der Umweg über Load Balancer und Ingress macht die
  Token-Validierung von vorgelagerter Infrastruktur abhängig, erhöht die Latenz
  und erzwingt eine zusätzliche Egress-Freigabe (A_27864-01). Details siehe
  [Referenz des Helm-Charts](../Referenzen/Referenz_des_Helm_Charts.md#clusterinterne-kommunikation-mit-dem-authserver).
* Öffentliche URL des PEP. Diese fließt in das Well-Known Discovery Dokument
  (`/.well-known/oauth-protected-resource`) ein. Die Basis-URL wird über
  `pepproxy.wellKnownBase` gesetzt (Muster: `https://<pep_name>`). Der
  Pfad-Suffix für das `resource`-Feld ist über
  `pepproxy.wellKnownResourceSuffix` konfigurierbar (Standard: `/pep/`). Der
  Pfad-Suffix für das `authorization_servers`-Feld wird über
  `authserver.wellKnownAuthServerPath` gesetzt (Standard: `/`). Bei
  Deployments mit Keycloak unter einem Unterpfad (z. B. `/auth`) ist
  `authserver.wellKnownAuthServerPath: /auth` zu verwenden.
* Konfiguration des Fachdienst-Resource-Servers über den Helm-Value
  `pepproxy.nginxConf.proxyLocations`. Jeder Eintrag beschreibt einen
  öffentlichen Pfad und den zugehörigen Upstream; das Chart generiert daraus
  die nginx-Konfiguration (Upstream-Block mit Connection Keepalive,
  Location-Paar, Header-Behandlung, WebSocket-Plumbing und SNI für
  `https`-Upstreams):

  ```yaml
  pepproxy:
      nginxConf:
          proxyLocations:
              - path: /pep                      # öffentlicher Pfad, ohne abschließenden /
                upstream: https://fachdienst    # scheme://host[:port] — ohne Pfad
                upstreamPath: /                 # optionales URI-Präfix am Upstream (Standard /)
                websocket: false                # WebSocket-Upgrade-Behandlung inkl. Ingress-Routing
                keepalive: 32                   # optional: Idle-Verbindungen zum Upstream pro Worker
                extraConfig: |                  # optional: zusätzliche nginx-Direktiven
                    proxy_ssl_verify on;
  ```

    * `pep on;` und `pep_require_aud` setzt das Chart global; die geforderten
      und mit der gematik abgestimmten Audiences (die gematik muss diese in
      zentrale Policies für den OPA integrieren) werden über
      `pepproxy.nginxConf.requiredAudience` konfiguriert, geforderte Scopes über
      `pepproxy.nginxConf.requiredScopes`.
    * Für WebSocket-Pfade genügt `websocket: true` — das Chart generiert die
      Upgrade-Header und das zugehörige Ingress-Routing.
    * Über `extraConfig` lassen sich beliebige weitere nginx-Direktiven je
      Location ergänzen (z. B. `proxy_ssl_*` für mTLS zum Resource Server,
      siehe [Abschnitt 9](#9-mtls-zum-resource-server-ohne-service-mesh)).
      Details siehe
      [Konfiguration des PEP HTTP Proxy](../Referenzen/Konfiguration_des_PEP_Http_Proxy.md#header-behandlung-und-proxy_headersconf).
* Für die Verwendung von ASL muss der Value `pepproxy.asl_enabled` auf `true`
  gesetzt werden. Dazu ist Schlüsselmaterial erforderlich, welches über die
  gematik bezogen werden kann. Dieses muss im PEM-Format im Kubernetes-Secret
  `asl-identity` unter folgenden Keys abgelegt werden:
    * `signer-key`: ECC-Private-Key auf Basis der NIST-Kurve P256
    * `signer-cert`: Entsprechendes Signatur-Zertifikat, Profil C.FD.AUT,
      technische Rolle
      `oid_zeta-guard`
    * `issuer-cert`: Zugehöriges KOMP-CA-Zertifikat
    * `ocsp-signer-cert` (optional): Zertifikat, mit dem der OCSP-Responder
      seine Antworten zum Signatur-Zertifikat signiert. Nur erforderlich, wenn
      der Responder weder mit dem KOMP-CA-Zertifikat noch mit einem von dieser
      CA für das OCSP-Signing ausgestellten Zertifikat signiert; dazu den
      Value `pepproxy.aslOcspSignerCert: true` setzen, siehe
      [ASL-Values](../Referenzen/Referenz_des_Helm_Charts.md#asl-values).
    * Wenn Sie für ASL ein HSM nutzen möchten, verwenden Sie statt des
      Signer-Keys im Secret den Value `pepproxy.asl_hsm_key`. Geben Sie im
      Value `pepproxy.asl_hsm_key` die zum Signaturzertifikat passende
      HSM-Schlüssel-ID an, im Format `store:hsm:<key-id>`. Dies setzt
      `pepproxy.hsmProxyAddr` voraus; der Key `signer-key` im Secret
      `asl-identity` entfällt dann (`signer-cert` und `issuer-cert` werden
      weiterhin benötigt).
    * Falls der PEP in der TI-Referenzumgebung (RU) betrieben werden soll,
      muss zusätzlich der Value `pepproxy.nginxConf.aslTestmode: true`
      gesetzt werden.

Der PEP kann horizontal skaliert werden. Die Anzahl der Replikate wird über den
Helm-Value `pepproxy.replicaCount` (Standard: `1`) gesteuert.

```yaml
pepproxy:
    replicaCount: 3
```

Hinweis: Bei horizontaler Skalierung des PEP ist eine „Sticky Session“ zu
beachten, da die
ASL-Schlüssel nicht über PEP-Instanzen hinweg geteilt werden (siehe
[Deploymentszenarien](../Referenzen/Deploymentszenarien.md)). Das Chart setzt
hierfür auf Ingress-Ebene (F5 NIC) automatisch ein `zeta_route`-Cookie, das den
Client an die zuvor genutzte PEP-Instanz bindet; eine manuelle ip-hash-Konfiguration
ist damit nicht mehr nötig. Wird ein anderer Ingress-Controller als F5 NIC
eingesetzt, muss der Betreiber eine äquivalente Session-Affinität selbst
sicherstellen.

Das mitgelieferte ZETA-Guard-Helm-Chart implementiert die Sticky Session
automatisch über den NGINX Ingress Controller (NIC): Beim ersten Request setzt
NIC ein opakes `zeta_route`-Cookie mit einem zufälligen Routing-Token und
verteilt alle Folgerequests desselben Clients (Cookie unverändert) via
Consistent Hashing (Ketama) konsistent an denselben PEP-Pod. Voraussetzung: Der
Client unterstützt HTTP-Cookies (das ZETA-SDK erfüllt dies). Es ist keine
zusätzliche Konfiguration notwendig.

Wird ein anderer Ingress-Controller anstelle des mitgelieferten NIC verwendet
(`nginxIngressEnabled: false`), muss der Betreiber Sticky Sessions selbst
sicherstellen (z. B. Cookie- oder Header-basiertes Routing am eigenen
Ingress-/Load-Balancer-Layer).

### 8. Service Mesh konfigurieren

Hier sei beschrieben, wie Istio im Ambient Mode installiert wird, um mTLS für
die Service-zu-Service-Kommunikation im Kubernetes-Cluster für den ZETA-Guard
einzurichten.

Vorausgesetzt ist, dass das ZETA-Guard-Helm-Chart bereits installiert ist.

0) Falls noch nicht geschehen, istioctl auf dem Admin-Rechner installieren
   ([siehe diese Anweisungen](https://istio.io/latest/docs/setup/additional-setup/download-istio-release/))

1) Installieren der Kubernetes-Gateway-API-CRDs, falls nicht schon vorhanden
   -
   `kubectl get crd gateways.gateway.networking.k8s.io &> /dev/null || kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.4.0/experimental-install.yaml`

2) Installieren von Istio mit dem Ambient-Profil
    - `istioctl install --set profile=ambient --set values.cni.ambient.reconcileIptablesOnStartup=true --skip-confirmation`
    - Die Option `reconcileIptablesOnStartup` veranlasst den Istio-CNI-Agenten,
      beim Start die Umleitungsregeln bereits laufender Pods zu prüfen und
      wiederherzustellen.
    - Nach einem Neustart des Knotens (z. B. bei einer Wartung) können einzelne
      Pods die Anbindung an das Mesh verlieren, weil der Agent vor ihnen
      startet. Anfragen über einen betroffenen Ingress-Controller-Pod schlagen
      dann mit HTTP 502 fehl, Pods unter `STRICT`-mTLS werden nicht bereit. In
      diesem Fall den Agenten des Knotens neu starten; mit gesetzter Option
      stellt er die Anbindung der laufenden Pods wieder her, ohne dass sie neu
      erzeugt werden müssen:
      `kubectl -n istio-system delete pod -l k8s-app=istio-cni-node --field-selector spec.nodeName=<Knoten>`
    - Bei einer bestehenden Installation ohne diese Option: den Befehl mit den
      ursprünglich verwendeten Parametern und der zusätzlichen Option erneut
      ausführen und anschließend den Istio-CNI-Agenten neu starten:
      `kubectl -n istio-system rollout restart daemonset/istio-cni-node`

3) Einschalten des Ambient Mode für den Namespace des ZETA-Guard (`zeta-local`
   in diesem Beispiel)
    - `kubectl label namespace zeta-local istio.io/dataplane-mode=ambient`

Man kann nun über das Kommando `istioctl ztunnel-config workloads` verifizieren,
dass die Workloads korrekt eingerichtet sind. Das erkennt man daran, dass HBONE
in der PROTOCOL-Spalte angezeigt wird.

Beispielhaft sieht das dann wie folgt aus:

```
zeta-local         authserver-75899b88f-rvzcr                                   10.244.1.26 zeta-local-worker        None     HBONE
zeta-local         exauthsim-7bbdb8577d-4zbm5                                   10.244.1.14 zeta-local-worker        None     HBONE
zeta-local         frontend-proxy-7d6fd97668-sdbbl                              10.244.1.24 zeta-local-worker        None     HBONE
zeta-local         grafana-7b4994695-d5m2h                                      10.244.1.30 zeta-local-worker        None     HBONE
zeta-local         jaeger-5b7c68bd78-ckvzc                                      10.244.1.16 zeta-local-worker        None     HBONE
zeta-local         keycloak-db-0                                                10.244.1.31 zeta-local-worker        None     HBONE
zeta-local         llm-84df6b4845-cdbmc                                         10.244.1.29 zeta-local-worker        None     HBONE
zeta-local         opa-5459844d9d-b8q2h                                         10.244.1.27 zeta-local-worker        None     HBONE
zeta-local         opensearch-0                                                 10.244.1.20 zeta-local-worker        None     HBONE
zeta-local         pep-deployment-767b676cfd-k9hnb                              10.244.1.13 zeta-local-worker        None     HBONE
zeta-local         popp-mock-55bd588677-fjmjj                                   10.244.1.18 zeta-local-worker        None     HBONE
zeta-local         product-reviews-64998d7fdb-xm5tg                             10.244.1.11 zeta-local-worker        None     HBONE
zeta-local         prometheus-766df54ff-nszqf                                   10.244.1.15 zeta-local-worker        None     HBONE
zeta-local         telemetry-gateway-local-76f8b8b578-x4t7b                     10.244.1.17 zeta-local-worker        None     HBONE
zeta-local         test-monitoring-collector-local-7ff997447f-wjp5w             10.244.1.28 zeta-local-worker        None     HBONE
zeta-local         testdriver-6f8dfcdb98-qlj26                                  10.244.1.25 zeta-local-worker        None     HBONE
zeta-local         testfachdienst-5bd688cdc5-vt2cv                              10.244.1.19 zeta-local-worker        None     HBONE
zeta-local         tiger-proxy-bbf4ccbbf-w292g                                  10.244.1.23 zeta-local-worker        None     HBONE
zeta-local         zeta-testenv-local-nginx-ingress-controller-867757f4d8-wv2db 10.244.1.12 zeta-local-worker        None     HBONE
zeta-local         zeta-testenv-local-tiger-testsuite-79f555b6c8-mcn68          10.244.1.21 zeta-local-worker        None     HBONE
```

#### mTLS-Durchsetzung über PeerAuthentication

Der Ambient Mode allein sorgt zunächst nur dafür, dass mTLS zwischen den Pods
_verwendet_ wird, wo es möglich ist. Damit mTLS auch _erzwungen_ wird, stellt
das ZETA-Guard-Helm-Chart über den Value `global.istio.enabled`
(Standard: `false`) drei [Istio-PeerAuthentication-Ressourcen][IstioPeerAuth]
bereit:

```yaml
global:
    istio:
        enabled: true
```

| Ressource                  | Geltungsbereich                                                            | mTLS-Modus                                            |
|----------------------------|----------------------------------------------------------------------------|-------------------------------------------------------|
| `strict`                   | gesamter Namespace                                                         | `STRICT`                                              |
| `keycloak-db`              | keycloak-db (Selektor `cnpg.io/cluster: keycloak-db`)                      | `STRICT`, Ports `5432` und `8000` jedoch `PERMISSIVE` |
| `nginx-ingress-permissive` | Ingress-Controller-Pods (Selektor `app.kubernetes.io/name: nginx-ingress`) | `PERMISSIVE`                                          |

Die drei Ressourcen erfüllen folgende Zwecke:

* `strict` erzwingt mTLS für die gesamte Service-zu-Service-Kommunikation der
  ZETA-Guard-Komponenten im Namespace.
* `keycloak-db` lockert diese Vorgabe gezielt für die Pods der Datenbank:
  Auf Port `5432` ist Nicht-mTLS-Kommunikation für die Datenbank-Replikation
  zwischen den PostgreSQL-Instanzen erlaubt, auf Port `8000` für die
  Kommunikation des CloudNativePG-Operators mit den Datenbank-Pods (der
  Operator läuft außerhalb des Namespace und damit außerhalb des Mesh). Diese
  Ressource wird nur bei `databaseMode: cloudnative` erzeugt.
* `nginx-ingress-permissive` erlaubt dem mitgelieferten Ingress-Controller,
  Nicht-mTLS-Verbindungen von außerhalb des Mesh anzunehmen. Das betrifft die
  TLS-Verbindungen der Clients bzw. Browser, die kein Istio-mTLS sprechen.
  Diese Ressource wird nur bei aktiviertem `nginxIngressEnabled` erzeugt.

Wird ein eigener Ingress-Controller oder eine externe Datenbank verwendet,
müssen entsprechende PeerAuthentication-Ausnahmen selbst bereitgestellt werden.

### 9. mTLS zum Resource Server ohne Service Mesh

Wird ein Service Mesh eingesetzt
(siehe [Abschnitt 8](#8-service-mesh-konfigurieren)), sichert dieses die
Verbindung vom PEP zum Resource Server transparent per mTLS ab. Ohne Service
Mesh kann der PEP (nginx) die mTLS-Verbindung selbst aufbauen:
Er präsentiert dem Resource Server ein Client-Zertifikat und prüft dessen
Server-Zertifikat gegen einen vom Betreiber bereitgestellten Truststore.

Dafür sind zwei Schritte erforderlich:

1. **Schlüsselmaterial in den PEP-Pod mounten** — über die Values
   `pepproxy.extraVolumes` und `pepproxy.extraVolumeMounts`. Legen Sie zunächst
   ein Kubernetes-Secret mit dem Client-Zertifikat, dem privaten Schlüssel und
   der CA an, gegen die das Server-Zertifikat des Resource Servers geprüft wird
   (alle im PEM-Format):

   ```sh
   kubectl create secret generic pep-fachdienst-mtls \
       --from-file=tls.crt=client.crt \
       --from-file=tls.key=client.key \
       --from-file=ca.crt=fachdienst-ca.crt
   ```

2. **`proxy_ssl_*`-Direktiven je Location ergänzen** — über das Feld
   `extraConfig` der betroffenen `proxyLocations`-Einträge (siehe
   [Abschnitt 7](#7-policy-enforcement-point-nginx-konfigurieren)). Für
   `https`-Upstreams setzt das Chart `proxy_ssl_server_name` und
   `proxy_ssl_name` bereits automatisch.

Vollständiges Beispiel:

```yaml
pepproxy:
    nginxConf:
        proxyLocations:
            -   path: /pep
                upstream: https://fachdienst
                extraConfig: |
                    proxy_ssl_certificate /etc/nginx/fachdienst-client/tls.crt;
                    proxy_ssl_certificate_key /etc/nginx/fachdienst-client/tls.key;
                    proxy_ssl_trusted_certificate /etc/nginx/fachdienst-client/ca.crt;
                    proxy_ssl_verify on;
    extraVolumes:
        -   name: fachdienst-mtls
            secret:
                secretName: pep-fachdienst-mtls
    extraVolumeMounts:
        -   name: fachdienst-mtls
            mountPath: /etc/nginx/fachdienst-client
            readOnly: true
```

Das Client-Zertifikat des PEP muss von einer CA signiert sein, der der Resource
Server vertraut; umgekehrt muss `ca.crt` die CA des Server-Zertifikats enthalten
(`proxy_ssl_verify on;` lehnt sonst jede Verbindung ab). Nutzen mehrere
`proxyLocations`-Einträge denselben Upstream, kann der `extraConfig`-Block per
YAML-Anchor wiederverwendet werden.

Zur Verifikation: Nach dem Deployment muss ein Request über den PEP beim
Resource Server ankommen, während direkte Requests ohne Client-Zertifikat vom
Resource Server abgelehnt werden. Fehler beim TLS-Handshake zum Upstream
erscheinen im Error-Log des PEP-Pods (`kubectl logs <pep-pod>`).

### 10. Besonderheiten VAU und Keycloak-Datenbank

Für den Betrieb des Authservers innerhalb einer VAU gelten besondere
Sicherheitsanforderungen für den Betrieb der zugehörigen Datenbank, sofern diese
NICHT innerhalb der VAU betrieben wird. Alle sicherheitsrelevanten Daten, die der
Authserver in der Datenbank persistiert, dürfen die VAU nur verschlüsselt
verlassen. Zusätzlich findet eine Integritätsprüfung auf dem Datenbestand statt,
um Manipulationen zu erkennen und zu melden.

Die Verschlüsselung und Integritätsprüfung ist über mehrere Properties
feingranular einstellbar:

```yaml
...
authserver:
  dbEnc:
    enabled: true
    columnEncryptionEnabled: true
    integrityChecksEnabled: true
    integrityRowChecksEnabled: true
    integrityTableChecksEnabled: true
    periodicRowChecksEnabled: false
    lockdownOnError: false
    shutdownOnError: false
    automaticCryptoUpdatesEnabled: true  # Verfahren A der Schlüsselrotation
    bootstrapInterval: "PT30S"
    bootstrapAttempts: 15
    keychainFileName: "/keychainData/keychain"
    # Nur während einer Schlüsselrotation, siehe
    # „Wie Sie die Schlüssel der VAU-Datenbank rotieren“:
    # futureKeychainFileName: "/keychainData/keychain-2026-10"
    # previousKeychainFileName: "/keychainData/keychain"
    keychainGenerator:
      extraVolumeMounts:
        - name: spree-keychain
          mountPath: /keychainData
  hsm:
    enabled: true
    endpoint: "<hsm-proxy>:50051"
    dbEnc:
      keyId: "<KEK-ID>"
  container:
    extraVolumeMounts:
      - name: spree-keychain
        mountPath: /keychainData
        readOnly: true
  extraVolumes:
    - name: spree-keychain
      secret:
        secretName: "zeta-authserver-dbenc"
        items:
          - key: keychainFile
            path: keychain
          # Während einer Schlüsselrotation: eigener Key pro Keychain
          # - key: keychainFile-2026-10
          #   path: keychain-2026-10
...
```

Dabei sind für den VAU Betrieb mit VAU-externer Datenbank folgender Wert
verbindlich (Mit ZETA Guard Version >=2.0.0 entfallen die anderen Values):

```yaml
dbEnc:
  enabled: true
```

| Property                                               | Bedeutung                                                                                                                                                                                                                       | Standard |
|--------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------|
| `authserver.dbEnc.enabled`                             | Generelles Aktivieren der Verschlüsselung und Integritätsprüfung                                                                                                                                                                | `false`  |
| `authserver.dbEnc.columnEncryptionEnabled`             | **Security, nicht anpassen ohne direkte Anweisung.** Spaltenweise Verschlüsselung aktivieren                                                                                                                                    | `true`   |
| `authserver.dbEnc.integrityChecksEnabled`              | **Security, nicht anpassen ohne direkte Anweisung.** Generelle Aktivierung der Integritätsprüfungen                                                                                                                             | `true`   |
| `authserver.dbEnc.integrityRowChecksEnabled`           | **Security, nicht anpassen ohne direkte Anweisung.** Aktivierung Integritätsprüfung auf Datenbank-Zeilenebene                                                                                                                   | `true`   |
| `authserver.dbEnc.integrityTableChecksEnabled`         | **Security, nicht anpassen ohne direkte Anweisung.** Aktivierung Integritätsprüfung auf Tabellenebene                                                                                                                           | `true`   |
| `authserver.dbEnc.periodicRowChecksEnabled`            | **Security, nicht anpassen ohne direkte Anweisung.** Aktivierung der periodischen Integritätsprüfung auf Datenbank-Zeilenebene. Bei Deaktivierung findet die Integritätsprüfung immer noch beim direkten Zugriff statt.         | `false`  |
| `authserver.dbEnc.lockdownOnError`                     | **Security, nicht anpassen ohne direkte Anweisung.** Aktivierung des internen Fehlerstates innerhalb des Authservers, der weitere Anfragen abweist. <br> Bei Deaktivierung werden alle Anfragen weiterhin versucht zu bedienen. | `false`  |
| `authserver.dbEnc.shutdownOnError`                     | **Security, nicht anpassen ohne direkte Anweisung.** Aktivieren des automatischen Herunterfahrens des Authservers, wenn Integritätsprüfungen fehlschlagen.                                                                      | `false`  |
| `authserver.dbEnc.automaticCryptoUpdatesEnabled`       | Automatischer Start der Umschlüsselung nach einem Keychain-Wechsel, siehe [Wie Sie die Schlüssel der VAU-Datenbank rotieren](Wie_Sie_die_Schlüssel_der_VAU-Datenbank_rotieren.md)                                               | `false`  |
| `authserver.dbEnc.bootstrapInterval`                   | Intervall, in dem der Authserver prüft, ob eine Initialisierung der Datenbank notwendig ist, und gegebenenfalls die Initialisierung startet                                                                                     | `PT30S`  |
| `authserver.dbEnc.bootstrapAttempts`                   | Anzahl der Versuche, die Initialisierung der Datenbank zu starten                                                                                                                                                               | `15`     |
| `authserver.dbEnc.keychainFileName`                    | Pfad zur aktiven Keychain-Datei im Container                                                                                                                                                                                    | `""`     |
| `authserver.dbEnc.futureKeychainFileName`              | Pfad zur angekündigten Keychain-Datei; nur während einer Schlüsselrotation                                                                                                                                                      | `""`     |
| `authserver.dbEnc.previousKeychainFileName`            | Pfad zur abgelösten Keychain-Datei; nur während einer Schlüsselrotation                                                                                                                                                         | `""`     |
| `authserver.dbEnc.keychainGenerator.extraVolumeMounts` | Zusätzliche Volume-Mounts für den Keychain-Generator (Einhängen der Keychain-Datei)                                                                                                                                             | `[]`     |
| `authserver.hsm.dbEnc.keyId`                           | ID des KEK im HSM, mit dem die Keychain verschlüsselt ist                                                                                                                                                                       | `""`     |
| `authserver.container.extraVolumeMounts`               | Zusätzliche Volume-Mounts des Authserver-Containers; hier für das Einhängen der Keychain-Datei                                                                                                                                  | `[]`     |
| `authserver.extraVolumes`                              | Zusätzliche `volumes`-Einträge des Authserver-Pods (Kubernetes-Syntax, z. B. Secret-Volumes); hier für die Bereitstellung der Keychain-Datei                                                                                    | `[]`     |

#### Keychain-Secrets bereitstellen

Die im Beispiel referenzierten Secrets müssen vor der Installation oder einer
Änderung im Deployment-Namespace vorhanden sein und eine Keychain-Datei
enthalten. Beispiel für Key `keychainFile`:

```bash
kubectl create secret generic zeta-authserver-dbenc \
  --from-file=keychainFile=/path/to/keychain \
  --namespace NAMESPACE
```

Die Keychain-Datei erzeugen Sie mit dem Keychain-Generator, wie in
[Wie Sie die Schlüssel der VAU-Datenbank rotieren, Schritt 1](Wie_Sie_die_Schlüssel_der_VAU-Datenbank_rotieren.md#schritt-1-neue-keychain-erzeugen)
beschrieben.

Folgende Values müssen dabei zusammenpassen:

1. `authserver.extraVolumes` bindet das Secret als Volume ein und bildet über
   `items` den Secret-Key `keychainFile` auf den Dateinamen `keychain` ab.
2. `authserver.container.extraVolumeMounts` und
   `authserver.dbEnc.keychainGenerator.extraVolumeMounts` hängen dasselbe
   Volume im Authserver-Container und im Keychain-Generator unter demselben
   `mountPath` ein — im Beispiel `/keychainData`.
3. `authserver.dbEnc.keychainFileName` verweist auf den daraus resultierenden
   Pfad, im Beispiel also `/keychainData/keychain`.

Weichen Mount-Pfad, Dateiname und `keychainFileName` voneinander ab, findet der
Authserver die Keychain nicht und die Initialisierung der Datenbank schlägt
fehl.

Der Keychain-Generator-Init-Container mountet dasselbe Volume und verarbeitet
die Keychain-Datei mit dem HSM-KEK aus `authserver.hsm.dbEnc.keyId`. Er legt das
Secret **nicht** an: Das Volume ist ein Secret-Volume und damit read-only. Es
gibt also nur diesen einen Ablauf — Secret vorab anlegen, Init-Container
verwendet es. Auch in einer HSM-gestützten Umgebung (VAU, Lasttest) entsteht das
Secret nicht automatisch.

> **KEK-Stabilität:** Keychain-Secret und HSM-KEK gehören zusammen. Geht der
> KEK verloren oder wird er ohne Rotation ausgetauscht, ist die bestehende
> verschlüsselte Datenbank mit dem vorhandenen Keychain-Secret nicht mehr lesbar
> und der Authserver bricht mit `ERROR_DECRYPTION` ab. Tauschen Sie Keychain und
> KEK deshalb nur über eine
> [Schlüsselrotation](Wie_Sie_die_Schlüssel_der_VAU-Datenbank_rotieren.md) aus.

#### Schlüsselrotation

Die Schlüssel der VAU-Datenbank dürfen nur begrenzt lange verwendet werden.
Keychain und KEK lassen sich im laufenden Betrieb austauschen. Das SIP
verschlüsselt dabei alle Daten neu und berechnet die Integritätsprüfsummen neu.
Den Ablauf beschreibt
[Wie Sie die Schlüssel der VAU-Datenbank rotieren](Wie_Sie_die_Schlüssel_der_VAU-Datenbank_rotieren.md).

#### Verwandte Dokumentation

* [Wie Sie die Schlüssel der VAU-Datenbank rotieren](Wie_Sie_die_Schlüssel_der_VAU-Datenbank_rotieren.md)
* [Konfiguration einer VAU mit verschlüsselter Datenbank](../Referenzen/Konfiguration_VAU.md)
* [Helm-Chart-Referenz – Spree integrity provider (VAU)](../Referenzen/Referenz_des_Helm_Charts.md#spree-integrity-provider-vau)
* [Sicherheitsanforderungen an den Betreiber des ZETA-Guard – Betrieb des Authservers in einer VAU-basierten Umgebung](../SicherheitsanforderungenZETAGuardBetreiber.md#betrieb-des-authservers-in-einer-vau-basierten-umgebung)
* [Wie Sie eine VAU-Umgebung für Last- und Performance-Tests aufsetzen](Wie_Sie_eine_VAU_Umgebung_für_Lasttests_aufsetzen.md) — vollständige HSM-gestützte Beispielumgebung, in der dieses Secret zusammen mit dem KEK `vau-db-kek-v1` verwendet wird

### 11. Externer Infinispan für horizontale Skalierung des Authservers

In der Defaultkonfiguration synchronisieren sich die Authserver-/Keycloak-Instanzen
über eingebettete Infinispan-Instanzen.
Für Clusterszenarien mit einer hohen Anzahl von Keycloak-Instanzen (z. B. im Kontext von PoPP)
ist für die Synchronisierung der Keycloaks ein externer Infinispan
vorgesehen. Dieser lässt sich wie folgt konfigurativ aktivieren:

> **Herkunft der Komponente:** Der Infinispan-Pod selbst wird nicht vom
> `zeta-guard`-Chart erzeugt, sondern vom eigenständigen Subchart
> `infinispan-external`. Dieses Subchart ist eine Dependency des
> Umbrella-Charts (Testumgebung `zeta-testenv`, aktivierbar über den Helm-Tag
> `infinispan-external`) und **nicht** des `zeta-guard`-Charts. Wenn Sie
> ausschließlich das `zeta-guard`-Chart installieren, bewirkt
> `global.infinispanExternal.enabled: true` daher nur, dass die
> Keycloak-Instanzen auf den „clusterless“-Modus umgestellt und auf einen
> Remote-Cache verwiesen werden — es wird kein Infinispan deployt. In diesem
> Fall müssen Sie über `global.infinispanExternal.remote.host` und
> `global.infinispanExternal.remote.port` auf eine selbst betriebene
> Infinispan-Instanz zeigen (siehe unten), sonst laufen die Keycloaks ins Leere.

```yaml
global:
...
  infinispanExternal:
    enabled: true
    replicaCount: 3
    admin:
      username: admin
      password: password
    hsm:
      enabled: true
      endpoint: "hsm-sim:50051"
      keyId: "infinispan.p256"
      caCert: |
        -----BEGIN CERTIFICATE-----
        <YOUR HSM CA CERTIFICATE HERE>
        -----END CERTIFICATE-----
```

Damit wird — sofern das Subchart `infinispan-external` Teil des Deployments ist —
sowohl ein eigener Infinispan-Pod gestartet als auch die Keycloak-Instanzen
für den „clusterless“-Modus konfiguriert, der den externen Infinispan verwendet.

| Property                                     | Bedeutung                                                                                                                      | Standard        |
|----------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------|-----------------|
| `global.infinispanExternal.enabled`          | Externen Infinispan aktivieren und die Keycloak-Instanzen auf den „clusterless“-Modus umstellen                                | `false`         |
| `global.infinispanExternal.replicaCount`     | Anzahl der Infinispan-Pods (nur wirksam, wenn das Subchart `infinispan-external` den Infinispan selbst deployt)                | `3`             |
| `global.infinispanExternal.remote.host`      | Hostname/Service einer selbst betriebenen Infinispan-Instanz, zu der sich die Keycloaks verbinden                              | leer            |
| `global.infinispanExternal.remote.port`      | Port dieser Instanz (Infinispan-Hotrod/REST-Port, üblicherweise `11222`)                                                       | leer            |
| `global.infinispanExternal.admin.username`   | Benutzername des Infinispan-Administrators                                                                                     | `please set me` |
| `global.infinispanExternal.admin.password`   | Passwort des Infinispan-Administrators                                                                                         | `please set me` |
| `global.infinispanExternal.admin.secretName` | Name eines bereits vorhandenen Secrets mit den Schlüsseln `username`/`password`; ist er gesetzt, legt das Chart kein Secret an | leer            |

#### Betriebsmodi: mitgeliefertes oder eigenständig betriebenes Infinispan

Die Werte `remote.host` und `remote.port` entscheiden, welcher der beiden Modi greift:

* **Beide Werte leer (Default):** Das Subchart `infinispan-external` deployt
  Infinispan im Cluster, und die Keycloak-Instanzen verbinden sich gegen den
  chart-internen Service `infinispan:11222`. Voraussetzung ist, dass das Subchart
  Teil der Installation ist (siehe Hinweis zur Herkunft der Komponente oben).
* **Beide Werte gesetzt:** Es wird kein Infinispan-Deployment erzeugt. Die
  Keycloak-Instanzen verbinden sich stattdessen gegen die angegebene Adresse; für
  Deployment, Skalierung und Betrieb dieser Instanz sind Sie selbst verantwortlich.
  Dies ist der Modus, den Sie bei einer reinen `zeta-guard`-Installation verwenden.

```yaml
global:
  infinispanExternal:
    enabled: true
    remote:
      host: infinispan.infinispan.svc.cluster.local
      port: 11222
    admin:
      secretName: infinispan-admin
```

> **Hinweis:** `remote.host` und `remote.port` wirken nur gemeinsam. Ist nur einer
> der beiden Werte gesetzt, fällt das Chart auf `infinispan:11222` zurück — und
> damit auf einen Service, der ohne mitgeliefertes Subchart nicht existiert.

Die Values unter `global.infinispanExternal.hsm.*` binden das TLS-Schlüsselmaterial
von Infinispan an den HSM-Proxy an. Sie sind mit Standardwerten im Unterabschnitt
„HSM-Konfiguration“ der
[Helm-Chart-Referenz – Infinispan](../Referenzen/Referenz_des_Helm_Charts.md#infinispan)
beschrieben, ebenso die übrigen Values des Infinispan-Deployments (Image,
ServiceAccount, PodDisruptionBudget, Security Contexts, JVM-Optionen).

> **Wichtig:** Die Werte unter `admin` sind im Beispiel Platzhalter
> (`password: password`). Legen Sie für Produktivumgebungen eigene Zugangsdaten
> fest und halten Sie diese nicht im Klartext in der Values-Datei, sondern
> verwalten Sie sie über ein Kubernetes-Secret bzw. das Secret-Management Ihres
> Konfigurationsmanagements (siehe [Empfehlungen für das
> Konfigurationsmanagement](#empfehlungen-für-das-konfigurationsmanagement)).

#### Verwandte Dokumentation

* [Helm-Chart-Referenz – Infinispan](../Referenzen/Referenz_des_Helm_Charts.md#infinispan)
* [Wie Sie externen Infinispan konfigurieren](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_use_external_infinispan.md)
* [Wie Sie Ressourcen für ZETA-Guard-Pods verwalten – Infinispan](Wie_Sie_Ressourcen_für_ZETA_Guard_Pods_verwalten.md#infinispan)

## Querschnittliche Konzepte

* [Wie Sie eine eigene OCI-Registry verwenden](Wie_Sie_eine_eigene_OCI_Registry_verwenden.md)
* [Wie Sie Ressourcen für ZETA-Guard-Pods verwalten](Wie_Sie_Ressourcen_für_ZETA_Guard_Pods_verwalten.md)
* [Helm-Chart-Referenz](../Referenzen/Referenz_des_Helm_Charts.md) —
  ServiceAccounts, PodDisruptionBudgets, Security Contexts, Probes und weitere
  Values

[K8s Ingress]: https://kubernetes.io/docs/concepts/services-networking/ingress/

[K8s Ingress Controllers]: https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/

[K8s Network Policies]: https://kubernetes.io/docs/concepts/services-networking/network-policies/

[IstioPeerAuth]: https://istio.io/latest/docs/reference/config/security/peer_authentication/

[KyclkCnfg]:    https://www.keycloak.org/server/configuration

[KyclkDtbs]:    https://www.keycloak.org/server/db

[KyclkHlth]:    https://www.keycloak.org/observability/health

[KyclkK8s]:     https://www.keycloak.org/getting-started/getting-started-kube

[OPAcnfg]:          https://www.openpolicyagent.org/docs/configuration

[OPAdplymnt]:       https://www.openpolicyagent.org/docs/deploy

[OPAdplymntK8s]:    https://www.openpolicyagent.org/docs/deploy/k8s

[OPAmntrg]:         https://www.openpolicyagent.org/docs/monitoring#opentelemetry

[OPAprvcy]:         https://www.openpolicyagent.org/docs/privacy

[OPAscrty]:         https://www.openpolicyagent.org/docs/security

[OTelColChrt]:  https://opentelemetry.io/docs/platforms/kubernetes/helm/collector/

[OTelColCnfg]:  https://opentelemetry.io/docs/collector/configuration/

[OTelK8s]:      https://opentelemetry.io/docs/platforms/kubernetes/

[OTelO]:        https://opentelemetry.io/docs/platforms/kubernetes/operator/

[OTelOChrt]:    https://opentelemetry.io/docs/platforms/kubernetes/helm/operator/

[Pstgrs17]: https://www.postgresql.org/docs/17/admin.html

[PstgrsOp]: https://cloudnative-pg.io/documentation/

[ZGchrtNGNX]:   https://github.com/gematik/zeta-guard-helm/tree/main/charts/zeta-guard/templates/pep-proxy.yaml

[ZGchrtOPA]:    https://github.com/gematik/zeta-guard-helm/tree/main/charts/zeta-guard/templates/opa-deployment.yaml

[ZGchrtHelm]:   https://github.com/gematik/zeta-guard-helm/tree/main/charts/zeta-guard

[ZGchrtTf]:     https://github.com/gematik/zeta-guard-helm/tree/main/terraform

[ZGclusterTf]:    https://github.com/gematik/zeta-guard-terraform/
