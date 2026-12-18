#!/bin/bash
# Offline serial test only. Provide a virtual kernel, never the hardware zImage.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
for input in "${1:?disk image}" "${2:?ramdisk}" "${3:?virtual zImage}" "${4:?board DTB}"; do
    [[ -f "$input" ]] || exit 2
done
disk=$(realpath "$1")
rd=$(realpath "$2")
kernel=$(realpath "$3")
board=$(realpath "$4")
[[ $disk != *,* ]] || exit 2
mkdir -p "$root/local"
out=$(mktemp -d "$root/local/arm-test-XXXXXXXX")
cd "$out"
echo "$out/android.log"
qemu=(qemu-system-arm -nodefaults -display none -monitor none -net none -serial stdio
      -m 1024 -smp 4 -cpu cortex-a7 -no-reboot)
args=(-global virtio-mmio.force-legacy=false -device virtio-rng-device -kernel "$kernel" -initrd "$rd" -drive if=none,file="$disk",format=raw,snapshot=on,id=sys -device virtio-blk-device,drive=sys -device virtio-gpu-device,xres=1280,yres=720 -device virtio-keyboard-device)
"${qemu[@]}" -machine virt,dumpdtb=pie.dtb "${args[@]}"
a=/firmware/android
b=a003c00.virtio_mmio
fdtput -p -ts pie.dtb $a compatible android,firmware
fdtput -ts pie.dtb $a boot_devices $b
fdtput -p -ts pie.dtb $a/fstab compatible android,fstab
for prop in compatible dev type mnt_flags fsmgr_flags; do
 fdtput -p -ts pie.dtb $a/fstab/system "$prop" "$(fdtget -ts "$board" $a/fstab/system "$prop")"
done
r=/reserved-memory
fdtput -p -tx pie.dtb $r '#address-cells' 2
fdtput -tx pie.dtb $r '#size-cells' 2
fdtput pie.dtb $r ranges
fdtput -p -tx pie.dtb $r/display@68000000 reg 0 68000000 0 400000
fdtput pie.dtb $r/display@68000000 no-map
p=/framebuffer@68000000
fdtput -p -ts pie.dtb $p compatible simple-framebuffer
fdtput -tx pie.dtb $p reg 0 68000000 0 400000
fdtput -tu pie.dtb $p width 1280
fdtput -tu pie.dtb $p height 720
fdtput -tu pie.dtb $p stride 5120
fdtput -ts pie.dtb $p format a8b8g8r8
status=0
timeout 900 "${qemu[@]}" -machine virt "${args[@]}" -dtb pie.dtb -append "earlycon=pl011,0x9000000 console=ttyAMA0 initcall_blacklist=sip_firmware_init loglevel=8 panic=1 androidboot.hardware=rk30board androidboot.console=ttyAMA0 androidboot.bootdevice=$b" >android.log 2>&1 || status=$?
[[ $status == 0 || $status == 124 ]] || exit "$status"
python3 "$root/tools/boot_log.py" android.log
