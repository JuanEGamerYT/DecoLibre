# Crear la microSD de Aurora V0.3

[Inicio](../../README.md) · [Guía de grabación](../../docs/MICROSD.md) · [Pantalla y memoria](../README.md)

Para la placa **R329Q_V8.1 con RK3228A y 1 GiB de RAM**. Esta preview usa gráficos por software. Tené a mano un teclado USB y Ethernet. El mando del Kanji, el módulo de Wi‑Fi, los servicios de Google y las apps comerciales quedan fuera de este paquete. No uses cuentas personales.

## Generar el archivo para Rufus, Imager o Etcher

1. Descargá el ZIP de la [preview](https://github.com/JuanEGamerYT/DecoLibre/releases), verificá su SHA‑256 y extraelo en una carpeta local con 6 GB libres. Necesitás Python 3.10 o posterior.
2. En esa carpeta colocá el archivo original [Multitool para RK322x](https://apt.undo.it:7243/multitool-rk322x.xz) del [proyecto de Jock](https://forum.armbian.com/topic/34923-csc-armbian-for-rk322x-tv-box-boards/). Conservalo comprimido. Solo se acepta la versión con SHA‑256 `8964182ebbccab55686766bf7b5a0f6a290f3e5a73df85e05fb1c0b5f385c5fc`. Si cambia la descarga o falla la validación TLS, detenete.
3. Desde la carpeta extraída ejecutá el comando de tu sistema. No requiere permisos de administrador ni una tarjeta conectada.

**Windows · PowerShell**

```powershell
py -3 .\preparar.py .\multitool-rk322x.xz
```

**Linux o macOS**

```sh
python3 preparar.py multitool-rk322x.xz
```

4. Esperá el mensaje **Imagen verificada** y compará la suma con la de la publicación. Si el archivo ya existe, el programa se detiene para conservarlo.
5. Grabá únicamente `DecoLibre-Aurora-V0.3-R329Q.img` en una microSD vacía de 8 GB o más siguiendo la [guía](../../docs/MICROSD.md). Nunca selecciones Aurora.dl ni el XZ. La primera prueba debe hacerse sin iniciar una instalación interna.

## Qué genera

El programa recupera el arranque y la descripción de placa del XZ verificado. Aplica al árbol de hardware los cambios para Android, habilita la salida inicial HDMI y deshabilita los controladores de eMMC y NAND en el árbol que recibe Linux. La imagen contiene arranque FAT de 96 MiB, sistema de 3072 MiB y datos ext4 de 768 MiB. El espacio restante queda sin asignar. Conservá un respaldo y una vía de recuperación antes de probar.

## Para quienes compilan

El ZIP de fuentes de GitHub contiene el código. El paquete de la preview incluye la base generada. Para regenerarla en Linux usá Python 3.11 con cryptography, herramientas ARM GNU, flex, bison, libssl-dev, bc, device-tree-compiler, u-boot-tools, dosfstools, mtools, gdisk, e2fsprogs, cryptsetup y las herramientas de la [auditoría](../../docs/AUDITORIA-PIE.md).

```sh
bash aurora/sd/kernel.sh source.tar.gz /var/tmp/aurora-build
python3 aurora/sd/paquete.py directorio-aosp /var/tmp/aurora-build/out/arch/arm/boot/zImage multitool-rk322x.xz salida
cp aurora/sd/preparar.py salida/
```

Usá directorios nuevos. El primero compila [Linux Rockchip 4.4](https://github.com/rockchip-linux/kernel/tree/9ead5f3cbd6e0abd0ac70002205993c953c227ea) con la configuración y el parche HDMI incluidos. El segundo necesita los archivos públicos system.img sin comprimir y ramdisk.img de la misma ejecución. Verifica dm-verity, genera la tabla GPT, compara las particiones escritas y retira del paquete el cargador y el árbol de Multitool. Los identificadores de las particiones y las fechas varían por construcción. Cada paquete conserva su propia suma final.
