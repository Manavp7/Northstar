#!/usr/bin/env bash
# Run on a CONNECTED build host. Produces a single tarball containing the engine
# images, the Helm chart, and (optionally) the NIM images, for transfer to an
# air-gapped site. No network is needed on the target.
set -euo pipefail

VERSION="${1:-0.1.0}"
OUT="northstar-airgap-${VERSION}.tar.gz"
WORK="$(mktemp -d)"
REGISTRY="${REGISTRY:-registry.local}"

echo "==> Building engine images (${VERSION})"
docker build -f platform/docker/factory.Dockerfile -t "${REGISTRY}/northstar/factory:${VERSION}" .
docker build -f platform/docker/brain.Dockerfile   -t "${REGISTRY}/northstar/brain:${VERSION}" .

echo "==> Saving images"
mkdir -p "${WORK}/images"
docker save "${REGISTRY}/northstar/factory:${VERSION}" -o "${WORK}/images/factory.tar"
docker save "${REGISTRY}/northstar/brain:${VERSION}"   -o "${WORK}/images/brain.tar"

# Optionally include the NIM images you are entitled to (set NIM_IMAGES="a b c").
if [[ -n "${NIM_IMAGES:-}" ]]; then
  echo "==> Saving NIM images"
  i=0
  for img in ${NIM_IMAGES}; do
    docker pull "$img"
    docker save "$img" -o "${WORK}/images/nim_${i}.tar"
    i=$((i+1))
  done
fi

echo "==> Bundling Helm chart + SBOMs"
cp -r platform/helm "${WORK}/helm"
cp -r platform/observability "${WORK}/observability"
[[ -f sbom.spdx.json ]] && cp sbom.spdx.json "${WORK}/" || true
cp platform/installer/airgap-install.sh "${WORK}/"

echo "==> Writing manifest"
cat > "${WORK}/MANIFEST.txt" <<EOF
northstar airgap bundle
version: ${VERSION}
built: $(date -u +%FT%TZ)
images: factory, brain $( [[ -n "${NIM_IMAGES:-}" ]] && echo "+ NIMs" )
EOF

tar -czf "${OUT}" -C "${WORK}" .
rm -rf "${WORK}"
echo "==> Wrote ${OUT}"
echo "    Verify image signatures with cosign before transfer (see release.yml)."
