#!/usr/bin/env bash
# Run on the AIR-GAPPED target after transferring the bundle. Loads images into
# the local registry and installs/upgrades the platform via Helm. Idempotent.
set -euo pipefail

VERSION="${1:-0.1.0}"
REGISTRY="${REGISTRY:-registry.local}"
NAMESPACE="${NAMESPACE:-northstar}"

echo "==> Loading images into the local registry (${REGISTRY})"
for tar in images/*.tar; do
  echo "    loading ${tar}"
  docker load -i "${tar}"
done
docker push "${REGISTRY}/northstar/factory:${VERSION}"
docker push "${REGISTRY}/northstar/brain:${VERSION}"

echo "==> Installing/upgrading via Helm (namespace ${NAMESPACE})"
kubectl create namespace "${NAMESPACE}" --dry-run=client -o yaml | kubectl apply -f -
helm upgrade --install northstar ./helm/northstar \
  --namespace "${NAMESPACE}" \
  --set factory.tag="${VERSION}" \
  --set brain.tag="${VERSION}" \
  --wait --timeout 10m

echo "==> Post-install verification"
kubectl -n "${NAMESPACE}" rollout status deploy/factory
kubectl -n "${NAMESPACE}" rollout status deploy/brain
kubectl -n "${NAMESPACE}" get pods
echo "==> Done. Run 'make gpu-smoke' against the cluster to validate real NIMs."
