#!/usr/bin/env bash
# Compile the pinned sources for Pie separately from the ROM.
set -euo pipefail
cd "$(dirname "$0")/.."
ndk=${ANDROID_NDK_HOME:?Android NDK}
src=$(python3 tools/stage_mpp.py "${1:?Archivo de fuentes MPP}")
bash media-lab/check-soc.sh "$src"
out=$(mktemp -d local/mpp-build.XXXXXX)
cmake -S "$src" -B "$out" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$ndk/build/cmake/android.toolchain.cmake" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
    -DANDROID_ABI=armeabi-v7a -DANDROID_PLATFORM=android-28 -DANDROID_STL=c++_static \
    -DMPP_PROJECT_NAME=mpp -DVPU_PROJECT_NAME=vpu -DHAVE_DRM=ON -DBUILD_TEST=OFF
cmake --build "$out" --parallel 3 --target vpu
mkdir -p local/mpp-arm
for lib in "$out/mpp/libmpp.so" "$out/mpp/legacy/libvpu.so"; do
    readelf -h "$lib" > "$out/elf"
    grep -E 'Class: +ELF32' "$out/elf"
    grep -E 'Machine: +ARM$' "$out/elf"
    readelf -d "$lib" | grep -E 'NEEDED|SONAME'
    cp "$lib" local/mpp-arm/
done
readelf --dyn-syms -W local/mpp-arm/libmpp.so | grep -E ' GLOBAL +DEFAULT +[0-9]+ +mpp_create$'
(cd local/mpp-arm && sha256sum lib*.so >SHA256SUMS)
cp -R "$src/LICENSES" local/mpp-arm/
cp tools/stage_mpp.py local/mpp-arm/
printf '%s\n' 'Rockchip MPP aa16300bc41e713432b3c97edfc334d7ae9a50ba' \
    'https://github.com/rockchip-linux/mpp' \
    'DecoLibre changes in stage_mpp.py: RK3228A identification, local version generation.' >local/mpp-arm/NOTICE
