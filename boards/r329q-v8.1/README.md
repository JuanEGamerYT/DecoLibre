# R329Q_V8.1 · 2020.06.15

Objetivo físico de DecoLibre. La identificación combina inscripciones de una unidad KJ-SMART4KPLUS, propiedades ADB y el árbol de dispositivos del kernel en ejecución. El procesador está marcado RK3228A. El valor de compatibilidad RK3229 por sí solo no identifica el silicio. Los cuatro chips DDR3 de 2 Gb y los dos rangos de RAM del árbol (132 + 891 MiB) son coherentes con 1 GiB nominal. La eMMC es de 8 GB comerciales.

| Nodo observado | Función | Bus |
|---|---|---|
| rksdmmc@30000000 | Tarjeta SD, detección por GPIO | 4 bits |
| rksdmmc@30010000 | SDIO, WiFi SV6256P | 4 bits |
| rksdmmc@30020000 | eMMC, sistema y datos del Android de fábrica | 8 bits |
| pwm@110b0030 | Receptor infrarrojo, nueve tablas | PWM |

El nodo SD activo en Android no demuestra que el cargador de arranque inicie desde la tarjeta. La ruta Linux con tarjeta insertada y los enlaces by-name aún deben confirmarse.

## Qué falta para la imagen

1. Conseguir un paquete de soporte de placa con licencia de distribución, cargador compatible con la DDR3 y kernel con sus fuentes y configuración. Comprobar la revisión exacta. El acceso ADB normal no permite leer boot o eMMC en bruto. Conservar una vía probada de recuperación.
2. Verificar el arranque externo del fabricante y resolver la selección del ramdisk. En la unidad original el enlace fstab.rk30board selecciona bootmode.emmc. El [device.mk de referencia](https://github.com/D042888-2/android_device_rockchip_rk322x/blob/f33a129bfab6d9cc87184ee3bf032224801fa446/device.mk) copia las variantes emmc y unknown. Su [variante SD](https://github.com/D042888-2/android_device_rockchip_rk322x/blob/f33a129bfab6d9cc87184ee3bf032224801fa446/fstab.rk30board.bootmode.sd) usa ff500000, ajeno al árbol observado. No basta con renombrar ese archivo.
3. En un árbol Android para TV compatible integrar system/product.mk. Comprobar que los servicios de inicio, recovery, almacenamiento, actualizaciones y datos no escriban en eMMC. Probar con una tarjeta dedicada y verificar que al quitarla vuelve el sistema de fábrica. Descartar imágenes de actualización automática de la memoria interna.
4. Verificar HDMI, mando, suspensión, audio, Ethernet, WiFi y decodificación H.264, HEVC y VP9. Publicar imagen, licencias, fuentes necesarias, huella SHA-256 y resultados solo después de la prueba física.

El comando `python3 tools/check_sd.py ruta/a/fstab` sirve para revisar un diseño preliminar de cinco montajes por nombre. Solo compara rutas del árbol antiguo y el modo de lectura de system. No valida el contenido de la imagen, el arranque ni las escrituras de otros componentes.

## Componentes que hay que conservar o adaptar

- Audio, gráficos y CEC usan HAL rk30board. La GPU usa libGLES_mali. El video usa OMX y MPP. La presencia de las bibliotecas no garantiza que sirvan con otra versión de Android.
- El sistema actual carga ssv6x5x. El [controlador comunitario](https://github.com/paolosabatino/ssv6x5x) apunta a kernel 4.4 y requiere adaptación. El [proyecto MPP](https://github.com/rockchip-linux/mpp) incluye RK3228 y RK3229.
- [EducaBox](https://github.com/educabox/educabox/blob/main/boxes/mxqpro4k5g-cinza.md) documenta la misma combinación de placa y WiFi con Linux. No constituye una prueba de arranque de Android TV.
