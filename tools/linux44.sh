#!/usr/bin/env bash
# Linux ARMv7 for Android 9, upstream Rockchip configuration, no flashing.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p local/pie-kernel
cd local/pie-kernel
rev=9ead5f3cbd6e0abd0ac70002205993c953c227ea
export ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf-
export KBUILD_BUILD_USER=decolibre KBUILD_BUILD_HOST=pie
if [[ ! -d linux ]]; then
    curl -fsSL --retry 3 "https://codeload.github.com/rockchip-linux/kernel/tar.gz/$rev" -o source.tar.gz
    echo '01b1e5cd13fad6b94609707c75172d8ad0b01c9604c14a6613ba8e3fb7d5af7d  source.tar.gz' | sha256sum -c -
    mkdir linux
    tar -xf source.tar.gz --strip-components=1 -C linux
    touch "linux/.decolibre-$rev"
fi
test -f "linux/.decolibre-$rev"
sed -i 's/#alloc, #execinstr/"ax"/; s/#alloc$/"a"/' linux/arch/arm/{mm/proc-v7.S,boot/compressed/head.S,boot/compressed/piggy.lzo.S}
mkdir -p out
build() {
    make CC=arm-linux-gnueabihf-gcc -C linux O="$PWD/out" -j"${JOBS:-4}" HOSTCFLAGS="-O2 -fcommon" \
        KCFLAGS="-march=armv7-a -fcommon -Wno-error=incompatible-pointer-types -Wno-error=implicit-function-declaration -Wno-error=int-conversion" "$@"
}
build rockchip_aarch32_defconfig
for option in ANDROID_BINDER_IPC SECURITY_SELINUX MALI400 ROCKCHIP_REMOTECTL_PWM; do
    grep -Fx "CONFIG_$option=y" out/.config
done
grep -Fx 'CONFIG_ANDROID_VERSION=0x09000000' out/.config
build -k zImage rk3229-evb-android.dtb
grep -F '4.4.194' out/include/generated/utsrelease.h
file out/arch/arm/boot/zImage
test "$(od -An -tx1 -j36 -N4 out/arch/arm/boot/zImage | tr -d ' ')" = 18286f01
