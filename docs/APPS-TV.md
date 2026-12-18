# Aplicaciones de TV en DecoLibre 9

La compilación pública es AOSP ARMv7, API 28. No incorpora servicios de Google ni binarios privados. La variante local de pruebas puede montar una cuarta partición ext4 en /oem, en modo de solo lectura. Android examina /oem/app durante el arranque. No se usa priv-app ni se conceden permisos de firma a estas aplicaciones. El contenido de esta partición no está cubierto por dm-verity de system.

## Conjunto privado

Preparar una carpeta local por aplicación. Usar solo APK sin modificar de los que se disponga legítimamente. Incluir base.apk y, si corresponde, los APK de arquitectura armeabi-v7a, densidad e idiomas, todos de la misma versión. No incluir cuentas ni datos de aplicaciones. No iniciar sesión con credenciales personales en la imagen de laboratorio.

| Carpeta | Aplicación | Identificador | Referencia para la firma |
| --- | --- | --- | --- |
| netflix | Netflix para TV | com.netflix.ninja | [Netflix](https://www.netflix.com/.well-known/assetlinks.json) |
| youtube | YouTube para TV | com.google.android.youtube.tv | [YouTube](https://www.youtube.com/.well-known/assetlinks.json) |
| spotify | Spotify para TV | com.spotify.tv.android | [Spotify](https://open.spotify.com/.well-known/assetlinks.json) |
| tvbro | TV Bro con Gecko ARMv7 | com.phlox.tvwebbrowser.gecko | [Versión 3.2.0](https://github.com/truefedex/tv-bro/releases/tag/v3.2.0) |
| prime | Prime Video | com.amazon.amazonvideo.livingroom | [Amazon](https://www.primevideo.com/.well-known/assetlinks.json) |
| hbo | HBO Max | com.wbd.stream | [HBO Max](https://play.max.com/.well-known/assetlinks.json) |
| pluto | Pluto TV | tv.pluto.android | [Pluto TV](https://pluto.tv/.well-known/assetlinks.json) |

El identificador alternativo com.netflix.mediaclient corresponde a la variante móvil. No instalar las dos en la misma carpeta. El verificador usa una lista cerrada de huellas conocidas. Ante otra firma hay que volver a verificar la procedencia, incluso si el paquete se llama igual. Una versión más nueva con otra clave puede ser rechazada por [Android](https://developer.android.com/studio/publish/app-signing). Google Play tampoco garantiza una actualización para un dispositivo incompatible.

Con Python 3.11+, aapt, apksigner, Java y e2fsprogs se puede generar la partición por separado. No se procesan automáticamente XAPK, archivos de procedencia desconocida ni instaladores de terceros.

```bash
python3 tools/tv_apps.py "$CARPETAS_DE_APK"
```

La salida contiene oem.ext4 y apps.json con los paquetes, códigos de versión y SHA-256 de la partición. Una firma válida y la API mínima son controles previos. También hay que comprobar dependencias, arranque, acceso y reproducción en cada servicio.

## Google Apps opcionales

El archivo de referencia [Open GApps TVStock para ARM, Android 9, 15 de febrero de 2022](https://sourceforge.net/projects/opengapps/files/arm/20220215/open_gapps-arm-9.0-tvstock-20220215.zip/download) incluye Google Play, Google Play Services, dos lanzadores y una versión propia de YouTube. La herramienta solo comprueba el archivo, su arquitectura, el nivel de API y el inventario. No ejecuta scripts del ZIP.

```bash
python3 tools/tvstock.py "$ZIP_TVSTOCK"
```

**No flashear ese ZIP en la imagen de laboratorio.** Requiere un entorno de recuperación compatible y modifica archivos del sistema. En esta edición, esos cambios invalidarían la verificación de system. También hay que resolver los conflictos de lanzadores y paquetes duplicados. [Open GApps](https://opengapps.org/) no concede licencias de Google. Instalarlo no confiere [certificación de Play Protect](https://support.google.com/googleplay/answer/7165974?hl=es).

## Periféricos de la R329Q_V8.1

En el [procedimiento de laboratorio](PRUEBA-SD.md) se pueden agregar dos parámetros al comando de ensamblado local.

```bash
python3 tools/ram_sd.py "$UBOOT" "$ZIMAGE" "$RAMDISK" "$DTB" "$IR" "$SYSTEM" \
  --apps "$CARPETAS_DE_APK" --radio "$CARPETA_RADIO"
```

La carpeta de radio contiene ssv6x5x.ko y ssv6x5x-sw.bin. La prueba acepta exclusivamente el par kernel y módulo comparado con Module.symvers y el firmware de referencia. Otra compilación requiere volver a comprobar las dependencias binarias antes de revisar las huellas. El módulo y el firmware se añaden localmente al ramdisk. La línea de arranque selecciona este controlador solo en esa variante. Se usa la configuración del cristal de 24 MHz, banda de 2,4 GHz y sin dirección MAC predefinida.

La prueba de HDMI solicita 1280 × 720 a 60 Hz. La salida de audio usa PCM estéreo de 16 bits a 48 kHz. El receptor PWM3 utiliza los perfiles de infrarrojos del DTB y el mapa 110b0030_pwm.kl. La tecla de ratón específica del fabricante no está implementada en Android estándar. Una prueba virtual de teclado no comprueba el receptor físico.

El sistema original tiene que respaldarse antes de ensayar con la placa. No se debe escribir esta imagen en el almacenamiento interno.
