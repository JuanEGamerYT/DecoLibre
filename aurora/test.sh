#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tree=$(realpath "${1:?AOSP Pie r61}")
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
d="$tree/external/libdrm"
opts=(-std=gnu11 -O2 -Werror -Wall -Wextra -Wno-unused-parameter -Wno-unused-function
    -ffunction-sections -fdata-sections -Wl,--gc-sections -I"$d" -I"$d/include/drm"
    -I"$tree/hardware/libhardware/include" -I"$tree/system/core/libsystem/include"
    -I"$tree/system/core/libcutils/include" -I"$out")
mkdir -p "$out/linux"
if [[ -f "$tree/bionic/libc/kernel/uapi/linux/cec.h" ]]; then
    cp "$tree/bionic/libc/kernel/uapi/linux/cec.h" "$out/linux/"
fi
for unit in display cec; do
    cc "${opts[@]}" -pthread "tests/aurora_$unit.c" -o "$out/$unit"
done
cc -Wall -Werror tests/mali_diag.c -o "$out/mali_diag"
"$out/mali_diag"
"$out/cec"
"$out/display" timeout
