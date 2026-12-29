# Wie Sie die Vertrauensanker und Zertifikatsketten beziehen

---

Zielgruppe: Betreiber von ZETA-Guard

---

## Inhaltsverzeichnis

# Vertrauensanker und Zertifikatsketten beziehen

ZETA Guard benötigt 2 spezielle Zertifikatsketten, die für die Inbetriebnahme und das Einspielen von Updates erforderlich sind:
1. _Docker-Helm-Signatur-CA_: Zertifikatskette zur Validierung der Signaturen von Helm-Chart und Docker-Images
2. _Prov-Container-Signatur-CA_: Zertifikatskette zur Validierung der Provisioning Container (siehe [Provisioning Processor (Image-Vertrauenskette) konfigurieren](./Wie_Sie_ZETA_Guard_in_Kubernetes_konfigurieren.md#64-provisioning-processor-image-vertrauenskette-konfigurieren))

Die Zertifikatsketten können aus dem [Zero Trust-Metadatendokument] bezogen werden:

| Umgebung | Endpunkt | 
| :--- | :---: | 
| PROD | https://service-discovery.prod.ti-platform.de/zero-trust.json | 
| REF | https://service-discovery.ref.ti-platform.de/zero-trust.json | 
| DEV | https://service-discovery.dev.ti-platform.de/zero-trust.json | 
| TEST | https://service-discovery.test.ti-platform.de/zero-trust.json | 

Das _usages_-Attribut ermöglicht die Identifikation der erforderlichen PEM-Dateien:

| Zertifikatskette | Usages-Wert | 
| :--- | :---: | 
| _Docker-Helm-Signatur-CA_ | release-artifacts | 
| _Prov-Container-Signatur-CA_ | provisioning-container | 


Die PEM-Dateien können dabei über das _url_-Attribut heruntergeladen werden. Siehe [das Schema des Dokumenten](../../../src/schemas/service-discovery-zero-trust.json) für weitere Informationen.

> [!WARNING]
> Aktuell gibt es jeweils nur eine Zertifikatskette für jeden Nutzungszweck. In der Zukunft wird das Dokument erweitert, um Rotation der Zertifikatsketten zu ermöglichen.

Die Zertifikatsketten stammen aus dem TI-PKI-Vertrauensraum (siehe [gemSpec_PKI](https://gemspec.gematik.de/docs/gemSpec/gemSpec_PKI/gemSpec_PKI_V2.28.0/)) und müssen auf Betreiberseite vor dem Einsatz auf Authentizität und Integrität überprüft werden:
1. Die Zertifikatskette in der PEM-Datei muss eine gültige X509-Zertifikatskette sein.
2. Die Intermediate CAs sind in der aktuell gültigen [TI Trustservice Status List (TSL)](https://gemspec.gematik.de/docs/gemSpec/gemSpec_TSL/gemSpec_TSL_V1.25.0/#A_17680-02) gelistet.
3. Die Root-CA ist in der aktuell gültigen [Liste der gematik Root-CAs](https://download.tsl.ti-dienste.de/ECC/ROOT-CA/) gelistet.

Siehe auch [Referenzimplementierung des Verifikationsalgorithmus](../../../scripts/verify-zg-trustchain.py). 