#!/usr/bin/env bash
# Build only the generic Android TV system on a dedicated AOSP checkout.
set -eo pipefail
repo_root=$(cd "$(dirname "$0")/.." && pwd)
tree=$(realpath "${1:?Indicá la raíz de AOSP android-16.0.0_r1}")
if [[ $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'AOSP requiere un host Linux x86_64. Se puede preparar el producto con tools/aosp_tv.py.' >&2
    exit 2
fi
cd "$tree"
test -f build/envsetup.sh || { echo 'Falta build/envsetup.sh' >&2; exit 2; }
python3 "$repo_root/tools/aosp_tv.py" "$tree"
export OUT_DIR="$tree/out-decolibre-tv"
source build/envsetup.sh
lunch decolibre_tv_arm aosp_current userdebug
[[ $(get_build_var TARGET_ARCH) == arm && $(get_build_var PLATFORM_SDK_VERSION) == 36 ]]
m systemimage
image="$(get_build_var PRODUCT_OUT)/system.img"
test -s "$image"
sha256sum "$image"
echo 'GSI de laboratorio. Incompatible con el sistema de fábrica de la R329Q_V8.1.'
