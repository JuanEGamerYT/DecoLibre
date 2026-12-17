#!/usr/bin/env bash
# Compilación de laboratorio ARMv7 para comparar la ABI. Sin acceso a discos físicos.
set -eu
cd "$(dirname "$0")/.."
root="$PWD/local/rk310"
src="$root/kernel"
out="$root/out"
rev=6c04d006ae881944d32c19e68b992d0bd5ab4fde
export ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf-
export KBUILD_BUILD_USER=decolibre KBUILD_BUILD_HOST=lab
mkdir -p "$root"
if [[ ! -d "$src" ]]; then
    curl -fLsS --retry 2 "https://codeload.github.com/rockchip-linux/kernel/tar.gz/$rev" -o "$root/kernel.tar.gz"
    echo "161f577dfa454ef93294b659605e66935697351e8e282d9c74911a03b814b36f  $root/kernel.tar.gz" | sha256sum -c -
    temp=$(mktemp -d "$root/src.XXXXXXXX")
    tar -xzf "$root/kernel.tar.gz" -C "$temp" --strip-components=1
    # Compatibilidad con binutils 2.44 y GCC 14. Se conserva la comprobación de registros ARM.
    sed -i 's/#alloc, #execinstr/"ax"/' "$temp/arch/arm/mm/proc-v7.S" "$temp/arch/arm/boot/compressed/head.S"
    sed -i 's/register const typeof(\*(p)) __r2/register typeof(*(p)) __r2/' "$temp/arch/arm/include/asm/uaccess.h"
    sed -i 's/^ccflags-y+=-Werror$/ccflags-y+=-Werror -Wno-error=attributes/' "$temp"/security/optee_linuxdriver/{core,armtz}/Makefile
    sed -i 's|$(src)|$(srctree)/$(src)|g' "$temp"/drivers/gpu/arm/mali400/{mali,ump}/Kbuild
    sed -i '/--defsym=_GLOBAL_OFFSET_TABLE_=_GLOBAL_OFFSET_TABLE_/d; /OBJCOPYFLAGS_pie_stage3.o += -j "\.pie\.\*"/s/$/ -j "*UND*"/' "$temp/pie/Makefile"
    sed -i 's/^$(obj)\/pie.elf: $(obj)\/pie_stage3.o $(KBUILD_PIE_LDS)$/$(obj)\/pie.elf: $(obj)\/pie_stage3.o | $(KBUILD_PIE_LDS)/' "$temp/pie/Makefile"
    sed -i 's/\.piggydata,#alloc/.piggydata,"a"/' "$temp/arch/arm/boot/compressed/piggy.lzo.S"
    touch "$temp/.decolibre-$rev"
    mv "$temp" "$src"
fi
if [[ ! -f "$src/.decolibre-$rev" ]]; then
    echo "No se modifica un árbol de fuentes ajeno al script." >&2
    exit 1
fi
mkdir -p "$out"
mkdir -p "$out/drivers/net/wireless/rockchip_wlan/wifi_sys"
build() {
    make CC=arm-linux-gnueabihf-gcc -C "$src" O="$out" HOSTCFLAGS="-O2 -fcommon -std=gnu11" \
        KCFLAGS="-march=armv7-a -std=gnu89 -fcommon -Wno-error=incompatible-pointer-types -Wno-error=implicit-function-declaration -Wno-error=int-conversion" \
        -j"${JOBS:-4}" "$@"
}
if [[ ! -f "$out/.config" ]]; then build rockchip_defconfig; fi
build prepare modules_prepare
build drivers/input/remotectl/rockchip_pwm_remotectl.o drivers/mmc/host/dw_mmc-rockchip.o
if [[ "${1:-}" == "--kernel" ]]; then
    build zImage
    file "$out/arch/arm/boot/zImage"
fi
