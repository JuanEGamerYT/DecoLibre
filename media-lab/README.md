# Aurora V0.3 · Laboratorio multimedia

[Guías](../docs/README.md) · [Aplicaciones y reproducción](../docs/APPS-TV.md)

Experimentos independientes para Android 9 ARM en R329Q_V8.1. La tarjeta Candy V0.2 sigue siendo el control. Ningún paso escribe en la placa.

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

El [paquete de fuentes de Pie](../boards/r329q-v8.1/pie/README.md) selecciona MPP en rk322x. El siguiente paso prepara por separado el código de libmpp y libvpu de [Rockchip 1.1.0](https://github.com/rockchip-linux/mpp/tree/c08762ebfadeb4e986d2fed993bc7a54862d3ebe) sin ejecutar scripts externos.

```bash
mkdir -p local
curl -fsSL https://codeload.github.com/rockchip-linux/mpp/tar.gz/c08762ebfadeb4e986d2fed993bc7a54862d3ebe -o local/mpp.tar.gz
src=$(python3 tools/stage_mpp.py local/mpp.tar.gz)
bash media-lab/check-soc.sh "$src"
# Con el árbol de hardware extraído de la tarjeta
# bash media-lab/check-soc.sh "$src" /ruta/PIE.DTB
```

El detector de MPP busca de atrás hacia adelante en la tabla y toma rk3229 al ver las dos cadenas de la placa. La adaptación limita la corrección a la pareja exacta de Candy. Requiere confirmar el chip físico RK3228A antes de usar este perfil en otra caja. El ensayo en C solo compila la tabla y la función de selección. La tabla de RK3228 indica el bloque de video para AVC y HEVC. Se conserva VP9 por software mientras falten mediciones en la placa.

Pendiente compilar el conjunto MPP, OMX y libstagefrighthw contra Pie, revisar permisos y búferes, comprobar los dispositivos del kernel y validar fotogramas en la placa antes de anunciar capacidades en media_codecs.xml. El flujo media_lab todavía no integra esos módulos ni cambia la GPU predeterminada.

## Diagnóstico de Mali y HDR10

El ensamblado experimental agrega una consulta de solo lectura cuando el compositor no puede cargar gralloc o abrir el framebuffer. Busca en el registro las líneas DLMedia. El código de error 2 significa que falta la ruta y el 13 indica acceso denegado en ese proceso. El diagnóstico comprueba la versión de la interfaz Utgard del kernel frente a la referencia 900 de Rockchip 4.4, la apertura de ION y los tamaños de la pantalla. Una coincidencia con 900 no identifica la versión que requiere una biblioteca propietaria. No se cambian permisos ni se activa Mali automáticamente.

También se puede compilar la consulta independiente con un compilador ARM para Linux. Los permisos del proceso que la ejecuta pueden diferir de los del compositor.

```bash
arm-linux-gnueabihf-gcc -static -Os media-lab/mali_diag.c -o local/mali-diag
```

Para el APK se necesita Python 3 y x265 con Main 10. El generador valida con ffprobe una muestra sintética HEVC de 10 bits con PQ, BT.2020, información de pantalla de masterización y niveles de luz. MediaLab compara la entrada y el primer cuadro de salida en memoria, los perfiles publicados por cada decodificador y las capacidades de pantalla de Android. El bloque estático se comprueba por tamaño y tipo. Los datos de color pueden acompañar a una salida convertida a 8 bits. Para verificar HDR10 real falta medir la profundidad efectiva de la superficie y la señal del televisor.

En Pie r61, [HWC2OnFbAdapter](https://android.googlesource.com/platform/hardware/interfaces/+/android-9.0.0_r61/graphics/composer/2.1/utils/hwc2onfbadapter/HWC2OnFbAdapter.cpp) devuelve cero tipos HDR. Para ofrecer HDR10 se requiere una ruta de presentación que conserve la precisión y envíe los metadatos al conector. El perfil de referencia mantiene SDR.

Con el archivo de fuentes verificado y Android NDK en ANDROID_NDK_HOME, ejecutar `bash media-lab/build-mpp.sh local/mpp.tar.gz`. Se requiere CMake, Ninja y readelf. Las bibliotecas de prueba en `local/mpp-arm` se mantienen separadas de la ROM. La prueba del detector exige RKVDEC, HEVC y la capacidad de 10 bits en la tabla de MPP. No demuestra que el bloque del chip acepte una muestra concreta.

### Transmisor HDMI y Mali en los registros de la placa

Ejecutá `python3 tools/display_log.py /ruta/INFO-D.TXT` con el registro de un solo arranque. También admite un registro que incluya los mensajes DLMedia del compositor o de la utilidad nativa. Mantené el registro original en privado. El informe solo incluye revisiones, la respuesta del controlador a la consulta de API y números de error.

En la R329Q V8.1 de referencia, el diagnóstico D detectó el transmisor de 200a0000.hdmi en revisión 2.01a. La versión corresponde al núcleo del transmisor Synopsys y se expresa en hexadecimal. El código de Rockchip 4.4 en `drivers/gpu/drm/bridge/synopsys/dw-hdmi.c`, función `hdmi_config_hdr_infoframe`, omite el envío de metadatos para revisiones anteriores a 0x211a. El VOP rk322x declara salida de 10 bits, pero esta revisión del transmisor queda por debajo del mínimo. Mantener SDR en esa ruta.

- `blocked` indica que el controlador omite los metadatos HDR por la revisión detectada.
- `revision_only` indica que pasa ese control. Siguen pendientes la decodificación, la composición de 10 bits, los metadatos y la validación HDMI.
- `unknown` indica que falta una revisión inequívoca. Repetir con el registro completo del arranque.

Una lista Mali vacía indica que falta una respuesta legible. Aunque el controlador acepte la API 900, confirmar el renderizador con EGL y verificar la imagen en la placa. El emulador puede imprimir que se cargó el controlador sin tener una GPU Mali.

### Aplicaciones que dejan de responder

Para revisar un informe ANR de Android 9 y una traza de hilos obtenidos en el laboratorio, usá `python3 tools/app_stalls.py informe.txt.gz trace_01`. Conservá los archivos originales en privado. La herramienta admite texto o gzip y limita cada entrada a 4 MiB descomprimidos. Contrastá el PID y la hora de cada traza con el informe antes de asociarlos.

El resumen indica el tipo de espera, la CPU total y el consumo por proceso. En sistemas multinúcleo el valor de un proceso puede superar 100 %. Los campos ausentes quedan en null. Los indicadores de RenderProxy, SwiftShader y compilación corresponden al instante de captura. Para distinguir saturación gráfica de presión de memoria, contrastá esas muestras con los registros del kernel, las estadísticas de memoria y pruebas repetidas de la misma aplicación. Un error de servicio posterior al arranque requiere un diagnóstico separado.

### Aislar el fallo de ION en el gestor de búferes de fábrica

En la prueba de QEMU ARM con el kernel 4.4 y un nodo rockchip,ion con system-heap, el módulo original cargó y falló al abrir el framebuffer. El registro de SELinux informó un intento de escritura sobre ion_device. Pie abre /dev/ion en lectura. La adaptación privada cambia únicamente ion_open para este consumidor. Las demás funciones siguen en la biblioteca de la placa. La libion global de Android queda intacta.

Para reproducir el ensamblado local se necesitan las bibliotecas propias del modelo de referencia, libc.so de 32 bits del sistema Pie, un compilador Android ARMv7 API 28 y ld.lld en PATH. El script comprueba las dos entradas de la placa por SHA-256 y crea un directorio privado. No publiques ese directorio.

```bash
set -e
ruta=$(python3 tools/ion_lab.py /ruta/libion.so /ruta/gralloc.rk30board.so /ruta/pie/lib/libc.so)
python3 tools/audit_system.py /ruta/system.img --lib "$ruta"
```

En el ensayo se usó un compilador cruzado ARM con ABI softfp y el enlazador GNU. Se colocaron los tres módulos del directorio en vendor/lib conservando hw/ y las etiquetas same_process_hal_file, en una copia local de laboratorio con SwiftShader. Se conservó SELinux en enforcing. La comparación usó el mismo acceso de sistema y grupo graphics a /dev/ion. La ruta con apertura en lectura devolvió framebuffer rc=0 a 1280 × 720. Quedan pendientes la aceleración EGL física, el acceso a los búferes durante la reproducción y la compatibilidad de las operaciones específicas del fabricante. Mantener separado de la imagen predeterminada.
