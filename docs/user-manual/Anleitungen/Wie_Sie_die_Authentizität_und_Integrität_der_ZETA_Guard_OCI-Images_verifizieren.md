# Wie Sie die Authentizität und Integrität der ZETA Guard OCI-Images verifizieren

---

Zielgruppe: Betreiber von ZETA-Guard

---

## Inhaltsverzeichnis

# Überblick über das Verfahren

Die Authentizität und Integrität der ZETA Guard OCI-Images wird seitens seitens gematik Hilfe der [cosign-Signaturen](https://docs.sigstore.dev/cosign/signing/signing_with_containers/) mit einem Zertifikat aus dem TI-PKI-Vertrauensraum ([gemSpec_PKI](https://gemspec.gematik.de/docs/gemSpec/gemSpec_PKI/gemSpec_PKI_V2.28.0/)) sichergestellt. Auf Betreiberseite können die Signaturen mittels der [cosign CLI](https://docs.sigstore.dev/cosign/verifying/verify/#verify-image-with-user-provided-trusted-chain) oder eines Admission Controllers wie z.B. [Kyverno](https://release-1-18-0.kyverno.io/docs/policy-types/cluster-policy/verify-images/sigstore/#certificate-based-signing-and-verification) verifiziert werden.

Für die Validierung der Signatur ist es erforderlich im Vorfeld die Zertifikatskette [_Docker-Helm-Signatur-CA_](./Wie_Sie_die_Vertrauensanker_und_Zertifikatsketten_beziehen.md) zu beziehen.

# Verifikation der Signaturen mittels cosign CLI

Folgendes Beispiel zeigt, wie die Signaturen mittels cosign CLI verifiziert werden können:

```shell
#!/bin/bash
CERT_CHAIN="<PFAD_ZUR_ZERTIFIKATSKETTE>" # e.g. ./GEM.KOMP-CA8.pem
IMAGE="<IMAGE_FULL_REFERENCE>" # e.g. europe-west3-docker.pkg.dev/gematik-pt-zeta-prod/zeta-helm/zeta-guard:2.0.8
cosign --verbose=true verify \
  --certificate-chain "$CERT_CHAIN" \
  --certificate-identity "software-development@gematik.de" \
  --certificate-oidc-issuer-regexp '.*' \
  --insecure-ignore-tlog \
  --insecure-ignore-sct \
  "$IMAGE"
```

Weiterführende Informationen zur cosign-CLI-Signaturverifikation finden Sie in der [Werkzeugdokumentation](https://github.com/sigstore/cosign/blob/main/doc/cosign_verify.md). 

# Verifikation der Signaturen mittels Admission Controller am Beispiel von Kyverno

Mittels Kyverno können Docker-Image-Signaturen zum Admission-Zeitpunkt verifiziert werden. Zu diesem Zweck ist die Definition von Policy-Ressourcen erforderlich, wie das folgende Beispiel es zeigt:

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
          insecureIgnoreTlog: true # Skip TLog verification due to the usage of custom PKI (cf. https://github.com/sigstore/cosign/blob/main/CHANGELOG.md#v200 and https://github.com/sigstore/cosign/issues/2808)
          insecureIgnoreSCT: true # Skip Signed Certificate Timestamp verification because TLog is not used 
        certificate: 
          certChain: 
            value: | 
              <TRUST_CHAIN>

  validations:
    - expression: >-
        images.containers.map(image, verifyImageSignatures(image, [attestors.cosign])).all(e, e > 0)
      message: failed to verify image with cosign cert
  validationConfigurations:
    mutateDigest: true # Mutates image tags to digests.
    required: true # Enforces that images must be validated according to policies.
    verifyDigest: false # WARNING! Current ZETA Guard helm chart does not pin digests yet. Once this is fixed, the configuration option should be enabled.
```

> [!WARNING]
> Das Beispiel setzt _verifyDigest_ auf _false_, weil bisher nicht alle Image-Referenzen in ZETA-Guard auf Digests umgestellt wurden. Sobald das erfolgt ist, soll der Konfigurationswert auf _true_ gesetzt werden.