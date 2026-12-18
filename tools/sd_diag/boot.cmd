# Only write markers on the FAT partition from which this script was loaded.
if test "${devtype}" = "mmc"; then
 if fatload mmc ${devnum}:${distro_bootpart} 0x61000000 DECO.ID; then
  if itest.l *0x61000000 == 0x2d394c44; then
   setenv diaglen ${filesize}
   setenv dlmode A
   setenv dlkernel DL.KRN
   setenv dlfdt DL.DTB
   if fatload mmc ${devnum}:${distro_bootpart} 0x61010000 MODO-B.TXT 1; then
    setenv dlmode B
    setenv dlkernel MT.KRN
    setenv dlfdt MT.DTB
   else
    if fatload mmc ${devnum}:${distro_bootpart} 0x61010000 MODO-C.TXT 1; then
     setenv dlmode C
     setenv dlfdt MT.DTB
    fi
   fi
   fatwrite mmc ${devnum}:${distro_bootpart} 0x61000000 BOOT-${dlmode}.OK ${diaglen}
   setenv bootargs console=ttyS2,115200 console=tty0 rdinit=/init video=HDMI-A-1:1280x720@60 loglevel=4 consoleblank=0 panic=0 dlmode=${dlmode}
   if fatload mmc ${devnum}:${distro_bootpart} ${kernel_addr_r} ${dlkernel}; then
    if fatload mmc ${devnum}:${distro_bootpart} ${fdt_addr_r} ${dlfdt}; then
     if fatload mmc ${devnum}:${distro_bootpart} ${ramdisk_addr_r} UINITRD; then
      fatwrite mmc ${devnum}:${distro_bootpart} 0x61000000 LOAD-${dlmode}.OK ${diaglen}
      bootz ${kernel_addr_r} ${ramdisk_addr_r} ${fdt_addr_r}
     fi
    fi
   fi
   fatwrite mmc ${devnum}:${distro_bootpart} 0x61000000 FAIL-${dlmode}.TXT ${diaglen}
  fi
 fi
fi
while true; do sleep 10; done
