# DecoLibre 0.3 Aurora · Laboratorio multimedia

Experimentos independientes para Android 9 ARM en R329Q_V8.1. La tarjeta Candy 0.2 sigue siendo el control. Ningún paso escribe en la placa.

## Medir antes de cambiar controladores

Desde la raíz del repositorio, con JDK, Android build-tools, plataforma 28, FFmpeg con x264, x265 y libvpx, ffprobe y zip disponibles en PATH, ejecutá lo siguiente.

```bash
export ANDROID_JAR="$ANDROID_HOME/platforms/android-28/android.jar"
bash media-lab/build.sh
```

El resultado es `local/MediaLab.apk`, firmado para pruebas. Si ya tenés ADB autorizado podés ejecutar lo siguiente en un equipo de laboratorio.

```bash
adb -s "$SERIAL" install -r local/MediaLab.apk
adb -s "$SERIAL" shell am start -W -n org.decolibre.medialab/.Probe
adb -s "$SERIAL" logcat -d -s DLMedia:I
```

La app muestra resultados en pantalla y no solicita permisos. Usa [MediaDrm](https://developer.android.com/reference/android/media/MediaDrm) para consultar ClearKey y Widevine y abrir una sesión temporal, sin leer identificadores ni solicitar licencias. Si Widevine abre una sesión, consulta si cada formato requiere un decodificador seguro. Una sesión abierta no demuestra reproducción comercial. No se incluye un proveedor Widevine ni datos del equipo.

En gráficos, comprueba un píxel en una superficie EGL fuera de pantalla e indica el renderizador. Para video prueba cada decodificador normal que anuncia el sistema con 12 fotogramas sintéticos a 1280×720 por formato. Usa [MediaCodec](https://developer.android.com/reference/android/media/MediaCodec) con tres salidas independientes.

- **RAM** cuenta los cuadros y convierte una muestra del primero desde YUV a RGB565 en la app. La imagen de referencia aparece abajo a la derecha. Se usa solo para los clips locales de prueba.
- **SurfaceView** intenta leer la capa de video con PixelCopy. El resultado 3 indica que la fuente todavía no tiene datos.
- **TextureView** espera la actualización de una textura nueva y comprueba sus píxeles. En ambas superficies se buscan regiones rojas y azules. Los avisos de presentación son orientativos.

Un resultado de 12/12 cuenta las salidas del decodificador. La prueba visual requiere además detectar el patrón. El resultado no acredita velocidad en tiempo real, salida HDMI, fidelidad visual, audio o reproducción protegida. Los decodificadores exclusivos para superficies pueden fallar en memoria.

## Video por software en Aurora

En Pie r61, [SoftwareRenderer](https://android.googlesource.com/platform/frameworks/av/+/android-9.0.0_r61/media/libstagefright/colorconversion/SoftwareRenderer.cpp) selecciona YV12 para YUV420 de 8 bits. El [gralloc de referencia](https://android.googlesource.com/platform/hardware/libhardware/+/android-9.0.0_r61/modules/gralloc/gralloc.cpp) rechaza ese formato. El flujo experimental media_lab activa `ro.decolibre.rgb565=true` para usar el ColorConverter de Pie con esos formatos. La conversión tiene coste de CPU y reduce la precisión del color. Se mantienen las ramas de 10 bits y HDR sin validar. Al cambiar de compositor o gralloc, volver a evaluar esta opción.

Para comparar imágenes, ejecutar el mismo APK en Candy y en Aurora. Comprobar las tres muestras y las dos superficies por separado. Si aparece la referencia pero fallan las superficies, revisar el registro de SoftwareRenderer y GraphicBufferAllocator. Verificar después un video público de YouTube y, por separado, reproducción autorizada en Netflix. Esta prueba local no interviene en DRM.

## Servicio DRM y diagnóstico de Mali

En el flujo Pie experimental, la entrada opcional `media_lab` selecciona el producto para SD con [Pantalla y HDMI](../aurora/README.md). Dejá `ram_only` desactivado. El proceso conserva SwiftShader y gralloc.default. Incluye el [servicio DRM de Pie](https://android.googlesource.com/platform/hardware/interfaces/+/android-9.0.0_r61/drm/1.0/default/) y su implementación de 32 bits. Verifica la presencia del servicio, su archivo init, la implementación y el plugin ClearKey. El producto sigue siendo experimental.

El parche de [HwcLoader](https://android.googlesource.com/platform/hardware/interfaces/+/android-9.0.0_r61/graphics/composer/2.1/utils/passthrough/include/composer-passthrough/2.1/HwcLoader.h) registra el retorno al buscar hwcomposer y, si corresponde, gralloc, al abrir el dispositivo o el framebuffer. También informa nombres de módulos, dimensiones del framebuffer, stride y formato cuando la apertura tiene éxito. Buscá DLMedia con la etiqueta ComposerHal. Si hwcomposer falta pero gralloc y framebuffer retornan 0, funcionó el camino alternativo. No reemplaces los tres componentes de golpe. Primero compará la base y una única modificación en una SD recuperable.

## Decodificación Rockchip

El [paquete de fuentes de Pie](../boards/r329q-v8.1/pie/README.md) selecciona MPP en rk322x. El siguiente paso prepara por separado el código de libmpp y libvpu de [Rockchip 1.0.11](https://github.com/rockchip-linux/mpp/tree/aa16300bc41e713432b3c97edfc334d7ae9a50ba) sin ejecutar scripts externos.

```bash
mkdir -p local
curl -fsSL https://codeload.github.com/rockchip-linux/mpp/tar.gz/aa16300bc41e713432b3c97edfc334d7ae9a50ba -o local/mpp.tar.gz
src=$(python3 tools/stage_mpp.py local/mpp.tar.gz)
bash media-lab/check-soc.sh "$src"
# Con el árbol de hardware extraído de la tarjeta
# bash media-lab/check-soc.sh "$src" /ruta/PIE.DTB
```

El detector de MPP busca de atrás hacia adelante en la tabla y toma rk3229 al ver las dos cadenas de la placa. La adaptación limita la corrección a la pareja exacta de Candy. Requiere confirmar el chip físico RK3228A antes de usar este perfil en otra caja. El ensayo en C solo compila la tabla y la función de selección. La tabla de RK3228 indica el bloque de video para AVC y HEVC. Se conserva VP9 por software mientras falten mediciones en la placa.

Pendiente compilar el conjunto MPP, OMX y libstagefrighthw contra Pie, revisar permisos y búferes, comprobar los dispositivos del kernel y validar fotogramas en la placa antes de anunciar capacidades en media_codecs.xml. El flujo media_lab todavía no integra esos módulos ni cambia la GPU predeterminada.
