#!/usr/bin/env bash
# Usage: bash kernel.sh source.tar.gz /new/build/path
set -euo pipefail
here=$(dirname "$(realpath "$0")")
echo "01b1e5cd13fad6b94609707c75172d8ad0b01c9604c14a6613ba8e3fb7d5af7d  $1" | sha256sum -c -
mkdir "$2"
mkdir "$2/linux" "$2/out"
tar -xzf "$1" --strip-components=1 -C "$2/linux"
cd "$2"
sed -i 's/#alloc, #execinstr/"ax"/; s/#alloc$/"a"/' linux/arch/arm/{mm/proc-v7.S,boot/compressed/head.S,boot/compressed/piggy.lzo.S}
patch -p1 -d linux < "$here/hdmi.patch"
cp "$here/kernel.config" out/.config
export ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf-
export KBUILD_BUILD_USER=decolibre KBUILD_BUILD_HOST=lab
export KBUILD_BUILD_TIMESTAMP="2026-12-19 00:00:00 UTC" LC_ALL=C
build() {
    make CC=arm-linux-gnueabihf-gcc -C linux O="$PWD/out" -j"${JOBS:-4}" HOSTCFLAGS="-O2 -fcommon" \
        KCFLAGS="-march=armv7-a -fcommon -Wno-error=incompatible-pointer-types -Wno-error=implicit-function-declaration -Wno-error=int-conversion -ffile-prefix-map=$PWD=/build" "$@"
}
build olddefconfig
build zImage
sha256sum out/arch/arm/boot/zImage
