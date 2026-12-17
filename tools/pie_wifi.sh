#!/usr/bin/env bash
# Private, offline module build from a reviewed source revision. Never loads a module.
set -euo pipefail
base=$(realpath "${1:?Indicá la carpeta con linux/ y out/ generada por linux44.sh}")
source_tree=$(realpath "${2:?Indicá el repositorio de paolosabatino/ssv6x5x}")
rev=a3e896fe70bb9425280af46a4d1aa9ef12644168
cd "$base"
test -s out/Module.symvers
grep -Fx 'CONFIG_MODVERSIONS=y' out/.config
grep -F '4.4.194' out/include/generated/utsrelease.h
work=$(mktemp -d "$base/ssv-lab.XXXXXXXX")
git -C "$source_tree" archive "$rev" | tar -xf - -C "$work"
sed -i 's/^ccflags-y += -Werror$/ccflags-y += -Werror -Wno-error=address/' "$work/config_common.mak"
make ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- CC=arm-linux-gnueabihf-gcc \
    -C linux O="$base/out" -j"${JOBS:-4}" HOSTCFLAGS="-O2 -fcommon" \
    KCFLAGS="-march=armv7-a -fcommon -Wno-error=incompatible-pointer-types -Wno-error=implicit-function-declaration -Wno-error=int-conversion" \
    M="$work" KBUILD_TOP="$work" CONFIG_SSV6X5X=m modules
file "$work/ssv6x5x.ko"
python3 - "$work/ssv6x5x.ko" <<'PY'
import pathlib
import subprocess
import sys
import tempfile
from struct import iter_unpack

ko = sys.argv[1]
exports = {}
for line in pathlib.Path("out/Module.symvers").read_text().splitlines():
    crc, name, *_ = line.split()
    exports[name] = int(crc, 16)
with tempfile.TemporaryDirectory() as tmp:
    raw = pathlib.Path(tmp) / "versions"
    subprocess.run(["arm-linux-gnueabihf-objcopy", "-O", "binary", "-j", "__versions", ko, raw], check=True)
    required = {name.split(b"\0")[0].decode(): crc for crc, name in iter_unpack("<I60s", raw.read_bytes())}
imports = subprocess.check_output(["arm-linux-gnueabihf-nm", "-u", ko], text=True)
symbols = {line.split()[1] for line in imports.splitlines() if line.split()[0]=="U"}
mismatch = {n for n in symbols | {"module_layout"} if n not in required or exports.get(n) != required[n]}
if not symbols or mismatch:
    sys.exit("Revisar símbolos y CRC " + ", ".join(sorted(mismatch)))
print(len(symbols), "símbolos con CRC coincidente. Sin ensayo de radio ni instalación.")
PY
