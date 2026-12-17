# Wie der Telemetriedaten-Service funktioniert

Der Telemetriedaten-Service ist
ein [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/).

## OpenTelemetry-Collector-Distribution

Der Telemetriedaten-Service ist eine für ZETA-Guard maßgeschneiderte
Distribution des OpenTelemetry Collectors. Sie besitzt einen Receiver, der
Decision Logs und Status Updates des Open Policy Agent in Logs umwandeln kann.
Dieser Receiver ist nicht Teil einer offiziellen Distribution von OpenTelemetry.

## Datenfluss und -verarbeitung innerhalb des Telemetriedaten-Services

Der Collector ist mit folgenden Pipelines vorkonfiguriert:

* `logs/dienst_hersteller`
* `logs/ti_sim`
* `logs/ti_siem`
* `metrics/dienst_hersteller`
* `metrics/ti_sim`
* `metrics/ti_siem`
* `traces/dienst_hersteller`
* `traces/ti_sim`
* `traces/ti_siem`

Die Pipelines sind unabhängig und nicht mit Connectoren verbunden.

### Zweck und Konfigurierbarkeit der Pipelines

Neue Pipelines hinzuzufügen oder vorkonfigurierte Pipelines zu entfernen ist
nicht vorgesehen. Ebenso ist das Verändern oder Entfernen von Prozessoren nicht
vorgesehen. Die übrige Konfiguration des Telemetriedaten-Services erfolgt über
das Hinzufügen neuer Receiver und Exporter.

Der Dienst-Hersteller ist für den Anschluss des Resource Servers an den
Telemetriedaten-Service verantwortlich und darf bei Bedarf zusätzliche
Receiver in alle Pipelines einbauen.

Für den Anschluss eigener Observability-Backends muss der Dienst-Hersteller
eigene Exporter in die `*/dienst_hersteller`-Pipelines einbauen.

Der Versand von Telemetrie an den gematik-Telemetriedaten-Empfänger und das
gematik-TI-SIEM erfolgt durch die Pipelines `*/ti_siem` bzw. `*/ti_sim`.

### Prozessoren / Signalverarbeitung in den Pipelines

