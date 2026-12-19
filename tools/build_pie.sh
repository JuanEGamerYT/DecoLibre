#!/usr/bin/env bash
# Android 9 R329Q ARM system only. No device access or root.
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
goals=(systemimage)
if [[ ${DECO_MEDIA_LAB:-false} == true ]]; then
    test "${DECO_RAM_LAB:-false}" = true
    test "${DECO_RAM_ONLY:-false}" != true
fi
if [[ ${DECO_RAM_LAB:-false} == true ]]; then
    test "${RUNNER_ENVIRONMENT:-}" = github-hosted
    python3 "$repo_root/tools/ram_lab.py" "$tree"
    if [[ ${DECO_MEDIA_LAB:-false} == true ]]; then
        python3 "$repo_root/tools/media_lab.py" "$tree"
        python3 "$repo_root/tools/aurora.py" "$tree"
        python3 "$repo_root/tests/check_cec_audio.py" "$tree/frameworks/base/services/core/java/com/android/server/audio/AudioService.java"
        python3 "$repo_root/tools/video_rgb.py" "$tree"
        bash "$repo_root/aurora/test.sh" "$tree"
    fi
    goals+=(ramdisk simg2img)
    if [[ ${DECO_RAM_ONLY:-false} == true ]]; then
        goals=(ramdisk)
    fi
fi
export OUT_DIR="$tree/out-decolibre9"
source build/envsetup.sh
lunch decolibre9_arm-user
[[ $(get_build_var TARGET_ARCH) == arm && $(get_build_var PLATFORM_SDK_VERSION) == 28 && $(get_build_var TARGET_BUILD_VARIANT) == user ]]
[[ $(get_build_var TARGET_COPY_OUT_VENDOR) == system/vendor && $(get_build_var TARGET_DEVICE) == r329q_v81 ]]
m -j"${JOBS:-4}" "${goals[@]}"
product=$(get_build_var PRODUCT_OUT)
if [[ ${DECO_RAM_ONLY:-false} == true ]]; then
    test "${DECO_RAM_LAB:-false}" = true
    test -s "$product/root/sepolicy"
    test -s "$product/root/verity_key"
    test -s "$product/root/init.rk30board.rc"
    test -s "$product/ramdisk.img"
    exit 0
fi
test -s "$product/system.img"
if [[ ${DECO_RAM_LAB:-false} == true ]]; then
    test -s "$product/ramdisk.img"
    test -s "$product/root/init.rk30board.rc"
    test -s "$product/root/verity_key"
    test -s "$product/system/vendor/lib/hw/audio.primary.rk30board.so"
    test -s "$product/system/vendor/lib/hw/gralloc.default.so"
    test -s "$product/system/vendor/bin/hw/android.hardware.keymaster@4.0-service"
    if [[ ${DECO_MEDIA_LAB:-false} == true ]]; then
        vendor="$product/system/vendor"
        test -s "$vendor/bin/dlhdmi"
        test -s "$vendor/etc/init/dlhdmi.rc"
        test -s "$vendor/bin/hw/android.hardware.tv.cec@1.0-service"
        test -s "$vendor/lib/hw/hdmi_cec.rk30board.so"
        test -s "$vendor/lib/hw/android.hardware.tv.cec@1.0-impl.so"
        test -s "$product/root/ueventd.rk30board.rc"
        test -s "$product/system/priv-app/TvSettings/TvSettings.apk"
        test -s "$vendor/bin/hw/android.hardware.drm@1.0-service"
        test -s "$vendor/etc/init/android.hardware.drm@1.0-service.rc"
        test -s "$vendor/lib/hw/android.hardware.drm@1.0-impl.so"
        test -s "$vendor/lib/mediadrm/libdrmclearkeyplugin.so"
        grep -aFq 'DLMedia framebuffer' "$vendor/lib/hw/android.hardware.graphics.composer@2.1-impl.so"
    fi
    grep -Fq 'samplingRates="48000"' "$product/system/vendor/etc/primary_audio_policy_configuration.xml"
    "$OUT_DIR/host/linux-x86/bin/simg2img" "$product/system.img" "$product/system.raw"
    mv "$product/system.img" "$product/system.sparse"
    mv "$product/system.raw" "$product/system.img"
fi
test -d "$product/system/vendor" && ! test -L "$product/system/vendor" || exit 1
test "$(stat -c %s "$product/system.img")" -le 3221225472
test -s "$product/system/app/DecoLibre9Home/DecoLibre9Home.apk"
grep -Fx 'ro.build.type=user' "$product/system/build.prop"
sha256sum "$product/system.img"
echo 'Imagen de sistema de laboratorio sin soporte de arranque para R329Q. No instalar.'
