if test "${devtype}" = "mmc"; then
 if fatload mmc ${devnum}:${distro_bootpart} ${kernel_addr_r} DL.KRN; then
  if fatload mmc ${devnum}:${distro_bootpart} ${fdt_addr_r} PIE.DTB; then
   if fatload mmc ${devnum}:${distro_bootpart} ${ramdisk_addr_r} UINITRD; then
    setenv bootargs console=ttyS2,115200 console=tty0 androidboot.hardware=rk30board androidboot.console=ttyS2 androidboot.bootdevice=30000000.dwmmc video=HDMI-A-1:1280x720@60 consoleblank=0 rootwait panic=0
    bootz ${kernel_addr_r} ${ramdisk_addr_r} ${fdt_addr_r}
   fi
  fi
 fi
fi
while true; do sleep 10; done
