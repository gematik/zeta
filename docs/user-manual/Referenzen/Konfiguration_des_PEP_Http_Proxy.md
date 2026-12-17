# PEP-Konfiguration

## Inhaltsverzeichnis

- [Übersicht](#übersicht)
- [libngx_pep.so](#libngx_pepso)
  - [Header-Behandlung und `proxy_headers.conf`](#header-behandlung-und-proxy_headersconf)
  - [Inhalt des `ZETA-User-Info`-Headers](#inhalt-des-zeta-user-info-headers)
  - [Konfigurationsparameter (PEP-Basis)](#konfigurationsparameter-pep-basis)
  - [Konfigurationsparameter (ASL)](#konfigurationsparameter-asl)

## Übersicht

Der PEP ist über einen nginx mit dem ZETA-spezifischen Plugin `libngx_pep.so`
umgesetzt.

## libngx_pep.so

Beispielkonfiguration:

```nginx
worker_processes  auto;

load_module modules/libngx_pep.so;

error_log  /dev/stdout debug;
pid        /run/nginx.pid;


events {
    worker_connections 16384;
    multi_accept       on;
    use                epoll;
}

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;

    log_format  main  '$remote_addr - $remote_user [$time_local] "$request" '
                      '$status $body_bytes_sent "$http_referer" '
                      '"$http_user_agent" "$http_x_forwarded_for"';

    access_log  /dev/stdout  main;

    sendfile    on;
    aio         threads;
    aio_write   on;
    tcp_nopush  on;

    keepalive_timeout  65;

    gzip  on;

    pep_pdp_issuer https://my.zeta.service.de/auth/realms/zeta-guard;
    # Geburtsdatum im ZETA-User-Info-Header, Standardwert 1900-01-01 (Interimslösung)
    # pep_user_info_birthdate 1900-01-01;
    # optional http client config, defaults:
    # pep_http_client_connect_timeout 2; # s
    # pep_http_client_timeout 10; # s
    # pep_http_client_accept_invalid_certs off;

    server {
        listen 80;
        server_name  pep-proxy-svc;

        # Einmal serverweit einbinden: setzt die vom PEP kontrollierten ZETA-*-Header und
        # verwirft client-gesetzte Kopien davon. Alle Locations erben dies automatisch
        # (siehe Abschnitt "Header-Behandlung und proxy_headers.conf").
        include           proxy_headers.conf;

        location / {
            proxy_pass        https://testfachdienst;
            # potentially useful for some test installations
            # proxy_ssl_verify  off;
        }
        location /pep_secured/ {
            proxy_pass        https://testfachdienst/;

            pep               on;

            # Erbt proxy_headers.conf aus dem server-Block. Ein eigenes
            # `include proxy_headers.conf;` ist hier NUR nötig, wenn diese Location eigene
            # proxy_set_header-Direktiven deklariert (z. B. WebSocket-Upgrade) — dann greift
            # nginx' nicht-additive Vererbung (siehe Abschnitt unten).

            # pep_require_aud      "account other"; # optional, space-separated set, ALL must be present
            # pep_require_scope    "openid profile email"; # optional, space-separated set, ALL must be present
            # pep_leeway           60; # s
            # pep_require_popp     on;        # optional, requires and validates PoPP-Token
            # pep_popp_validity    quarter;   # optional, quarter (Standard) or fixed duration (e.g. 1d, 86400)

            # potentially useful for some test installations
            # proxy_ssl_verify  off;

            # …you can use any standard nginx directive here as well…
        }
    }
}
```

Die obige Beispielkonfiguration ist eine minimale Konfiguration, die den
Testfachdienst (https://testfachdienst/) unter den beiden Pfaden `/` und
`/pep_secured/` bereitstellt.

Wichtig ist, dass am Anfang das PEP-Plugin geladen wird via
`load_module modules/libngx_pep.so;`.

Der Zugriff über `/` erfolgt dabei wie über einen industrieüblichen Reverse
Proxy ohne nennenswerte Besonderheiten.

Der Zugriff über `/pep_secured/` ist hierbei über die Direktive `pep on;` so
gestaltet, dass PEP-spezifisches Verhalten eingeschaltet wird.
Damit dies funktioniert, ist insbesondere die Direktive
`pep_pdp_issuer https://my.zeta.service.de/auth/realms/zeta-guard;` wichtig, die die
Verbindung zum PDP herstellt.

### Header-Behandlung und `proxy_headers.conf`

`proxy_headers.conf` steuert sämtliche Header-Manipulation an der Upstream-Grenze.
Die Datei wird mit dem PEP-Image unter `/etc/nginx/proxy_headers.conf` ausgeliefert.

**Empfehlung — einmal serverweit einbinden:** Setzen Sie `include proxy_headers.conf;`
einmal im `server`-Block. Alle Locations erben es dann automatisch, sodass jede
PEP-geschützte `proxy_pass`-Location die Header-Behandlung erhält, ohne dass Sie das
Include pro Location wiederholen müssen. Inhaltlich bewirkt die Datei:

- **Credentials `Authorization`, `dpop` und `popp` werden weitergereicht:** Diese
  Header authentisieren den Aufrufer gegenüber dem PEP, werden aber zur Erfüllung
  von A_25669-01 unverändert an den Upstream weitergegeben — der Fachdienst kann
  Access-Token, DPoP-Proof und PoPP-Token damit selbst auswerten. Frühere
  PEP-Versionen haben diese Header an der Upstream-Grenze entfernt; die
  entsprechenden `proxy_set_header`-Zeilen sind in `proxy_headers.conf`
  auskommentiert. Eine PEP-Direktive zur Steuerung dieses Verhaltens gibt es
  nicht.
- **ZETA-\* Header — der PEP ist die alleinige Quelle (A_25669-01):**
  `ZETA-User-Info`, `ZETA-Client-Data` und `ZETA-PoPP-Token-Content` werden
  ausschließlich vom PEP gesetzt; eine vom Client mitgeschickte Kopie dieser
  Header wird verworfen (überschrieben), nicht durchgereicht. `ZETA-Client-Data`
  wird nur dann gesetzt, wenn `pep_forward_client_data on;` konfiguriert ist;
  `ZETA-PoPP-Token-Content` nur, wenn ein PoPP-Token validiert wurde.
- **`Forwarded` (RFC 7239, A_28439):** Der PEP aktualisiert den `Forwarded`-Header
  und hängt sein eigenes Element an (`by=_zetapep`, `for`, `host`, `proto`); ein
  bereits vorhandener `Forwarded`-Wert bleibt erhalten.
- **`ZETA-API-Version`** ist ein Antwort-Header und wird auf dem Request-Pfad
  Richtung Upstream entfernt.

**Enforcement:** Erreicht eine Anfrage eine Location mit `pep on;` und `proxy_pass`,
auf der die Header-Behandlung nicht wirksam ist (weder geerbt noch lokal
eingebunden), antwortet der PEP bewusst mit HTTP 500 (ProxyHeadersMissing), statt
eine Anfrage zu autorisieren, deren ZETA-\*-Header anschließend ungefiltert an den
Upstream gelangen würden. Technisch prüft der PEP dazu das Vorhandensein des
Sentinel-Headers `x-zeta-headers-applied` im kompilierten Proxy-Header-Set der
Location.

> **Wichtig — nicht-additive Vererbung:** nginx vererbt `proxy_set_header` *nicht*
> additiv. Eine Location, die eigene `proxy_set_header`-Direktiven deklariert
> (z. B. für WebSocket-Upgrades oder einen Cookie-Strip), erbt das serverweite
> `proxy_headers.conf` nicht und muss es selbst per `include proxy_headers.conf;`
> erneut einbinden — sonst fehlt dort die Header-Behandlung (und auf
> `pep on;`-Locations führt das zum oben beschriebenen HTTP 500). Umgekehrt lässt
> sich eine Location über eine eigene `proxy_set_header`-Deklaration auch gezielt
> von der Header-Behandlung ausnehmen.

### Inhalt des `ZETA-User-Info`-Headers

`ZETA-User-Info` transportiert die vom PEP festgestellte Identität des
authentisierten Subjekts an den Fachdienst. Der Header-Wert ist ein
Base64url-kodiertes JSON-Objekt. Anders als `ZETA-Client-Data` und
`ZETA-PoPP-Token-Content` lässt sich der Header nicht über eine Direktive
abschalten: Der PEP setzt ihn auf jeder `pep on;`-Location. An den Upstream
gelangt er über die Header-Behandlung aus `proxy_headers.conf` (siehe vorigen
Abschnitt).

Der PEP bildet das Objekt aus den Claims des geprüften Access-Tokens. Optionale
Felder lässt er **weg**, wenn der zugehörige Claim im Token fehlt — sie
erscheinen also nicht als `null`. Fehlt `commonName`, lehnt der PEP die Anfrage
ab.

| Feld               | Typ                   | Immer gesetzt | Beschreibung                                                                                                                                                                          |
|--------------------|-----------------------|---------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `identifier`       | string                | ja            | Telematik-ID, KVNR oder anderer eindeutiger Identifikator des Subjekts (aus dem `sub`-Claim).                                                                                         |
| `professionOID`    | string                | ja            | Profession-OID des Subjekts.                                                                                                                                                          |
| `commonName`       | string                | ja            | Kurzname der Institution.                                                                                                                                                             |
| `organizationName` | string                | nein          | Name der Organisation oder Institution. Entfällt, wenn der Access-Token den Claim nicht trägt.                                                                                        |
| `birthdate`        | string (`YYYY-MM-DD`) | nein          | Geburtsdatum des Versicherten nach ISO 8601 (A_27558). Nur bei Versicherten-Token (`professionOID` `1.2.276.0.76.4.49`); bei SMC-B-/LEI-Token entfällt das Feld. Siehe Hinweis unten. |

Dekodiertes Beispiel:

```json
{
  "identifier": "9-SMC-B-Testkarte-883110000116873",
  "professionOID": "1.2.276.0.76.4.50",
  "commonName": "Zentral-Apotheke am Markt",
  "organizationName": "Zentral-Apotheke am Markt gGmbH"
}
```

Dekodiertes Beispiel für ein Versicherten-Token (mit `birthdate`):

```json
{
  "identifier": "X110411675",
  "professionOID": "1.2.276.0.76.4.49",
  "commonName": "Max Mustermann",
  "birthdate": "1900-01-01"
}
```

> **Hinweis — Interimslösung für `birthdate`:** A_27558 verlangt das Geburtsdatum
> als Pflichtfeld, der Authorization Server liefert dafür derzeit jedoch keinen
> Claim. Der PEP setzt deshalb für Token mit der Versicherten-`professionOID`
> `1.2.276.0.76.4.49` einen festen Wert — standardmäßig `1900-01-01`, pro
> Umgebung über [`pep_user_info_birthdate`](#konfigurationsparameter-pep-basis)
> überschreibbar. Bei allen anderen Token (SMC-B, LEI) fehlt das Feld. Bei
> Versicherten-Token ist es damit immer vorhanden, trägt aber **kein echtes
> Geburtsdatum**. Fachdienste dürfen den Wert bis auf Weiteres nicht fachlich
> auswerten. Sobald der Authorization Server das einwilligungsabhängige
> `birthdate` des sektoralen IDP weitergibt (A_26973-02), tritt der echte Claim
> an die Stelle des festen Werts; das Feld kann dann entfallen, wenn keine
> Freigabe des Nutzers vorliegt.

### Konfigurationsparameter (PEP-Basis)

* `pep_pdp_issuer`
    * Typ: string
    * Beschreibung: Konfiguriert den zu verifizierenden Issuer in den
      ZETA-Guard-Access-Tokens.
      Dieser ist global für den PEP zu konfigurieren und steuert indirekt auch
      den Abruf der Token-Signaturschlüssel vom PDP.
    * Pflichtfeld: Ja
    * Context: `http`
    * Standardwert: (muss je nach Umgebung gesetzt werden)
* `pep_pdp_url`
    * Typ: string (URL)
    * Beschreibung: Optionale interne Basis-URL des PDP für OIDC-Discovery und
      JWKS-Abruf. `pep_pdp_issuer` bleibt die Vertrauensidentität (der erwartete
      `iss`); so ist der PDP über eine clusterinterne Adresse erreichbar,
      während die Tokens weiter den öffentlichen Issuer tragen. Die von der
      Discovery ausgewiesene `jwks_uri` wird vom Issuer-Präfix auf
      `pep_pdp_url` umgeschrieben; eine `jwks_uri` außerhalb des Issuers ruft
      der PEP unverändert ab und protokolliert das. Bei beiden Abrufen sendet er
      die Origin des öffentlichen Issuers (`Host`, `X-Forwarded-Proto`,
      `X-Forwarded-Host`). Ab PEP 1.3.5; im Helm-Chart über
      `pepproxy.nginxConf.pepInternalUrl`.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: nicht gesetzt (Discovery und JWKS über `pep_pdp_issuer`)
* `pep_revocation_url`
    * Typ: string (URL)
    * Beschreibung: Endpunkt der Session-Revocation-API des PDP. Die Direktive
      wirkt in beide Richtungen:
      Der PEP abonniert den Endpunkt als Server-Sent-Event-Stream und pflegt
      daraus eine Block-List gesperrter Sessions. Bei jeder Anfrage prüft er den
      `sid`-Claim des Access-Tokens dagegen und antwortet bei einem Treffer mit
      `HTTP 401 Unauthorized` (`RevokedSession`).
      Zusätzlich *meldet* der PEP über denselben Endpunkt per POST, wenn die
      No-Travel-Prüfung (`pep_no_travel`) eine abweichende Client-IP feststellt.
      Ohne gesetzte Direktive protokolliert der PEP beim Start eine Warnung und
      der Revocation-Stream bleibt deaktiviert; No-Travel-Verstöße werden dann
      weiterhin abgelehnt, nur nicht mehr an den PDP gemeldet.
      Ein leerer oder nicht als URL interpretierbarer Wert wird beim Start
      abgelehnt.
      Das Helm-Chart setzt die Direktive immer, standardmäßig auf
      `http://authserver/auth/realms/zeta-guard/zeta-guard-revocation`;
      abweichend über `pepproxy.nginxConf.pepRevocationUrl`.
    * Pflichtfeld: Nein (aber siehe Beschreibung)
    * Context: `http`
    * Standardwert: nicht gesetzt
* `pep_popp_issuer`
    * Typ: string
    * Beschreibung: Issuer des PoPP-Servers. Der PEP ermittelt darüber dessen
      Entity Statement und die Signaturschlüssel, mit denen er PoPP-Tokens
      prüft. Erforderlich, sobald auf irgendeiner Location
      `pep_require_popp on;` gesetzt ist. Ein leerer Wert wird beim Start
      abgelehnt.

      Die im Entity Statement angegebene `signed_jwks_uri` muss auf derselben
      Origin (Schema, Host, Port) wie `pep_popp_issuer` liegen, darf keine
      Zugangsdaten enthalten und nicht leer sein. Eine relative URI wird gegen
      den Issuer aufgelöst. Ein `http`-Ziel ist nur zulässig, wenn der Issuer
      selbst `http` verwendet. Liegt die `signed_jwks_uri` auf einer anderen
      Origin, ruft der PEP den Schlüsselsatz nicht ab und beantwortet
      PoPP-Tokens mit Status 403. Beim Abruf von Entity Statement und
      Schlüsselsatz folgt der PEP keinen Redirects; `pep_popp_issuer` muss
      daher die endgültige Adresse sein.
    * Pflichtfeld: Nein (aber siehe Beschreibung)
    * Context: `http`
    * Standardwert: nicht gesetzt
* `pep_user_info_birthdate`
    * Typ: string (Datum im Format `YYYY-MM-DD`)
    * Beschreibung: Wert, den der PEP im Feld `birthdate` des
      `ZETA-User-Info`-Headers ausliefert (A_27558, siehe
      [Inhalt des `ZETA-User-Info`-Headers](#inhalt-des-zeta-user-info-headers)).
      Interimslösung, solange der Authorization Server keinen `birthdate`-Claim
      liefert: Das Feld ist stets gesetzt, enthält aber kein echtes
      Geburtsdatum. Einen leeren oder nicht als ISO-8601-Datum interpretierbaren
      Wert lehnt der PEP beim Start ab.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `1900-01-01`
* `pep_jwks_max_lifetime`
    * Typ: duration
    * Beschreibung: Höchstdauer, für die der PEP abgerufene Schlüssel und
      Discovery-Dokumente von PDP und PoPP-Server verwendet, bevor er sie
      vollständig neu abruft — unabhängig vom `Cache-Control: max-age` der
      Antwort und von zwischenzeitlichen `304`-Antworten. Einheiten wie bei
      `pep_asl_ocsp_ttl`. Der Cache liegt je Worker-Prozess; ein Reload
      ersetzt die Worker und leert ihn damit. Ab PEP 1.3.5. Das Helm-Chart
      setzt die Direktive nicht, es gilt der Standardwert.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `24h`
* `pep_http_client_connect_timeout`, `pep_http_client_timeout`
    * Typ: integer
    * Beschreibung: Konfigurationen für den pep-spezifischen HTTP client. Dieser
      wird *nicht* für nginx-native Verbindungen, wie zu upstream Servern
      verwendet, sondern nur für interne Verbindungen bspw. zum PDP zwecks Abruf
      der
      OpenID-Konfiguration und JWKS.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: siehe Konfigurationsbeispiele oben
* `pep_http_client_accept_invalid_certs`
    * Typ: `on` | `off`
    * Beschreibung: Mit `on` kann der interne http client so konfiguriert
      werden,
      dass auch ungültige TLS-Zertifikate akzeptiert werden, bspw. für eine
      Testinstallation des PDP.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `off`
* `pep`
    * Typ: `on` | `off`
    * Beschreibung: Konfiguriert, ob der nginx auf diesem Endpunkt sich wie ein
      PEP verhält.
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `off`
* `pep_require_aud`
    * Typ: leerzeichen-separierte Menge von Audiences. Beispiel:
      `audience1 audience2`
    * Beschreibung: Prüft ZETA-Guard-Access-Tokens auf das Vorhandensein von
      `aud`-Claims.
      Die Anforderung ist „und“-verknüpft: **alle** konfigurierten Audiences
      müssen im `aud`-Claim des Access-Tokens enthalten sein. Fehlt eine davon,
      ist das Ergebnis `HTTP 401 Unauthorized`.
      Wenn keine erforderlichen Audiences konfiguriert sind, wird die Prüfung
      übersprungen.
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `""`
* `pep_require_scope`
    * Typ: leerzeichen-separierte Menge von Scopes. Beispiel:
      `openid profile email`
    * Beschreibung: Konfiguriert die zu verifizierenden Scopes in den
      ZETA-Guard-Access-Tokens.
      Die Anforderung ist „und“-verknüpft: **alle** konfigurierten Scopes müssen
      im `scope`-Claim des Access-Tokens enthalten sein, wobei die Reihenfolge
      keine Rolle spielt. Fehlt einer davon, ist das Ergebnis
      `HTTP 401 Unauthorized`.
      Es kann nicht auf ein beliebiges aus einer Menge alternativer Scopes
      geprüft werden.
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `""`
* `pep_leeway`
    * Typ: integer
    * Beschreibung: Erlaubte Toleranz bei der zeitlichen Überprüfung von `exp`
      Claims in Sekunden.
      Hierüber soll eine Abweichung der Uhren zwischen Cluster und Client
      kompensiert werden.
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `60`
* `pep_dpop_validity`
    * Typ: integer
    * Beschreibung: Gültigkeitsdauer eines DPoP-Proofs ab seinem
      Ausstellungszeitpunkt (`iat`) in Sekunden. Der Proof wird akzeptiert,
      solange `iat + pep_dpop_validity + pep_leeway` noch nicht überschritten
      ist — die Toleranz aus `pep_leeway` kommt also zusätzlich hinzu.
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `300`
* `pep_no_travel`
    * Typ: `on` | `off`
    * Beschreibung: Schaltet die No-Travel-Prüfung ein oder aus.
      Wenn die Prüfung eingeschaltet ist, müssen die IP-Adresse im
      Access-Token und die Client-IP des Aufrufers übereinstimmen.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `off`
* `pep_forward_client_data`
    * Typ: `on` | `off`
    * Beschreibung: Steuert, ob der `ZETA-Client-Data`-Header (Base64-URL-kodierte
      Client-Posture aus dem Access-Token) an den Upstream weitergereicht wird
      (A_26492-02). Bei `off` setzt der PEP den Header nicht; eine vom Client
      mitgeschickte Kopie wird in jedem Fall verworfen (siehe
      [Header-Behandlung und `proxy_headers.conf`](#header-behandlung-und-proxy_headersconf)).
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `off`
* `pep_require_popp`
    * Typ: `on` | `off`
    * Beschreibung: Verlangt pro Endpunkt das Vorhandensein des `PoPP`-Request-Headers
      und validiert das enthaltene PoPP-Token (A_26477). Geprüft werden u. a. die
      Signatur des PoPP-Servers sowie die Übereinstimmung des Claims
      `actorId` mit dem `sub` der zum Access-Token gehörenden Nutzer-Daten. Die
      dekodierten Claims werden als Header `ZETA-PoPP-Token-Content` an den Upstream
      weitergereicht.
      Fehlt der `PoPP`-Header, obwohl er verlangt wird, antwortet der PEP mit
      `HTTP 400 Bad Request`. Ist die Signatur ungültig, fehlt der Claim
      `actorId` oder schlägt eine der anderen Prüfungen fehl, antwortet der PEP
      mit `HTTP 403 Forbidden`. Beide Antworten tragen gemäß A_29850 keinen
      `zeta-error-origin`-Header, damit der ZETA-Client sie an den Aufrufer
      durchreicht, statt sich neu zu authentifizieren.
      Der Issuer des PoPP-Servers wird global über `pep_popp_issuer` konfiguriert.
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `off`
* `pep_popp_validity`
    * Typ: `quarter` | duration
    * Beschreibung: Legt pro Endpunkt die Dauer der Gültigkeit des PoPP-Tokens ab
      Ausstellung (`iat`) fest (A_26477).
      Der Wert `quarter` bedeutet, dass Ausstellungszeitpunkt und Prüfzeitpunkt im
      selben Kalenderquartal (UTC) liegen müssen (siehe gemSpec_ZETA — A_26477).
      Alternativ kann eine feste Dauer seit `iat` angegeben werden. Mögliche
      Einheiten sind `d` Tage, `h` Stunden, `m` Minuten oder `s` Sekunden (Standard,
      wenn keine Einheit angegeben ist), z. B. `1d` oder `86400`.
      In beiden Fällen wird `pep_leeway` als Toleranz addiert.
    * Pflichtfeld: Nein
    * Context: `http`, `server`, `location`
    * Standardwert: `quarter`

### Konfigurationsparameter (ASL)

Diese Parameter werden nur benötigt, wenn tatsächlich ASL verwendet werden
soll. Pflichtfeld ist in diesem Sinne zu verstehen.

**Die Datei-Direktiven haben keinen eingebauten Standardwert.** Ohne Angabe
bleibt der Wert leer; die Pfade in den Beispielen dieses Kapitels und im
Helm-Chart sind Konventionen des jeweiligen Deployments, nicht Vorbelegungen des
Moduls. Weiterhin gilt für alle ASL-Direktiven:

- **Leere Werte werden abgelehnt.** `pep_asl_ocsp ""` oder
  `pep_asl_root_ca ""` führen zum Startfehler, statt als „nicht gesetzt“
  behandelt zu werden. Eine Direktive, die nicht wirken soll, lässt man weg.
- **Pfade dürfen relativ sein.** Relative Angaben löst der PEP gegen das
  Konfigurationsverzeichnis des nginx auf (`<nginx-prefix>/conf`).
- **Der ASL-Signer-Schlüssel kann im HSM bleiben.** Beginnt der Wert von
  `pep_asl_signer_key` mit `store:`, lädt der PEP den Schlüssel nicht als Datei,
  sondern über den OpenSSL-Provider `ossl_hsm` (`store:hsm:<key-id>`, im
  Helm-Chart über `pepproxy.asl_hsm_key` — siehe
  [HSM-Konfiguration (ASL-Signaturschlüssel)](Referenz_des_Helm_Charts.md#hsm-konfiguration-asl-signaturschlüssel)).
  Für Zertifikate und roots.json gilt das nicht — sie werden immer als Datei
  gelesen.

**Alle-oder-keine-Regel für die vier Datei-Direktiven** `pep_asl_signer_cert`,
`pep_asl_signer_key`, `pep_asl_ca_cert` und `pep_asl_roots_json`:

- Sind **alle vier** gesetzt, initialisiert der PEP ASL beim Start.
- Ist **keine** gesetzt, bleibt ASL unkonfiguriert. Der PEP startet, kann aber
  keine Location mit `asl on;` bedienen.
- Fehlt **genau eine**, bricht der PEP den Start mit der Meldung
  `must have either all or none of ASL signer_cert, signer_key, ca_cert, roots_json`
  ab.

* `asl`
    * Typ: `on` | `off`
    * Beschreibung: Konfiguriert, ob der nginx ASL spricht (i. d. R. auf
      `location /ASL`)
    * Pflichtfeld: Ja
    * Context: `http`, `server`, `location`
    * Standardwert: `off`
* `pep_asl_signer_key`, `pep_asl_signer_cert`, `pep_asl_ca_cert`
    * Typ: string (Pfad oder `store:`-URI)
    * Beschreibung: Bestandteile der ASL-Signer-Identität im PEM-Format —
      privater Schlüssel, zugehöriges Signer-Zertifikat und Zertifikat der
      ausstellenden CA. Typischerweise ein Secret-Mount.
    * Pflichtfeld: Ja
    * Context: `http`
    * Standardwert: nicht gesetzt (das Helm-Chart schreibt
      `/etc/nginx/signer_key.pem`, `/etc/nginx/signer_cert.pem` und
      `/etc/nginx/issuer_cert.pem` in die nginx.conf)
* `pep_asl_roots_json`
    * Typ: string (Pfad)
    * Beschreibung: Pfad zum Vertrauensanker roots.json.
      Typischerweise ein Secret-Mount.
    * Pflichtfeld: Ja
    * Context: `http`
    * Standardwert: nicht gesetzt (das Helm-Chart schreibt
      `/var/trust-data/roots.json` in die nginx.conf)
* `pep_asl_testing`
    * Typ: `on` | `off`
    * Beschreibung: Muss eingeschaltet werden, wenn der PEP in der
      Test-/Referenzumgebung der TI betrieben wird.
    * Pflichtfeld: Nein (aber siehe Beschreibung)
    * Context: `http`
    * Standardwert: `off`
* `pep_asl_root_ca`
    * Typ: string
    * Beschreibung: CN einer anderen Root-CA in roots.json, die anstelle von
      GEM.RCA7 verwendet werden soll (Override).
      Normalerweise nur zu Testzwecken verwendet.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: nicht gesetzt (es gilt GEM.RCA7)
* `pep_asl_ocsp`
    * Typ: `off` | `cert` | URL
    * Beschreibung: Steuert das OCSP Stapling für das ASL-Signer-Zertifikat.
        * `cert` — der PEP verwendet die OCSP-URL aus dem Signer-Zertifikat
          (AIA-Extension). Enthält das Zertifikat keine, findet kein Stapling
          statt.
        * Eine URL — Override dieser Adresse. Normalerweise nur zu Testzwecken.
        * `off` — deaktiviert das OCSP Stapling. Normalerweise nur zu
          Testzwecken.

      Einen leeren Wert oder eine nicht interpretierbare URL lehnt der PEP beim
      Start ab.

      Der PEP prüft jede OCSP-Antwort, bevor er sie zwischenspeichert und an
      den ASL-Handshake anhängt: die Signatur, die Berechtigung des Responders
      und den Gültigkeitszeitraum (`thisUpdate`, `nextUpdate`). Als Responder
      gelten die CA aus `pep_asl_ca_cert`, ein von dieser CA für das
      OCSP-Signing ausgestelltes Zertifikat und die Zertifikate aus
      `pep_asl_ocsp_signer_cert`. Eine Antwort, die diese Prüfung nicht
      besteht, verwirft der PEP; er sendet dann keine OCSP-Antwort mit und
      ruft nach einer Minute erneut ab.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `cert`
* `pep_asl_ocsp_ttl`
    * Typ: duration
    * Beschreibung: Maximale Gültigkeit einer OCSP-Antwort im Cache bis ein
      erneuter Abruf erforderlich ist. Mögliche Einheiten sind
      `d` Tage, `h` Stunden, `m` Minuten (Standard), oder `s` Sekunden.
      Normalerweise nur zu Testzwecken verwendet.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `"24h"`
* `pep_asl_ocsp_signer_cert`
    * Typ: string
    * Beschreibung: PEM-Datei mit einem oder mehreren Zertifikaten, denen der
      PEP als Signer der OCSP-Antwort zusätzlich vertraut. Erforderlich, wenn
      der OCSP-Responder weder mit der CA aus `pep_asl_ca_cert` noch mit einem
      von ihr für das OCSP-Signing ausgestellten Zertifikat signiert. Ohne die
      Direktive verwirft der PEP die Antworten eines solchen Responders. Eine
      Datei ohne Zertifikat lehnt der PEP beim Start ab.
    * Pflichtfeld: Nein (aber siehe Beschreibung)
    * Context: `http`
    * Standardwert: nicht gesetzt
* `pep_asl_session_cache_size`
    * Typ: size
    * Beschreibung: Größe des Shared-Memory-Bereichs für den ASL-Session-Cache
      (`1m` bis `16g`). Der Cache gilt je nginx-Instanz, also je Pod. Ein
      Eintrag belegt etwa 300–500 Bytes; `100m` fassen rund 200.000 bis
      300.000 Sessions. Ist der Bereich voll, entfernt der PEP zuerst
      abgelaufene Einträge und verdrängt danach die ältesten, Handshakes vor
      Sessions. Ein Reload behält den Cache und seine Sessions. Ändert sich die
      Größe, wird der Cache geleert.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `100m`
* `pep_asl_session_ttl`
    * Typ: duration
    * Beschreibung: Maximaldauer einer aufgebauten ASL-Session. Wird vom
      ASL-Protokoll auf 24 h begrenzt. Einheiten wie bei `pep_asl_ocsp_ttl`.
      Änderungen wirken mit einem Reload.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `24h`
* `pep_asl_handshake_ttl`
    * Typ: duration
    * Beschreibung: Lebensdauer eines nicht abgeschlossenen Handshakes.
      Einheiten wie bei `pep_asl_ocsp_ttl`. Änderungen wirken mit einem
      Reload.
    * Pflichtfeld: Nein
    * Context: `http`
    * Standardwert: `5m`

Die drei Cache-Direktiven gibt es ab PEP 1.3.5. Das Helm-Chart setzt sie nicht;
es gelten die Standardwerte.

Eine Anfrage mit einer `cid`, die der Session-Cache nicht oder nicht mehr kennt
(abgelaufen, aufgeräumt oder verdrängt), beantwortet der PEP mit `403` und dem
ASL-Fehlercode 9 `unknown CID` (gemSpec_Krypt A_26924). Der Client initiiert
dann einen neuen Handshake. Das gilt für laufende Sessions ebenso wie für den
Handshake selbst.