Jede dieser Pipelines verwendet die Prozessoren `memory_limiter`, `filter`,
`transform`, `batch` und `redaction`; die Traces-Pipelines enthalten zusätzlich
`attributes`. Der `redaction`-Prozessor schwärzt in Attributen und
Log-Inhalten Werte, die bekannten Mustern entsprechen – u. a. Tokens,
E-Mail-Adressen, Schlüssel, Zertifikate und Zugangsdaten –, während der
`filter`-Prozessor Signale für den beabsichtigten Empfänger filtert. KVNR,
Telematik-ID und IP-Adressen erkennt der `redaction`-Prozessor nicht; die
Client-ID (`app.installation.id`) ist bewusst ausgenommen. Welche
personenbezogenen Daten dadurch an welchen Empfänger gehen, beschreibt
[Informationsobjekte – Telemetriedaten und Logs an die gematik](../Referenzen/Informationsobjekte.md#g-16-telemetriedaten-und-logs-an-die-gematik). Eine
Konfiguration der Prozessoren durch den Dienst-Hersteller ist nicht vorgesehen;
insbesondere darf der `redaction`-Prozessor nicht verändert werden.

Die `*/dienst_hersteller`-Pipelines enthalten zusätzlich die Prozessoren
`filter/dienst_hersteller` und `transform/dienst_hersteller`. Sie entfernen
Signale, die ausschließlich der Sicherheitsüberwachung dienen — alle
Security-Events (Event-Namen `zeta.authn.*` und `zeta.attack_detected`), das
HTTP-Access-Log des Authorization Servers, OPA Decision-Logs, die Metriken `attack.detection.*` und
`zeta_guard_kpi.*` sowie die Span-Attribute `app.installation.id`, `client.address`, `http.client_ip`, `user.roles`, `user_agent.original`, `http.user_agent`, `product.id`, `product.version`, `ipAddress`, `kc.clientId`, `kc.userId`, `kc.details.client_assertion_*`, `zeta.client.id` und `zeta.client.ip` (an Spans und Span-Events). Diese Logs
und Metriken erreichen das Observability-Backend des Dienst-Herstellers nicht;
sie werden ausschließlich an TI-SIEM bzw. TI-SIM übermittelt (A_28960). Für
Traces gilt das nur eingeschränkt: Die Pipeline verwirft die internen Spans des
PEP und Spans mit `attackDetection.capecId`, weitere Traces bleiben ungefiltert,
siehe
[Informationsobjekte – Security-Events und Angriffserkennung](../Referenzen/Informationsobjekte.md#g-14-security-events-und-angriffserkennung).

Weitere Prozessoren entfernen keine Signale, sondern vereinheitlichen deren
Inhalt: `attributes/semantic_conventions_migration` ergänzt an den Spans des PEP die
aktuellen Attributnamen der Semantic Conventions (u. a. `http.request.method`
und `http.response.status_code`), `transform/keycloak_oauth_grant` ergänzt an
den Spans der `traces/dienst_hersteller`-Pipeline eine Kennzeichnung des
OAuth-Grant-Typs für Token-Exchange und Refresh, und `transform/error_body`
übernimmt in den Logs den Fehlertext aus dem Attribut `error` in den
Log-Inhalt, wenn dieser leer ist.

Damit keine Profilbildung möglich ist (A_27260, A_25744), enthalten außerdem alle
drei `traces/*`-Pipelines den Prozessor `transform/strip_request_target`. Er setzt
an den SERVER-Spans des PEP `url.path` und `url.query` auf `REDACTED` (die Semantic
Conventions sehen `url.path` als Pflichtattribut vor und das Schwärzen sensibler Inhalte
vor) und entfernt `http.target`, `url.full` und `http.url`, sodass nur die Route
(`http.route`, der Name der nginx-Location) übrig bleibt. Der PEP-Span der entschlüsselten inneren ASL-Anfrage trägt ebenfalls keinen
Pfad. Die Pipelines `logs/ti_sim` und `logs/dienst_hersteller` enthalten den
Prozessor `transform/redact_nginx_request_target`; er schwärzt in nginx-Fehlermeldungen
die Anfragezeile (`request:`), die Upstream-URL (`upstream:`) und den `referrer:`.
In `logs/dienst_hersteller` schwärzt `transform/redact_access_request_target` außerdem ein Ziel der Anfragezeile
in den Access-Logs des PEP (`"GET <redacted> HTTP/1.1"`); der PEP schreibt im Access-Log kein Ziel (`"GET - HTTP/1.1"`),
der Prozessor bleibt als zweite Absicherung. `transform/redact_nginx_client_address` schwärzt dort in nginx-Fehlermeldungen
die Client-IP-Adresse (`client:`); in `logs/ti_sim` bleibt sie erhalten (A_28783).
Auch diese Prozessoren dürfen nicht verändert oder entfernt werden.

## Resilienz

Die beiden an die gematik sendenden Exporter (`otlp_grpc/ti_siem` und
`otlp_grpc/ti_sim`) verwenden eine
[Sending Queue](https://opentelemetry.io/docs/collector/resiliency/#sending-queue-in-memory-buffering),
die über die `file_storage`-Extension in einem PersistentVolumeClaim
persistiert wird — angenommene Telemetrie übersteht damit einen Pod-Neustart.
Alle übrigen Exporter puffern nur im Speicher. Größe, AccessModes und
StorageClass des PVC sind konfigurierbar (siehe
[Wie Sie ZETA-Guard in Kubernetes konfigurieren](../Anleitungen/Wie_Sie_ZETA_Guard_in_Kubernetes_konfigurieren.md)).
Eine Message-Queue wie Kafka ist nicht vorgesehen.
