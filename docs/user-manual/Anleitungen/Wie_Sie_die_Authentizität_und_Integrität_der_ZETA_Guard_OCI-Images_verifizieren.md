# Wie Sie die Authentizität und Integrität der ZETA-Guard-OCI-Images verifizieren

---

Zielgruppe: Betreiber von ZETA-Guard

---

## Inhaltsverzeichnis

- [Überblick über das Verfahren](#überblick-über-das-verfahren)
- [Verifikation der Signaturen mittels cosign CLI](#verifikation-der-signaturen-mittels-cosign-cli)
- [Verifikation der Signaturen mittels Admission Controller am Beispiel von Kyverno](#verifikation-der-signaturen-mittels-admission-controller-am-beispiel-von-kyverno)

## Überblick über das Verfahren

Die gematik stellt die Authentizität und Integrität der ZETA-Guard-OCI-Images
durch [cosign-Signaturen](https://docs.sigstore.dev/cosign/signing/signing_with_containers/)
sicher. Die Signaturen basieren auf einem Zertifikat aus dem
TI-PKI-Vertrauensraum ([gemSpec_PKI](https://gemspec.gematik.de/docs/gemSpec/gemSpec_PKI/gemSpec_PKI_V2.28.0/)).
Betreiber können sie mit der [cosign CLI](https://docs.sigstore.dev/cosign/verifying/verify/#verify-image-with-user-provided-trusted-chain)
oder einem Admission Controller, z. B. [Kyverno](https://release-1-18-0.kyverno.io/docs/policy-types/cluster-policy/verify-images/sigstore/#certificate-based-signing-and-verification),
verifizieren.

Für die Signaturprüfung müssen Sie zuvor die Zertifikatskette
[_Docker-Helm-Signatur-CA_](./Wie_Sie_die_Vertrauensanker_und_Zertifikatsketten_beziehen.md)
beziehen.

## Verifikation der Signaturen mittels cosign CLI

Das folgende Beispiel zeigt, wie Sie Signaturen mit der cosign CLI verifizieren:

```shell
#!/bin/bash
CERT_CHAIN="<PFAD_ZUR_ZERTIFIKATSKETTE>" # z. B. ./GEM.KOMP-CA8.pem
IMAGE="<IMAGE_FULL_REFERENCE>" # z. B. europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-helm/zeta-guard:2.0.8
# TLog-Prüfung bei benutzerdefinierter PKI überspringen:
# https://github.com/sigstore/cosign/blob/main/CHANGELOG.md#v200
# https://github.com/sigstore/cosign/issues/2808
# SCT-Prüfung (Signed Certificate Timestamp) überspringen, da kein TLog verwendet wird.
# Issuer-Prüfung ist nicht erforderlich, da diese bereits beim Bezug der Zertifikatsketten überprüft werden
cosign --verbose=true verify \
  --certificate-chain "$CERT_CHAIN" \
  --certificate-identity "software-development@gematik.de" \
  --certificate-oidc-issuer-regexp '.*' \
  --insecure-ignore-tlog \ 
  --insecure-ignore-sct \
  "$IMAGE"
```

Weitere Informationen zur Signaturverifikation mit der cosign CLI finden Sie in der
[Werkzeugdokumentation](https://github.com/sigstore/cosign/blob/main/doc/cosign_verify.md).

## Verifikation der Signaturen mittels Admission Controller am Beispiel von Kyverno

Mit Kyverno können OCI-Image-Signaturen zum Admission-Zeitpunkt verifiziert
werden. Dazu ist eine Policy-Ressource erforderlich, wie das folgende Beispiel
zeigt:

```yaml
apiVersion: policies.kyverno.io/v1
kind: NamespacedImageValidatingPolicy
metadata:
  name: verify-signature
  namespace: zeta-guard
spec:
  matchConstraints:
    resourceRules:
      - apiGroups: ['']
        apiVersions: ['v1']
        operations: [CREATE, UPDATE]
        resources: [pods]
  matchImageReferences:
    - glob: "**"
  attestors:
    - name: cosign
      cosign:
        ctlog:
          # TLog-Prüfung bei benutzerdefinierter PKI überspringen:
          # https://github.com/sigstore/cosign/blob/main/CHANGELOG.md#v200
          # https://github.com/sigstore/cosign/issues/2808
          insecureIgnoreTlog: true
          # SCT-Prüfung (Signed Certificate Timestamp) überspringen, da kein TLog verwendet wird.
          insecureIgnoreSCT: true
        certificate:
          certChain:
            value: |
              <TRUST_CHAIN>

  validations:
    - expression: >-
        images.containers.map(image, verifyImageSignatures(image, [attestors.cosign])).all(e, e > 0)
      message: Die cosign-Zertifikatsprüfung des Images ist fehlgeschlagen.
  validationConfigurations:
    mutateDigest: true # Schreibt Image-Tags in Digests um.
    required: true # Erzwingt die Prüfung der Images anhand der Policies.
    verifyDigest: false # Später auf true setzen, sobald alle Images per Digest gepinnt sind.
```

> [!WARNING]
> Das Beispiel setzt _verifyDigest_ auf _false_, weil bisher nicht alle Image-Referenzen in ZETA-Guard auf Digests umgestellt wurden. Sobald das erfolgt ist, soll der Konfigurationswert auf _true_ gesetzt werden.