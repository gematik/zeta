# Wie Sie ZETA-Guard aktualisieren

Ein Update einer bestehenden Installation besteht aus `helm upgrade` für das
Chart und anschließend `terraform apply` für die Realm-Konfiguration.
**Eine vollständige Neuinstallation ist nie erforderlich und kein
Update-Schritt löscht Nutzdaten.** Einzige Ausnahme ist der einmalige
[Pflichtschritt beim Update von 1.3.0/1.3.1 auf 1.3.2](#pflichtschritt-update-von-130131-auf-132),
bei dem die dynamisch registrierten Clients neu aufgebaut werden.

Diese Anleitung beschreibt den unterstützten Weg, wie Sie den Terraform-State
schützen, und wie Sie vorgehen, wenn der State verloren gegangen ist — der Fall,
der bei einem intakten Realm eine ganze Reihe von `409 Conflict`- und
`400 Bad Request`-Fehlern erzeugt.

## Inhaltsverzeichnis

- [Was Terraform verwaltet — und was nicht](#was-terraform-verwaltet--und-was-nicht)
- [Der unterstützte Update-Weg](#der-unterstützte-update-weg)
  - [Realm-Konfiguration mit Terraform anwenden](#realm-konfiguration-mit-terraform-anwenden)
- [Der Terraform-State muss das Update überleben](#der-terraform-state-muss-das-update-überleben)
- [Vorgehen bei verlorenem State](#vorgehen-bei-verlorenem-state)
- [Pflichtschritt: Update von 1.3.0/1.3.1 auf 1.3.2](#pflichtschritt-update-von-130131-auf-132)
- [Besonderheiten beim Update auf 1.3.x](#besonderheiten-beim-update-auf-13x)
- [Besonderheiten beim Update auf 2.0.x](#besonderheiten-beim-update-auf-20x)
- [Fehlerbilder](#fehlerbilder)

## Was Terraform verwaltet — und was nicht

Die Terraform-Konfiguration unter `terraform/authserver/` verwaltet
**ausschließlich Realm-Konfiguration**:

- den Realm `zeta-guard` selbst und seine Attribute
- Client-Scopes, Protocol-Mapper und die Liste der optionalen Realm-Scopes
- den SMC-B-Identity-Provider, Client-Policy-Profile und -Policies
- den ES256-Signaturschlüssel-Provider und die Event-Listener-Liste des Realms
- die Required Actions des Realms, die sämtlich deaktiviert sind

Sie verwaltet **nicht** und kann nicht löschen:

- **Nutzer und deren Registrierungen** — Datensätze in der
  CloudNativePG-PostgreSQL-Datenbank (`keycloak-db`)
- **Clients aus der dynamischen Client-Registrierung (DCR)** — jede
  ZETA-Client-Instanz registriert sich zur Laufzeit selbst; für diese Clients
  existiert keine Terraform-Ressource. Neue optionale Realm-Scopes erhalten sie
  nur, wenn `sync_existing_client_scopes` gesetzt ist (siehe
  [Terraform-Konfiguration](../Referenzen/Referenz_des_Helm_Charts.md#terraform-konfiguration-pdp))
- Sessions, Access- und Refresh-Tokens

Beides liegt an verschiedenen Stellen. **Ein verlorener Terraform-State bedeutet
deshalb keinen Datenverlust**, und ein Terraform-Lauf gegen einen bestehenden
Realm rührt die Nutzerdatensätze nicht an. `terraform destroy` ist kein
Bestandteil eines Updates — führen Sie es nicht aus.

## Der unterstützte Update-Weg

```shell
# 1. Chart
helm upgrade --install zeta-guard \
  oci://europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-helm/zeta-guard:{TAG} \
  -f values.yaml -n <namespace> --rollback-on-failure --timeout 15m

# 2. Realm-Konfiguration — beliebig wiederholbar und idempotent,
#    aus terraform/authserver (Vorbereitung siehe unten)
eval "$(bash scripts/kc-admin-env.sh <namespace>)"
terraform apply -parallelism=1 \
  -var-file=../../<values-dir>/<stage>.tfvars -auto-approve
```

Schritt 2 ist nur nötig, wenn das Release die Terraform-Dateien geändert hat
oder Sie eine Funktion aktiviert haben, die Realm-Konfiguration voraussetzt. Die
Release Notes des Helm-Charts weisen solche Änderungen aus; ein zusätzlicher Lauf
schadet nicht. Details dazu, wann die PDP-Konfiguration laufen muss, finden Sie
im [Quickstart](ZETA_Guard_Quickstart.md#wann-und-wie-oft-die-pdp-konfiguration-laufen-muss).

### Realm-Konfiguration mit Terraform anwenden

Alle Befehle dieser Anleitung werden **aus dem Verzeichnis
`terraform/authserver`** des Helm-Chart-Repositorys heraus ausgeführt.

`main.tf`, `providers.tf`, `mode-assert.tf` und die Backend-Konfiguration
werden **generiert** und sind gitignoriert; ohne sie läuft Terraform nicht.
Erzeugen Sie sie zuerst, dann initialisieren:

```shell
cd terraform/authserver

STAGE=<stage> NAMESPACE=<namespace> \
  TF_VAR_use_kubernetes=true TF_VAR_config_path=~/.kube/config \
  ./generate-main-and-backend.sh

terraform init -backend-config=environments/<stage>.backend.hcl -reconfigure
```

`TF_VAR_use_kubernetes` muss zum Wert von `use_kubernetes` in der tfvars-Datei
der Stage passen: Der Generator wählt danach das State-Backend, Terraform liest
den Wert aus der tfvars-Datei. Weichen beide voneinander ab, bricht Terraform
mit dem Check aus `mode-assert.tf` ab.

Anschließend die Admin-Zugangsdaten bereitstellen und die Konfiguration
anwenden:

```shell
eval "$(bash scripts/kc-admin-env.sh <namespace>)"

for i in 1 2 3 4 5; do
  terraform apply -parallelism=1 \
    -var-file=../../<values-dir>/<stage>.tfvars -auto-approve && break
  echo "terraform apply fehlgeschlagen (Versuch $i/5)"
done
```

`scripts/kc-admin-env.sh` liest die Zugangsdaten aus dem Secret
`authserver-admin` (oder aus `KC_USERNAME`/`KC_PASSWORD` bzw.
`TF_VAR_keycloak_username`/`TF_VAR_keycloak_password`, falls gesetzt) und
exportiert sie als `TF_VAR_keycloak_username`/`TF_VAR_keycloak_password`, ohne
dass sie in der Prozessliste, der Shell-History oder im Terraform-State
erscheinen.

Drei Details, auf die Sie achten müssen:

- **`-parallelism=1` bei jedem Apply.** Parallele Schreibzugriffe auf Keycloak
  laufen in Konflikte und scheitern mit einer Hibernate-
  `StaleObjectStateException` (HTTP 500).
- **Apply wiederholen.** Direkt nach einem Deployment bedient der Authserver die
  Admin-API möglicherweise noch nicht; die Schleife oben versucht es deshalb bis
  zu fünfmal.
- **`-var="skip_external_resources=true"` bei Plan und Import.** Ohne diese
  Variable läuft das externe Policy-Management-Skript mit, was bei einem Plan
  nicht passieren soll.

`<values-dir>` ist das Verzeichnis mit den tfvars-Dateien Ihrer Stage — im
veröffentlichten Repository `local-test/`. `<namespace>` ist der Namespace Ihrer
Installation. Im lokalen Modus setzen Sie `TF_VAR_use_kubernetes=false` und
übergeben die Admin-Zugangsdaten explizit über `TF_VAR_keycloak_username` und
`TF_VAR_keycloak_password`.

## Der Terraform-State muss das Update überleben

Im Kubernetes-Modus liegt der State im Secret `tfstate-default-state` im
Namespace der Stage. Es wird vom Kubernetes-Backend von Terraform angelegt, nicht
von Helm, und trägt keine Helm-Ownership-Metadaten:

| Aktion                      | State-Secret | Realm-Daten                                             |
|-----------------------------|--------------|---------------------------------------------------------|
| `helm upgrade`              | bleibt       | bleiben                                                 |
| `helm uninstall`            | bleibt       | **gelöscht** (CNPG-`Cluster` ist Helm-verwaltet, s. u.) |
| vollständiger Abbau (s. u.) | **gelöscht** | **gelöscht** (CNPG-Cluster inkl. PVCs)                  |

Der vollständige Abbau einer Entwicklungsumgebung löscht State **und**
Datenbank gemeinsam und hält beide damit konsistent — auf einer produktiven
Stage ist er aber nie das Richtige. Er ist keine Terraform-Operation: Die
zerstörenden Kommandos sind `kubectl delete secret tfstate-default-state`,
`kubectl delete cluster keycloak-db` und das Löschen der zugehörigen PVCs
(`kubectl delete pvc -l cnpg.io/cluster=keycloak-db`). Vermeiden Sie diese drei
auf einer Stage, die Sie behalten wollen.

Sichern Sie den State vor jedem Update:

```shell
kubectl -n <namespace> get secret tfstate-default-state -o yaml \
  > tfstate-default-state.$(date +%F).yaml
```

Zurückspielen können Sie diese Datei mit `kubectl apply -f`.

> **Hinweis:** Die Keycloak-Datenbank trägt **keine** Annotation
> `helm.sh/resource-policy: keep` (der Notification-Service-Cluster hingegen
> schon). Ein `helm uninstall` des Releases entfernt daher das `Cluster`-Objekt
> der Keycloak-Datenbank. Legen Sie vor jedem Abbau ein CNPG-Backup an und
> verlassen Sie sich nicht darauf, dass Helm die Datenbank schützt.

Im **lokalen Modus** (`use_kubernetes = false`) liegt der State in der Datei
`terraform/authserver/terraform.tfstate`. Sie ist gitignoriert und existiert nur
auf dem Rechner, der das letzte Apply ausgeführt hat — sichern Sie sie selbst.
Löschen Sie sie nicht, wenn Sie `.terraform/`, die Lock-Datei, die generierte
Backend-Konfiguration oder die generierten Dateien `main.tf`, `providers.tf` und
`mode-assert.tf` aufräumen — erst recht nicht zwischen
zwei Applies. Wer das Update ausführt, braucht denselben State wie derjenige,
der das vorige Apply ausgeführt hat.

## Vorgehen bei verlorenem State

**Fehlerbild:** `terraform apply` gegen einen laufenden, funktionierenden Realm
meldet Konflikte für Objekte, die offensichtlich existieren:

```text
Error: error sending POST request to /auth/admin/realms/zeta-guard/identity-provider/instances:
409 Conflict. Response body: {"errorMessage":"Identity Provider zeta-smc-b-oidc already exists"}

Error: error sending POST request to /auth/admin/realms/zeta-guard/client-scopes:
409 Conflict. Response body: {"errorMessage":"Client Scope vsdservice already exists"}

Error: error sending PUT request to /auth/admin/realms/zeta-guard/client-policies/profiles:
400 Bad Request. Response body: {"errorMessage":"proposed client profile name duplicated."}
```

Terraform versucht zu *erstellen*, was bereits vorhanden ist, weil sein State
leer ist. Die Lösung ist, die bestehenden Objekte in den State zu
**übernehmen** (`terraform import`). Keiner der folgenden Schritte löscht
Nutzdaten.

Die vollständige Befehlsliste mit allen Import-Adressen und ID-Formaten steht in
[How to upgrade ZETA Guard](https://github.com/gematik/zeta-guard-helm/blob/main/docs/how-to_guides/How_to_upgrade_ZETA_Guard.md)
im Helm-Chart-Repository. Der Ablauf in Kurzform:

1. **Voraussetzungen.** `terraform`, `curl` und `jq`; ein generiertes `main.tf`
   und ein initialisiertes Backend (Generator und `terraform init` aus
   [Realm-Konfiguration mit Terraform anwenden](#realm-konfiguration-mit-terraform-anwenden));
   die exportierten Admin-Zugangsdaten
   (`eval "$(bash scripts/kc-admin-env.sh <namespace>)"`) für Terraform und ein
   Admin-Token für die Admin-API-Aufrufe (Zugangsdaten im Kubernetes-Modus aus
   dem Secret `authserver-admin`).

2. **Nicht importierbare Objekte vorab entfernen.** Der
   Keycloak-Terraform-Provider unterstützt für drei verwendete Ressourcentypen
   **keinen** Import:

| Ressource                                     | Vorgehen                                                          |
|-----------------------------------------------|-------------------------------------------------------------------|
| `keycloak_realm_client_policy_profile`        | vorher löschen, `apply` legt sie neu an                           |
| `keycloak_realm_client_policy_profile_policy` | vorher löschen, `apply` legt sie neu an                           |
| `keycloak_realm_events`                       | nichts zu tun — der Provider schreibt die Konfiguration per `PUT` |

   Client-Policy-Profil und -Policy sind **reine Konfiguration** (Profilname,
   Executoren `dpop-bind-enforcer` und `reject-implicit-grant`,
   Client-Typ-Bedingungen). Sie enthalten keine Nutzdaten und keinen
   Client-Zustand, das Löschen und Neuanlegen ist daher
   unkritisch. Löschen Sie die Policy vor dem Profil — eine Policy, die auf ein
   fehlendes Profil verweist, wird abgelehnt.

3. **Keycloak-IDs ermitteln.** Die Import-IDs von Scopes, Mappern und
   Schlüssel-Providern sind UUIDs, die Keycloak beim Anlegen vergeben hat; sie
   müssen aus der laufenden Instanz gelesen werden. `GET
   /admin/realms/zeta-guard/client-scopes` liefert Scopes **und** deren
   Protocol-Mapper in einem Aufruf.

   Achtung bei den EC-Schlüssel-Providern
   (`GET /admin/realms/zeta-guard/components?type=org.keycloak.keys.KeyProvider`):
   Auf Stages mit `enable_sekidp = true` gibt es **zwei** Komponenten mit der
   Provider-ID `ecdsa-generated`. Sie unterscheiden sich nur im Namen — wird eine
   unter der Adresse der anderen importiert, rotiert ein Signaturschlüssel:

| `name`                | Terraform-Adresse                                                 |
|-----------------------|-------------------------------------------------------------------|
| `ES256-generated-key` | `keycloak_realm_keystore_ecdsa_generated.es256`                   |
| `ecdsa-generated`     | `keycloak_realm_keystore_ecdsa_generated.entity_statement_sig[0]` |

4. **Importieren.** Beginnen Sie mit dem Realm — die einzige Adresse, deren
   Import-ID einfach ihr Name ist:

   ```shell
   # aus terraform/authserver; entfällt, wenn der Realm bereits im State ist:
   terraform state list | grep -qx 'keycloak_realm.zeta_realm' || \
     terraform import -var-file=../../<values-dir>/<stage>.tfvars \
       -var="skip_external_resources=true" \
       keycloak_realm.zeta_realm zeta-guard
   ```

   Danach folgen Scopes, Mapper, der Identity-Provider, die optionale
   Scope-Liste und der ES256-Schlüssel-Provider. Die `terraform_data`-Ressourcen
   (`remove_rsa_keys`, `vau_db_enc`, `hsm_token_signing`, …) sind lokale Trigger
   ohne Gegenstück in Keycloak und werden **nicht** importiert. Ebenso wenig
   die Required Actions (`keycloak_required_action.disabled[...]`): Der Apply
   aktualisiert die eingebauten Actions an Ort und Stelle.

5. **Plan prüfen, bevor Sie anwenden.**

   ```shell
   # aus terraform/authserver:
   terraform plan -var-file=../../<values-dir>/<stage>.tfvars \
     -var="skip_external_resources=true"
   ```

   Zwei Einträge bedeuten, dass die Übernahme unvollständig ist und ein Apply
   einen Ausfall verursachen würde:

   - **`keycloak_realm.zeta_realm` wird gelöscht oder ersetzt** — abbrechen. Das
     würde den Realm und alle darin enthaltenen Nutzer löschen.
   - **`keycloak_realm_keystore_ecdsa_generated.es256` wird erstellt oder
     ersetzt** — abbrechen und importieren. Ein zweiter ES256-Provider führt
     dazu, dass Keycloak auf einen neuen aktiven Signaturschlüssel wechselt;
     alle bereits ausgegebenen Access-Tokens und der im PEP zwischengespeicherte
     JWKS verlieren ihre Gültigkeit.

   Erwartet und unkritisch sind: erneut laufende `terraform_data`-Ressourcen, das
   Neuanlegen von Client-Policy-Profil und -Policy aus Schritt 2 und der
   Required Actions sowie eine Aktualisierung von `keycloak_realm_events`. Alles
   andere sollte leer sein.

Ist der Plan sauber, wenden Sie ihn an und prüfen Sie mit einem
authentifizierten Request über den PEP, dass Tokens weiterhin validiert werden:

```shell
# aus terraform/authserver — -parallelism=1 beibehalten:
terraform apply -parallelism=1 \
  -var-file=../../<values-dir>/<stage>.tfvars -auto-approve
```

## Pflichtschritt: Update von 1.3.0/1.3.1 auf 1.3.2

**Betroffen sind alle Installationen, die mit 1.3.0 oder 1.3.1 in Betrieb
genommen wurden.** Neuinstallationen ab 1.3.2 und Updates von Versionen vor
1.3.0 sind nicht betroffen.

Der Authserver 1.3.2 korrigiert die Groß-/Kleinschreibung in der
Liquibase-Migration der Plugin-Tabellen `ZETA_USER_DATA` und
`ZETA_CLIENT_DATA` (Datei `jpa-changelog-26.6.3.xml`), die auf Datenbanken mit
Groß-/Kleinschreibung fehlschlug. Die bereits angewendeten Changesets wurden
dabei in der Datei geändert, ihre Liquibase-Prüfsummen stimmen deshalb nicht
mehr mit den in der Datenbank gespeicherten überein. **Ohne Vorbereitung
startet der Authserver 1.3.2 gegen eine mit 1.3.0/1.3.1 migrierte Datenbank
nicht** — die Prüfsummenvalidierung schlägt fehl.

Führen Sie deshalb **vor** dem `helm upgrade` auf 1.3.2 einmalig aus:

1. Authserver anhalten, damit während des Eingriffs keine Instanz auf die
   Tabellen schreibt:

   ```shell
   kubectl -n <namespace> scale deployment/authserver --replicas=0
   kubectl -n <namespace> rollout status deployment/authserver
   ```

2. Beide Tabellen und die zugehörige Liquibase-Buchführung löschen. Die
   Plugin-Migrationen führen ihren Stand in der eigenen Tabelle
   `databasechangelog_zeta_guard` — die Tabellen allein zu löschen genügt
   nicht, die gespeicherten Prüfsummen würden weiterhin die Validierung
   verletzen. Bei der mitgelieferten CloudNativePG-Datenbank:

   ```shell
   PRIMARY=$(kubectl -n <namespace> get cluster keycloak-db \
     -o jsonpath='{.status.currentPrimary}')
   kubectl -n <namespace> exec -i "$PRIMARY" -- psql -U postgres -d keycloak <<'SQL'
   DROP TABLE IF EXISTS zeta_client_data, zeta_user_data CASCADE;
   DELETE FROM databasechangelog_zeta_guard WHERE filename LIKE '%jpa-changelog-26.6.3%';
   SQL
   ```

   Bei einer extern betriebenen **PostgreSQL**-Datenbank führen Sie dieselben
   beiden Anweisungen mit einem Werkzeug Ihrer Wahl gegen die Keycloak-Datenbank
   aus.

3. Update wie gewohnt durchführen (`helm upgrade`, danach `terraform apply`, siehe
   [Der unterstützte Update-Weg](#der-unterstützte-update-weg)). Beim Start
   führt der Authserver die Migration erneut aus und legt beide Tabellen neu an.

**Auswirkung:** Die per dynamischer Client-Registrierung (DCR) registrierten
Clients gehen mit dem Löschen der Tabellen verloren und müssen sich beim
nächsten Zugriff neu registrieren. Die Keycloak-eigenen Tabellen (Realm,
Nutzer, Sessions) sind nicht betroffen. Sichern Sie die Datenbank vor dem
Eingriff (CNPG-Backup oder `pg_dump`), auch wenn kein Rollback der beiden
Tabellen vorgesehen ist.

## Besonderheiten beim Update auf 1.3.x

- **Update von 1.3.0/1.3.1 auf 1.3.2:** siehe
  [Pflichtschritt](#pflichtschritt-update-von-130131-auf-132) oben — ohne die
  dort beschriebene Vorbereitung startet der Authserver nicht.
- **`audience_scope_name` hat keinen Standardwert mehr** und muss in den tfvars
  jeder Stage gesetzt werden. Die Variable benennt den einen Scope, der die vom
  PEP geprüften Claims trägt (`aud`, `profession_oid`, `client_id`, …). Schreibt
  ein Fachdienst einen Scope-Namen vor — VSDM verlangt `scope=vsdservice`
  (A_26744) —, setzen Sie ihn hier und führen ihn **nicht** zusätzlich in
  `pdp_scopes` auf.
- **`zero:register` und `zero:manage` entfallen** samt ihres
  Authorization-Server-Audience-Mappers. Ein `terraform apply` löscht sie aus
  bestehenden Realms. Clients, die einen der beiden Scopes noch anfordern, müssen
  ihn vorher entfernen.
- **Die Event-Listener-Liste des Realms wird vollständig verwaltet.** Manuell
  ergänzte Listener werden bei jedem Apply entfernt. Prüfen Sie den Plan, bevor
  Sie ihn auf einen von Hand konfigurierten Realm anwenden.
- **Keycloak-Versionssprünge benötigen einen Deployment-Cutover.** Ein einfaches
  `helm upgrade` kann hängen, wenn die neue Keycloak-Version eine andere
  JGroups-Protokollversion mitbringt. Siehe den Migrationshinweis zu Release
  1.2.0 in den [Release Notes](../ReleaseNotes/ZetaGuard/ReleaseNotes.md).

## Besonderheiten beim Update auf 2.0.x

Die vollständige Liste der Breaking Changes steht in den
[Release Notes der Komponenten](../ReleaseNotes/ZetaGuard/ReleaseNotes.md).
Für den Betrieb wichtig:

- **Kein Update im Bestand auf 2.0.8:** Der Authserver 2.0.5 (Keycloak 26.8)
  kann die Keycloak-Datenbank einer früheren Version nicht migrieren.
  Installieren Sie 2.0.8 mit einer leeren Keycloak-Datenbank und einer leeren
  Datenbank des Notification Service. Registrierte Clients, Nutzer und Sessions
  gehen dabei verloren; Clients registrieren sich danach neu. Vorgehen:
  1. Sichern Sie beide Datenbanken (CNPG-Backup oder `pg_dump`) und den
     [Terraform-State](#der-terraform-state-muss-das-update-überleben).
  2. Stoppen Sie Authserver und Notification Service.
  3. Leeren Sie beide Datenbanken. Für die Keycloak-Datenbank mit PostgreSQL:
     ```sql
     DROP SCHEMA public CASCADE;
     CREATE SCHEMA public AUTHORIZATION "zeta-guard";
     ```
     Für die Datenbank des Notification Service (Datenbank `notification`):
     ```sql
     DROP SCHEMA public CASCADE;
     CREATE SCHEMA public AUTHORIZATION "notification";
     ```
  4. Löschen Sie den Terraform-State (im Kubernetes-Modus das Secret
     `tfstate-default-state`); er beschreibt den gelöschten Realm.
  5. Spielen Sie das Chart ein und wenden Sie die Realm-Konfiguration an, siehe
     [Der unterstützte Update-Weg](#der-unterstützte-update-weg).

  Ein Rollback auf die frühere Version ist nur mit den Sicherungen aus Schritt 1
  möglich.
- **Terraform-Provider `keycloak/keycloak` ab 5.9.0.** Die generierte
  `main.tf` verlangt diese Version. Eine vorhandene `.terraform.lock.hcl` hält
  eine ältere Version fest; der Lauf scheitert dann mit
  `The attribute client_secret is required`. Löschen Sie die Lock-Datei und
  führen Sie `terraform init` erneut aus.
- **Values des Notification Service umgezogen:**
  `notificationService.env.persistenceSealingEnabled` heißt jetzt
  `notificationService.sealing.enabled`; ist der alte Pfad gesetzt, bricht das
  Chart-Rendering ab. Siehe
  [Datenschutz: Sealing, HSM und verschlüsselter Push](../Referenzen/Konfiguration_des_Notification_Service.md#datenschutz-sealing-hsm-und-verschlüsselter-push).
- **Sealing des Notification Service mit Keychain (ab 2.0.2):**
  `notificationService.hsm.kek.dekKeyId`, `.hsm.kek.pseudonymKeyId` und
  `.sealing.dekCacheSize` entfallen; ist einer davon gesetzt, bricht das
  Chart-Rendering ab. Bei aktiviertem Sealing verlangt das Chart
  `notificationService.sealing.keychainGenerator.kekId`; die Keychain stellen
  Sie über ein eigenes Volume bereit. Datensätze, die ein früherer Build
  versiegelt hat, lassen sich nicht mehr öffnen: Starten Sie mit einer leeren
  Datenbank. Siehe
  [Keychain](../Referenzen/Konfiguration_des_Notification_Service.md#keychain).
- **Nicht genutzte Keycloak-Features deaktiviert (ab 2.0.2):** Das
  Authserver-Image schaltet u. a. Account-Konsole und Account-API, Device Flow,
  CIBA, Impersonation und `.well-known/uma2-configuration` ab. Die zugehörigen
  Endpunkte (z. B. `/realms/{realm}/account`) antworten mit `404`, ihre Grant
  Types werden mit `unsupported_grant_type` abgelehnt. Die vollständige Liste
  steht in den
  [Release Notes der Komponenten](../ReleaseNotes/ZetaGuard/ReleaseNotes.md#keycloak-authserver-zeta-pdp).
- **Datenbank-Volume standardmäßig 32Gi (ab 2.0.4):**
  `cloudnativePg.storage.size` ist mit `32Gi` statt `10Gi` vorbelegt. Ohne
  eigenen Wert vergrößert das `helm upgrade` das Volume einer bestehenden
  Installation; das setzt eine StorageClass mit `allowVolumeExpansion: true`
  voraus und lässt sich nicht rückgängig machen. Soll das Volume bleiben, wie
  es ist, setzen Sie den bisherigen Wert vor dem Upgrade explizit. Siehe
  [Größe des Datenbank-Volumes](../Referenzen/Referenz_des_Helm_Charts.md#größe-des-datenbank-volumes).
- **Token Exchange antwortet mit `400` statt `403` (ab 2.0.4):** Fehlerhafte
  oder ungültige Anfragen (z. B. ungültige Nonce, falscher Grant Type,
  ungültiges `x5c`-Zertifikat, Client Statement oder Posture) beantwortet der
  Authserver mit `400`. Ein DPoP-Proof ohne `nonce` ergibt `400`
  (`use_dpop_nonce`) mit einer frischen Nonce im Header `DPoP-Nonce`. Clients,
  die auf `403` prüfen, müssen angepasst werden.
- **Dynamische Client-Registrierung eingeschränkt (ab 2.0.4):** Ändern und
  Löschen nach RFC 7592 (`PUT`/`DELETE`) gibt es nicht mehr, Keycloaks eigene
  Registrierungsendpunkte sind abgeschaltet, und `jwks`, `grant_types`,
  `client_name` sowie `token_endpoint_auth_method` sind Pflichtfelder. Siehe
  [Wie die dynamische Client-Registrierung funktioniert](Wie_die_dynamische_Client-Registrierung_funktioniert.md).
- **Nur noch Authorization Code Flow (ab 2.0.4):** Das Client-Policy-Profil
  erhält den Executor `reject-implicit-grant`; Implicit- und Hybrid-Anfragen
  werden abgewiesen. Wirksam wird das mit dem `terraform apply` des
  [Update-Wegs](#der-unterstützte-update-weg).
- **SM(C)-B-Nutzerdaten unverändert aus dem Zertifikat (ab 2.0.4, A_26972-03):**
  `commonName` und `organizationName` werden ohne DN-Escaping übernommen (z. B.
  `Praxis Dr. Müller, Zahnarzt` statt `Praxis Dr. Müller\, Zahnarzt`). Fehlt
  `organizationName` im Zertifikat, entfällt das Feld, statt mit `Unbekannt`
  belegt zu werden. Das betrifft die Access-Token-Claims, den Header
  `ZETA-User-Info` und die OPA-Eingabe `user_info`.
- **Notification Service lehnt Zugriffe auf fremde Pusher ab (ab 2.0.4):**
  Operationen auf dem Pusher eines anderen Nutzers enden mit `403 M_FORBIDDEN`
  statt mit einer Übernahme bzw. `404`. Wenn ein Gerät das Konto wechselt, muss
  es seinen Pusher vorher abmelden. Siehe
  [Wie der Notification Service funktioniert](Wie_der_Notification_Service_funktioniert.md#authentifizierung).
- **ASL: unbekannte `cid` ergibt `403` statt `500` (ab 2.0.4):** Kennt der PEP
  die `cid` einer Anfrage nicht oder nicht mehr – etwa nach einem Neustart des
  PEP-Pods, auch nach dem Upgrade selbst –, antwortet er mit `403` und dem
  ASL-Fehlercode 9 `unknown CID` statt mit `500` und Fehlercode 102. Das
  ZETA-SDK baut die Session in diesem Fall ab Version 2.0.6 neu auf; Clients
  mit älterem SDK oder eigener ASL-Implementierung müssen angepasst werden.
  Unfertige Handshakes verfallen nach 5 Minuten, siehe
  [Konfigurationsparameter (ASL)](../Referenzen/Konfiguration_des_PEP_Http_Proxy.md#konfigurationsparameter-asl).
- **HSM-Proxy-Adresse des PEP mit Schema (ab 2.0.4):** Der PEP beachtet das
  Schema von `pepproxy.hsmProxyAddr`. `https://` baut TLS auf und prüft das
  Zertifikat des HSM-Proxy; `http://` oder eine Adresse ohne Schema ist nur
  für eine Loopback-Adresse zulässig, sonst startet der PEP nicht. Stellen Sie
  die Adresse auf `https://` um oder setzen Sie
  `pepproxy.hsmProxyPlainTextAccepted: true`, wenn das Netz den Kanal schützt.
  Siehe [HSM-Konfiguration (TLS)](../Referenzen/Referenz_des_Helm_Charts.md#hsm-konfiguration-tls).
- **OPA-Signaturprüfung verlangt `keyId` (ab 2.0.5):** Ist
  `opa.bundle.verification.enabled` `true` (Standard) und
  `opa.bundle.verification.keyId` leer, bricht das Rendern des Charts ab. Bis
  2.0.4 lief OPA in diesem Fall ohne Signaturprüfung. Setzen Sie vor dem
  Update `keyId: signer` oder schalten Sie die Prüfung ausdrücklich ab, siehe
  [Signaturprüfung (Bundles)](Wie_Sie_OPA_in_ZETA_Guard_konfigurieren.md#signaturprüfung-bundles).
- **HSM-Token-Signierung ohne Rückfall auf Software-Schlüssel (ab 2.0.6,
  Authserver 2.0.3):** Ist das HSM beim Laden des Schlüssels nicht erreichbar,
  antwortet der Token-Exchange mit `503` statt mit einem Software-Schlüssel zu
  signieren; das Entity Statement wird immer mit dem HSM-Schlüssel signiert.
  Siehe
  [HSM-basierte Token-Signierung](Wie_Sie_ZETA_Guard_in_Kubernetes_konfigurieren.md#hsm-basierte-token-signierung).
- **Security-Events und Angriffserkennungen nur noch per OTLP (ab 2.0.7,
  Authserver 2.0.4 und PEP 2.0.2):** Beide Komponenten schreiben diese
  Ereignisse nicht mehr auf die Standardausgabe der Container, sondern senden
  sie ausschließlich per OTLP an das Telemetry-Gateway; das Chart richtet den
  Export ein. Wer sie bisher aus den Container-Logs gesammelt hat, bezieht sie
  jetzt über das Telemetry-Gateway. Ohne OTLP-Endpunkt werden sie verworfen.
  Siehe [Security-Events](../Referenzen/Security-Events.md).
- **PEP-Image und Chart gemeinsam ausrollen (ab 2.0.7):** Die
  nginx-Konfiguration des Charts verwendet `$log_access`; mit einem PEP-Image
  bis 2.0.1 startet nginx nicht. Rollen Sie das PEP-Image vor dem Chart oder
  zusammen mit ihm aus.
- **`zeta-error-origin` nur noch bei `401` und `403` (ab 2.0.7, PEP 2.0.2,
  A_29851):** Die 500er-Fehler des PEP (`Proxy`, `ProxyHeadersMissing`,
  `Internal`) tragen den Header `zeta-error-origin: pep` nicht mehr. Clients,
  die den Header als Kennzeichen jedes PEP-Fehlers ausgewertet haben, müssen
  zusätzlich den Status oder das Feld `error` der JSON-Antwort heranziehen.
- **OCSP-Sperrprüfung der SM(C)-B fail-closed (ab 2.0.7):**
  `authserver.provider.smcB.ocspFailClosed` ist mit `true` vorbelegt. Der
  Token-Exchange wird auch abgelehnt, wenn der Sperrstatus nicht bestimmbar
  ist, etwa bei nicht erreichbarem OCSP-Responder. Siehe
  [SMC-B OCSP-Sperrprüfung](../Referenzen/Referenz_des_Helm_Charts.md#smc-b-ocsp-sperrprüfung).
- **Request-Bodys bis 50m (ab 2.0.7):** Der PEP und seine Ingresses nehmen
  Bodys bis `50m` an (bisher `1m`); `/ASL` folgt dem Wert ab PEP 2.0.2. Bei
  ASL hält der PEP je Anfrage ein Mehrfaches der Body-Größe im Arbeitsspeicher:
  Prüfen Sie `pepproxy.resources` oder setzen Sie
  `pepproxy.nginxConf.clientMaxBodySize` auf einen kleineren Wert. Siehe
  [nginx-Konfiguration (Fachdienst-Routing)](../Referenzen/Referenz_des_Helm_Charts.md#nginx-konfiguration-fachdienst-routing).
- **Software-Schlüssel `ecdsa-generated` entfällt bei HSM-Token-Signierung (ab
  2.0.7):** Mit `hsm_token_signing_enabled = true` legt Terraform den Schlüssel
  nicht mehr an und entfernt einen vorhandenen beim nächsten `terraform apply`.
  Das Entity Statement signiert der HSM-Schlüssel (Authserver ab 2.0.3).
- **E-Mail-Verifikation: Fehlercode `invalid_otp` (ab 2.0.7, Authserver
  2.0.4):** Ein falsches OTP beantwortet der Authserver weiter mit `400`, der
  Fehlercode lautet aber `invalid_otp` statt `invalid_code` bzw. `invalidCode`.
  Clients, die den Code auswerten, brauchen ein ZETA-SDK mit der passenden
  Änderung oder müssen angepasst werden.
- **Notification Service lehnt unbekannte Felder ab (ab 2.0.7, Notification
  Service 2.0.3):** `POST /notifications` beantwortet einen Body mit anderen
  Feldern der obersten Ebene als `user`, `channel`, `payload`, `prio` und
  `reference` mit `400 M_INVALID_PARAM`; bisher wurden sie ignoriert. Schlüssel
  innerhalb von `payload` bleiben frei. Resource Server, die zusätzliche Felder
  senden, müssen angepasst werden.
- **RS-API des Notification Service verlangt ein Client-Zertifikat**
  (`notificationService.rs.mtls.enabled: true`). Das Chart stellt dafür kein
  TLS bereit, RS-Aufrufe enden ohne Anpassung mit `401`, siehe
  [Konfiguration des Notification Service](../Referenzen/Konfiguration_des_Notification_Service.md#übersicht-split-deployment-und-datenbank).
- **Mobiler Client-Flow:** `provisioningProcessor.federationMaster` muss
  aktiviert sein, sonst startet der Authserver nicht; die Terraform-Variable
  `sekidp_fedmaster_url` entfällt und gehört aus den tfvars entfernt. Siehe
  [Federation Master für den mobilen Client-Flow](../Referenzen/Referenz_des_Helm_Charts.md#federation-master-für-den-mobilen-client-flow).
  Der IDP fordert zusätzlich den Scope `urn:telematik:geburtsdatum` an; der
  Guard muss beim Federation Master mit diesem Scope registriert sein.
- **Client-Management und E-Mail-Bindung laufen über den PEP.** Die dafür
  nötigen Scope-Mapper legt die PDP-Konfiguration an; wenden Sie sie wie im
  [Update-Weg](#der-unterstützte-update-weg) direkt nach dem `helm upgrade` an.
  Siehe
  [Client-Management-Endpunkte](Wie_der_mobile_Client-Flow_funktioniert.md#client-management-endpunkte).
- **Eigene Audience für das reduzierte E-Mail-Binding-Token (ab 2.0.8):** Der
  Authserver stellt das Token nicht mehr für die Audience des vollwertigen
  Tokens aus, sondern für `<audience>` + `/email-binding`; der PEP verlangt
  diese Audience auf den drei `bind-email`-Locations, Fachdienste lehnen das
  Token ab. Wenden Sie die PDP-Konfiguration deshalb **direkt nach dem
  `helm upgrade`** an. Bis dahin lehnt der PEP die reduzierten Tokens ab, und
  eine Registrierung scheitert an der E-Mail-Bindung (das Token lebt 300
  Sekunden, ein neuer Anmeldeversuch genügt danach). Weichen Sie vom Standard
  ab, müssen `pepproxy.wellKnownBase` und die Terraform-Variable `audience` sowie
  `pepproxy.emailBindingResourceSuffix` und `email_binding_resource_suffix`
  übereinstimmen, siehe
  [Audience des reduzierten E-Mail-Binding-Tokens](../Referenzen/Referenz_des_Helm_Charts.md#audience-des-reduzierten-e-mail-binding-tokens).
  Eigene nginx-Konfigurationen müssen `pep_require_aud` auf den drei Locations
  selbst setzen.
- **Required Actions im Realm `zeta-guard` deaktiviert (ab 2.0.8):** ZETA-Guard
  nutzt keine der in Keycloak eingebauten Required Actions (z. B.
  `UPDATE_PASSWORD`, `CONFIGURE_TOTP`, `VERIFY_EMAIL`). Terraform schaltet sie
  alle ab; ein Client kann sie damit nicht mehr über den Parameter `kc_action`
  auslösen. Der erste Plan nach dem Update zeigt dafür neue
  `keycloak_required_action`-Ressourcen; ein Import ist nicht nötig. Von Hand
  aktivierte Required Actions schaltet jeder Apply wieder ab.
- **SMTP-Passwort nicht mehr im Terraform-State (ab 2.0.8):** Die Variable
  `smtp_auth_password` ist `ephemeral` deklariert und wird über ein
  Write-only-Argument gesetzt. Dafür verlangt die generierte `main.tf` den
  Terraform-Provider `keycloak/keycloak` **ab 5.11.0**; hält eine vorhandene
  `.terraform.lock.hcl` eine ältere Version fest, löschen Sie die Datei und
  führen Sie `terraform init` erneut aus. Setzen Sie das Passwort über
  `TF_VAR_smtp_auth_password`, nicht in einer tfvars-Datei; es ist bei jedem
  Terraform-Aufruf erneut nötig. Der erste Apply nach dem Update stellt den
  Realm an Ort und Stelle um und schreibt dabei das übergebene Passwort mit
  der Version `1`, dem Standardwert von `smtp_auth_password_version`, nach
  Keycloak. Ältere Stände des States und deren Sicherungen enthalten das
  bisherige Passwort weiterhin: Vergeben Sie deshalb ein neues SMTP-Passwort.
  Übergeben Sie es gleich bei diesem ersten Apply, ist nichts weiter nötig.
  Ändern Sie das Passwort später, zählen Sie `smtp_auth_password_version` hoch,
  sonst schreibt Terraform das neue Passwort nicht nach Keycloak.
- **No-Travel-Prüfung standardmäßig aktiv** (`pepproxy.nginxConf.noTravel:
  true`): Eine Session ist an die IP-Adresse gebunden, mit der das Token
  ausgestellt wurde. Setzen Sie den Wert bewusst, wenn Ihre Clients die Adresse
  wechseln.
- **Standard-Rate-Limit am Ingress** (A_26668-02): Das Chart setzt über
  `ingressMinionAnnotations` 20 Anfragen pro Sekunde je Client-IP. Passen Sie
  die Werte an Ihre Installation an, siehe
  [Rate Limit einrichten](Wie_Sie_ZETA_Guard_in_Kubernetes_konfigurieren.md#rate-limit-einrichten).

## Fehlerbilder

**Authserver 1.3.2 startet nicht; das Log enthält `Validation Failed` mit
Hinweis auf geänderte Prüfsummen (`check sum`) für Changesets aus
`jpa-changelog-26.6.3.xml`.** Der
[Pflichtschritt](#pflichtschritt-update-von-130131-auf-132) wurde ausgelassen
oder nur die Tabellen, nicht aber die Einträge in `databasechangelog_zeta_guard`
gelöscht. Führen Sie beide Anweisungen aus und starten Sie den Authserver neu.

**`Error: Invalid for_each argument … will be known only after apply` bei
`terraform import`.** Im aktuellen Chart behoben. `terraform import` behandelt
Ressourcen, die nicht im State stehen, als unbekannt; ein `for_each`, das auf
eine andere Ressource verweist, kann daher keine bekannten Instanz-Schlüssel
bilden und der Lauf bricht ab, bevor er etwas importiert. Betroffen waren zwei
Notification-Mapper. `plan` und `apply` sind davon nicht betroffen — blockiert
war ausschließlich die Übernahme in den State. Auf einem älteren Chart
aktualisieren Sie zuerst die Terraform-Dateien.

**Der Import gelingt, der Plan will das Objekt aber weiterhin erstellen.**
Adresse oder ID stimmen nicht — etwa ein Mapper, der unter dem Client-Pfad
(`/client/`) statt unter dem Client-Scope-Pfad (`/client-scope/`) importiert
wurde, oder ein `for_each`-Schlüssel, der nicht dem Scope-Namen entspricht.
Entfernen Sie ihn mit `terraform state rm '<adresse>'` und importieren Sie erneut.

**`Error: Resource already managed by Terraform`.** Diese Adresse steht bereits
im State — überspringen Sie sie.

**Der Authserver startet nicht und wartet auf eine Liquibase-Sperre.** Eine
Schema-Migration wurde mitten im Lauf abgebrochen — das Socket-Timeout der
Datenbankverbindung gilt auch für DDL-Anweisungen — und die Sperre in
`DATABASECHANGELOGLOCK` ist noch gehalten. Der nächste Start wartet 30 Minuten
darauf und scheitert anschließend. Lösen Sie die Sperre mit
`UPDATE databasechangeloglock SET locked = false, lockgranted = NULL, lockedby = NULL;`.
Steht eine aufwendige Migration bevor, erhöhen Sie das Timeout für dieses Release
vorab über `authserver.db.urlProperties.socketTimeout`.

**Der Authserver ist nach einem Cluster-Patch kurzzeitig in `CrashLoopBackOff`.**
Er wurde vor der Datenbank gestartet; Keycloak bricht den Start dann ab
(`Failed to obtain JDBC connection`), statt unbereit weiterzulaufen. Das ist
erwartet und heilt sich selbst: ein Fehlversuch dauert rund 47 s, Kubernetes
wartet dazwischen 10 s, 20 s, 40 s … — in der Praxis ist der Authserver damit
etwa eine halbe Minute nach der Datenbank oben. Eingreifen müssen Sie nur, wenn
der Zustand bestehen bleibt, nachdem die Datenbank nachweislich erreichbar ist —
dann liegt die Ursache nicht in der Startreihenfolge.

## Weiterführende Dokumentation

- [ZETA-Guard-Quickstart](ZETA_Guard_Quickstart.md)
- [Wie Sie ZETA-Guard in Kubernetes konfigurieren](Wie_Sie_ZETA_Guard_in_Kubernetes_konfigurieren.md)
- [Konfiguration einer VAU mit verschlüsselter Datenbank](../Referenzen/Konfiguration_VAU.md)
- [Troubleshooting & Debugging](Troubleshooting_und_Debugging.md)
