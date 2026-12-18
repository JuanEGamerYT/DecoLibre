#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Build ARM32 programs only. No device access or modification of Android files.
set -eu
: "${1:?Directorio de bibliotecas ARM de Pie}"
: "${2:?Directorio de salida nuevo}"
src=$(dirname "$(realpath "$0")")
lib=$(realpath "$1")
out=$(realpath -m "$2")
font=${FONT:-/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf}
cc=${CC:-arm-linux-gnueabihf-gcc}
for name in libgui libbinder libutils libc; do
    readelf -h "$lib/$name.so" | grep -Eq 'Machine: +ARM$' || exit 1
done
mkdir "$out"
mkdir "$out/early" "$out/anim"
for stage in early anim; do
    python3 "$src/frames.py" "$src/../../../../android/res/drawable-nodpi/wordmark.png" \
        "$font" "$out/$stage/logo.h" "$stage"
done
sed 's/220/HEIGHT/g' "$src/../snapshot/splash.c" > "$out/early/first.c"
# CC can contain a cross compiler followed by sysroot flags.
$cc -static -Os -s -Wall -Werror "$out/early/first.c" -o "$out/splash"
$cc -march=armv7-a -marm -mfloat-abi=softfp -mfpu=neon -nostdlib -fPIE -pie \
    -Os -s -Wall -Werror -I "$out/anim" "$src/boot.c" \
    -Wl,--no-undefined,--allow-shlib-undefined,-dynamic-linker,/system/bin/linker,-z,relro,-z,now,-z,noexecstack \
    "$lib/libgui.so" "$lib/libbinder.so" "$lib/libutils.so" "$lib/libc.so" -o "$out/bootanimation"
