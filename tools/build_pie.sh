#!/usr/bin/env bash
# Android 9 generic ARM system only. No device access or root.
set -eo pipefail
repo_root=$(cd "$(dirname "$0")/.." && pwd)
tree=$(realpath "${1:?Indicá la raíz de AOSP android-9.0.0_r61}")
if [[ $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'El árbol AOSP 9 incluye herramientas para Linux x86_64.' >&2
    exit 2
fi
cd "$tree"
test -f build/envsetup.sh
python3 "$repo_root/tools/pie.py" "$tree"
export OUT_DIR="$tree/out-decolibre9"
source build/envsetup.sh
lunch decolibre9_arm-user
[[ $(get_build_var TARGET_ARCH) == arm && $(get_build_var PLATFORM_SDK_VERSION) == 28 && $(get_build_var TARGET_BUILD_VARIANT) == user ]]
m -j"${JOBS:-4}" systemimage
product=$(get_build_var PRODUCT_OUT)
test -s "$product/system.img"
test -s "$product/system/app/DecoLibre9Home/DecoLibre9Home.apk"
grep -Fx 'ro.build.type=user' "$product/system/build.prop"
sha256sum "$product/system.img"
echo 'Imagen genérica de laboratorio sin soporte de arranque para R329Q. No instalar.'
