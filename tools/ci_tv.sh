#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tree=$(mktemp -d)
trap 'rm -rf "$tree"' EXIT
fetch() {
    local src=$1 file=$2 dest=$3 sha=$4
    mkdir -p "$tree/$(dirname "$dest")"
    curl --retry 3 -fsSL "https://android.googlesource.com/$src/+/android-16.0.0_r1/$file?format=TEXT" | base64 -d > "$tree/$dest"
    echo "$sha  $tree/$dest" | sha256sum -c -
}
fetch device/google/atv products/gsi_tv_base.mk device/google/atv/products/gsi_tv_base.mk 8ac914ec861407aafc11030a140358883f43ec93f31b1b6c1aad4378c9efc035
fetch platform/build target/board/generic/BoardConfig.mk build/make/target/board/generic/BoardConfig.mk bca69458bb6378357f74cc7ee444acedaabedf0a703861ad6b2b3b0d9158dfd3
fetch platform/build target/board/BoardConfigGsiCommon.mk build/make/target/board/BoardConfigGsiCommon.mk 8c15b36a409647a5fa7b26553588e6028226e4ed8f9b04c5c3a3dffed7a8cd2f
fetch platform/build target/product/gsi_release.mk build/make/target/product/gsi_release.mk 2813439928dd3d8585426cc9c35b1ae46b87531663055ac43800e78b3cd0cdb5
python3 tools/aosp_tv.py "$tree"
mkdir build/tv-lab
tar -C "$tree" -czf build/tv-lab/DecoLibre-TV-fuentes.tar.gz device/decolibre/tv
cp build/DecoLibre-debug.apk docs/AOSP_TV.md LICENSE build/tv-lab/
cd build/tv-lab
git rev-parse HEAD > commit.txt
echo 'APK de desarrollo y fuentes del producto. Falta compilar Android y adaptar el hardware. No instalar desde recovery.' > LEEME.txt
sha256sum * > ../tv-checksums
mv ../tv-checksums SHA256SUMS
sha256sum -c SHA256SUMS
if [[ -n ${GITHUB_STEP_SUMMARY:-} ]]; then
    echo 'APK y fuentes de DecoLibre preparados para AOSP 16. Sin system.img ni instalador.' >> "$GITHUB_STEP_SUMMARY"
fi
