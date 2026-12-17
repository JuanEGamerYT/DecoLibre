#!/usr/bin/env bash
# Compara el hardware declarado por dos placas de laboratorio. Sin acceso a discos físicos.
set -euo pipefail
src=$(realpath "${1:?Indicá las fuentes de Linux 4.4 de Rockchip}")
dts="$src/arch/arm/boot/dts"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
for board in rk3228-evb rk3229-evb-android; do
    dtb="$out/$board.dtb"
    cpp -nostdinc -undef -D__DTS__ -x assembler-with-cpp -I "$src/include" -I "$dts" "$dts/$board.dts" |
        dtc -I dts -O dtb -o "$dtb" -
    echo "$board"
    for node in dwmmc@30000000 dwmmc@30010000 dwmmc@30020000 hdmi@200a0000 pwm@110b0030; do
        status=$(fdtget -d desconocido "$dtb" "/$node" status)
        width=$(fdtget -d - "$dtb" "/$node" bus-width)
        printf '%s %s bus-width=%s\n' "$node" "$status" "$width"
    done
    printf 'Wi-Fi '
    fdtget -d desconocido "$dtb" /wireless-wlan wifi_chip_type
    fdtget -l "$dtb" /pwm@110b0030 | awk '/^ir_key[0-9]+$/ {n++} END {print "Perfiles IR", n+0}'
done
