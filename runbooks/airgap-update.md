# Runbook: air-gapped OTA model/software update

How a new model version (or platform release) reaches an air-gapped appliance
safely, with signature verification and a canary before full promotion.

## 1. Build + sign (connected build host)
A git tag triggers `.github/workflows/release.yml`, which builds the engine
images, generates SBOMs, and cosign-signs everything (keyless OIDC).

## 2. Bundle
```bash
REGISTRY=registry.local NIM_IMAGES="nvcr.io/nim/nvidia/nemotron-nano-3-omni:latest" \
  bash platform/installer/airgap-bundle.sh 0.1.1
# -> northstar-airgap-0.1.1.tar.gz
```

## 3. Transfer + verify
Move the tarball via approved media. On the target, BEFORE loading:
```bash
cosign verify --certificate-identity-regexp '.*' \
  registry.local/northstar/brain:0.1.1     # confirm provenance + SBOM attestation
sha256sum -c CHECKSUMS.txt
```

## 4. Install
```bash
tar -xzf northstar-airgap-0.1.1.tar.gz
REGISTRY=registry.local NAMESPACE=northstar bash airgap-install.sh 0.1.1
```

## 5. Canary -> promote
Follow `canary-rollback.md`: bring the new tag up as a canary at 10%, watch the
dashboards, then promote or roll back.

## 6. New model (data side, no redeploy)
A retrained model is published to the registry by the Factory (eval-gated,
signed, SBOM-attached). Promote it with the registry API; the Brain serves it on
the next run. No image update required for model-only changes.

## Guarantees
- Every artifact is signed + SBOM-attested; unsigned artifacts are refused.
- Eval-as-gate already blocked any model below the readiness thresholds.
- Canary + instant rollback bound the blast radius of a bad update.
