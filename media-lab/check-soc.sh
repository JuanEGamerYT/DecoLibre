#!/usr/bin/env bash
# Compile only the pinned MPP table + matcher. Skip the logging hook and driver constructors.
set -euo pipefail
src=$(realpath "${1:?Ruta de libmpp preparada por stage_mpp.py}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
awk '/^static const MppSocInfo \*check_soc_info/ {f=1}
     !/sys_dbg_platform\(/ {print}
     f && /^}/ {exit}' "$src/osal/mpp_soc.c" > "$tmp/matcher.c"
cat >>"$tmp/matcher.c" <<'C'
#include <stdio.h>
int main(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        const MppSocInfo *soc = check_soc_info(argv[i]);
        if (i == 1) {
            if (!soc || !soc->dec_caps[0]) return 2;
            const MppDecHwCap *cap = soc->dec_caps[0];
            if (cap->type != VPU_CLIENT_RKVDEC || !(cap->cap_coding & HAVE_HEVC)
                || !cap->cap_10bit) return 3;
            fprintf(stderr, "MPP table · RKVDEC, HEVC, 10-bit capability (not a playback test)\n");
        }
        puts(soc ? soc->compatible : "-");
    }
}
C
cc -O2 -Wl,--gc-sections -ffunction-sections -fdata-sections \
    -I"$src"/{inc,osal,osal/inc,osal/driver/inc,mpp/inc,mpp/base/inc,mpp/common,kmpp/inc,kmpp/base/inc} \
    "$tmp/matcher.c" -o "$tmp/probe"
id="rockchip,rk3228a-box rockchip,rk3229"
if [[ $# -gt 1 ]]; then id=$(fdtget -ts "$2" / compatible); fi
"$tmp/probe" "$id" rockchip,rk3229 rockchip,rk3228h unlisted >"$tmp/actual"
printf '%s\n' rk3228 rk3229 rk3228h - | diff -u - "$tmp/actual"
cat "$tmp/actual"
