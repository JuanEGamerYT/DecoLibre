# Aplicaciones y reproducción de video

[DecoLibre](../README.md) · Las pruebas con APK externos se hacen en copias locales. Abrir una app y reproducir contenido son comprobaciones distintas.

La compilación pública es AOSP ARMv7, API 28. No incorpora servicios de Google ni binarios privados. La variante local de pruebas puede montar una cuarta partición ext4 en /oem, en modo de solo lectura. Android examina /oem/app durante el arranque. No se usa priv-app ni se conceden permisos de firma a estas aplicaciones. El contenido de esta partición no está cubierto por dm-verity de system.

## Resultados de Aurora en el emulador

| Prueba | Resultado |
| --- | --- |
| Muestras locales sin protección | H.264, HEVC y VP9 mostraron color en SurfaceView y TextureView. |
| YouTube | Abrió el reproductor y pidió verificación de cuenta. La reproducción no quedó confirmada. |
| Netflix | Dos bloqueos al iniciar y error −100 en el tercer intento. La causa del código sigue en investigación. |
| HDR10 | Falló la decodificación de la muestra HEVC Main10. |

Estas pruebas usaron una copia de laboratorio con gráficos por software y aplicaciones externas. No describen el rendimiento de la GPU física.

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

<details>
<summary>Historial de pruebas y resultados técnicos</summary>

## Pruebas sin Google Play

Se ensayaron los instaladores sobre la base anterior de DecoLibre 9 en QEMU ARM, con cuatro núcleos Cortex-A7 virtuales, 1 GiB de RAM, gráficos por software, Ethernet virtual e Internet validado por Android. Se usó un iniciador de pruebas temporal en una copia de la partición de aplicaciones. No se incluye en la imagen. Se repitieron las tres últimas pruebas con más tiempo de espera.

| Aplicación | Versión | Última pantalla o fallo observado |
| --- | --- | --- |
| YouTube TV | 8.07.301 | Cierre por NullPointerException al crear MainActivity. La fila de recomendaciones de DecoLibre cargó por separado. |
| Netflix TV | 11.0.1, compilación 19770 | [Error de conexión -100](https://help.netflix.com/es/node/39901) con datos nuevos. |
| Spotify | 9.2.8.2972 | Pantalla de inicio de sesión. |
| Prime Video | 6.24.15 | Portadas y opción de identificación. |
| HBO Max | 22.2.0.77 | Preferencias de cookies. |
| Pluto TV | 17.0.7 | Indicador de carga. En la repetición dejó de responder y Android cerró HomeActivity. |
| TV Bro Gecko | 3.2.0 | Al abrir YouTube por URL aparecieron cuadros de carga sin videos. |

El registro señaló la ausencia de Play Store para varias aplicaciones. También hubo presión de memoria y cierres de procesos en segundo plano. El ensayo no permite atribuir un fallo a la certificación, aislar el efecto de los servicios de Google o predecir el rendimiento del hardware. No se usaron cuentas ni se verificó reproducción. Repetir en el equipo físico con permiso del titular, registrando por separado inicio, catálogo, reproducción sostenida, audio y navegación con el mando. No publicar datos de acceso, códigos de vinculación ni identificadores del equipo.

### Diagnóstico de la primera imagen con las siete apps

Al arrancar el disco completo con el ramdisk de laboratorio y el kernel virtual, el menú mostró las siete aplicaciones y respondió a las flechas. YouTube TV permitió entrar como invitado y buscar videos de NASA. El reproductor devolvió un error de formato al abrir «2026 Total Solar Eclipse». Spotify mostró la opción de iniciar sesión y Netflix volvió a mostrar -100.

Se repitió la prueba en una copia con una aplicación de diagnóstico. MediaCodecList devolvió cero tipos de decodificación, aunque estaban presentes las bibliotecas de software. Por ello el producto ahora incluye media_codecs.xml y las listas de audio y video de AOSP en /vendor/etc. La aplicación opcional Información del deco 1.1 consulta H.264, HEVC, VP9, AV1, AAC y Opus mediante las API públicas de Android. Solo muestra los formatos anunciados. Que un formato aparezca no garantiza reproducción fluida.

En Netflix TV 11.0.1, el estado interno -100 corresponde a DRM_FAILURE_CDM. El manejo de errores de Widevine puede emitirlo al intentar abrir una sesión de descifrado. En el ensayo, MediaDrm.isCryptoSchemeSupported devolvió false para Widevine y ClearKey. Al crear MediaDrm hubo una UnsupportedSchemeException y DrmHal informó que no encontraba proveedores. La biblioteca ClearKey en disco por sí sola no habilita el servicio. Se puede revisar el flujo en [DrmHal.cpp de Android 9](https://android.googlesource.com/platform/frameworks/av/+/android-9.0.0_r61/drm/libmediadrm/DrmHal.cpp). No se capturó la excepción interna exacta de Netflix. Esta prueba demuestra una dependencia ausente en el sistema de laboratorio.

La integración de Widevine requiere un proveedor compatible y aprovisionamiento legítimo para el dispositivo. La detección previa de L3 en Android 7 de fábrica no asegura que se pueda usar en Android 9. Instalar Play Store o cambiar de versión del cliente no proporciona el módulo. No incluir claves, datos de aprovisionamiento ni archivos privados del fabricante en el repositorio.

### Segunda compilación y reproducción

En la [compilación con los XML de códecs](https://github.com/JuanEGamerYT/DecoLibre/actions/runs/50344127059) se verificaron el arranque de Android, las siete aplicaciones visibles y la navegación por teclado en el disco local. Se observó un bloqueo del lanzador durante el inicio en frío de QEMU. Se recuperó al esperar y volver a Inicio. YouTube TV permitió buscar como invitado. Tanto «2026 Total Solar Eclipse» de NASA como «Me at the zoo» devolvieron un error de formato al intentar reproducirlos.

En una copia de prueba con una aplicación de diagnóstico, MediaCodecList anunció 16 tipos, entre ellos H.264, HEVC, VP9, AAC y Opus. MediaDrm siguió sin ofrecer Widevine. MediaExtractor y MediaCodec procesaron una muestra MP4 local de un segundo en memoria. El decodificador H.264 entregó los 12 cuadros a 320 × 180. El de AAC no entregó bloques en esa prueba. La detección de tipos, la decodificación en memoria y la presentación de video y audio por HDMI son comprobaciones distintas.

Con un segundo MP4 de tres segundos, H.264 Baseline a 320 × 180 y 12 fps, AAC estéreo a 48 kHz y sin lista de edición MP4, el sistema entregó 36 cuadros de video de 36 muestras y 142 bloques de audio de 142 muestras. Ambos decodificadores llegaron a fin de flujo. No se aisló la causa del resultado distinto del primer archivo. La reproducción de YouTube y la salida HDMI siguen sin validarse.

</details>
