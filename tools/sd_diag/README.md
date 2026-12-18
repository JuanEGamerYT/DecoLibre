# Diagnóstico de arranque en microSD para R329Q_V8.1

Laboratorio local. No instala Android ni intenta restaurar la eMMC. Antes del ensayo físico, guardar un respaldo del dispositivo fuera de la tarjeta. El contenido de la tarjeta de prueba se reemplaza al grabar la imagen. El código de arranque de terceros se ejecuta antes de que Linux desactive la eMMC. No se ha comprobado la recuperación física.

## Qué cambia

La imagen original usaba U-Boot 2026.04 de Armbian, GPT y ext2. Multitool arrancó físicamente con U-Boot 2022.04, MBR y FAT. En esa sesión el controlador de video reportó POST_BUF_EMPTY en 3840 × 2160 a 60 Hz. El problema de señal de DecoLibre aún no tiene causa determinada.

Se reutilizan los primeros 16 MiB de la imagen conocida de Multitool con una tabla MBR nueva y una única FAT16 de 64 MiB. Se usa boot.scr en lugar de extlinux para dejar evidencias. Los tres ensayos comparten el cargador, el initramfs de diagnóstico y la petición de HDMI a 1280 × 720 y 60 Hz. No se lanzan servicios de red. Solo se configura 169.254.120.122 en Ethernet para responder a ping. No es la dirección del Android de fábrica.

| Ensayo | Kernel | Árbol de hardware | Franja |
| --- | --- | --- | --- |
| A | DecoLibre | DecoLibre | verde |
| B | Multitool | Multitool con eMMC desactivada | azul |
| C | DecoLibre | Multitool con eMMC desactivada | amarilla |

Encender con HDMI, Ethernet y la tarjeta puesta, sin RESET. Esperar al menos dos minutos. La prueba vuelve a pintar la pantalla varias veces, guarda un informe y desmonta la FAT. No se apaga sola. Desenchufar antes de retirar la tarjeta. Cancelar cualquier solicitud de formateo de Windows.

En el primer intento no crear archivos de selección. Para el siguiente ensayo copiar DECO.ID a MODO-B.TXT o MODO-C.TXT en la misma partición. La presencia del archivo con nombre B tiene prioridad sobre C. Conservar DECO.ID. Para repetir un modo, guardar los resultados en la PC y quitar las marcas anteriores de ese modo antes de reintentar.

- BOOT-A.OK indica que el script pudo escribir una marca tras cargar DECO.ID.
- LOAD-A.OK significa que se leyeron kernel, árbol e initramfs antes de bootz.
- FAIL-A.TXT significa que una carga falló o bootz devolvió el control.
- INFO-A.TXT lo escribe el proceso inicial de Linux. Buscar FIN DIAG A y revisar la resolución, conexión y errores. Un resultado barras=0 indica escritura en fb0. No garantiza señal en el televisor.
- B y C usan sus propias letras. La ausencia de archivos no prueba un fallo de RAM. Puede faltar acceso de escritura o no haberse ejecutado el script. Para distinguir las etapas más tempranas hace falta captura serie.

Si funciona B pero A falla, probar C. Si funciona C, revisar primero el árbol de DecoLibre. Si funciona A, investigar por separado el cargador anterior, las particiones y el arranque de Android. Cambian varias condiciones respecto de la ROM original.

## Construcción privada

Se requiere Linux, Python 3.11, toolchain ARMv7 hard-float con libc estática, cpio, device-tree-compiler, dosfstools, mtools, util-linux y u-boot-tools. Preparar en una carpeta privada los binarios de laboratorio zImage y board.dtb y el ejecutable busybox estático de Debian armhf. Para la versión de [Multitool RK322x](https://forum.armbian.com/topic/34923-csc-armbian-for-rk322x-tv-box-boards/) usada en laboratorio, partir de una imagen descomprimida en archivo regular. No usar un dispositivo físico como origen.

```bash
dd if=multitool-lab.img of=mt.pre bs=1M count=16
dd if=multitool-lab.img of=mt-boot.fat bs=512 skip=170176 count=131072
mtype -i mt-boot.fat ::kernel.img >mt.kernel
mtype -i mt-boot.fat ::rk322x-box.dtb >mt.dtb
```

Desde la raíz del repositorio, ejecutar el comando siguiente. CC puede indicar el compilador cruzado y sus opciones.

```bash
python3 tools/sd_diag/build.py local/diag local/diag/Diagnostico.img
```

La herramienta exige entradas con huellas conocidas y no reemplaza archivos existentes. No publicar la imagen, binarios privados ni registros personales.

En QEMU ARM se ensayó el initramfs con kernel de prueba virtual y la selección de tarjeta adaptada a virtio en una copia. Se verificaron la escritura de fb0 virtual a 1280 × 720, el informe hasta FIN DIAG A y el desmontaje. La emulación omite el cargador Rockchip y los periféricos reales.
