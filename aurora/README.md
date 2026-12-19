# Aurora V0.3 · Pantalla y HDMI

[Crear la imagen para microSD](sd/README.md)

[Guías](../docs/README.md) · [Medición de rendimiento](../docs/RENDIMIENTO.md)

Prototipo para Android 9 ARM y R329Q_V8.1. El flujo experimental de Pie integra estos cambios al elegir `media_lab` con `ram_only` desactivado. Requiere un árbol limpio de android-9.0.0_r61. El preparador comprueba las huellas de los archivos de Ajustes y del servicio HDMI antes de editarlos. La tarjeta Candy queda como referencia.

## Ajustes → Pantalla y HDMI

Al entrar o pulsar **Volver a detectar**, el servicio consulta el conector HDMI activo y prueba cada modo progresivo con DRM/KMS TEST_ONLY. **Automática** elige el modo preferido entre los admitidos hasta 1080p. Si falta esa preferencia usa el de mayor área y prioriza la frecuencia a igual tamaño. Los modos superiores se ofrecen manualmente como experimentales. Se escala el framebuffer de Android a la salida elegida. Cambiar la señal a 1080p conserva el renderizado original de la interfaz.

**Conservar** mantiene el cambio hasta reiniciar. **Volver**, salir de Ajustes, perder el cliente o dejar pasar 15 segundos provoca un intento de restaurar el modo anterior. El servicio nativo controla el plazo y verifica la lectura del modo. Si el kernel se bloquea o el cable se desconecta, la recuperación puede fallar. El prototipo requiere un único HDMI activo, un plano primario y acceso exclusivo a KMS. No usar a la vez con un compositor que controle KMS.

## HDMI-CEC

El adaptador usa /dev/cec0 como dispositivo de reproducción y delega la navegación al servicio HDMI de Android. El encendido con selección de entrada y el apagado al suspender son independientes y opcionales. No incluye ARC. El mando del televisor requiere CEC habilitado también en el televisor. El receptor infrarrojo del deco se prueba por separado.

## Verificación

Ejecutar desde la raíz con un árbol AOSP Pie disponible.

```bash
python3 -m unittest discover -s tests
bash aurora/test.sh /ruta/a/android-9.0.0_r61
```

Las simulaciones sustituyen el adaptador CEC y el controlador de pantalla. Para aceptar una imagen hace falta arrancar desde una SD de prueba, registrar la salida inicial del televisor, probar primero el vencimiento de 15 segundos, confirmar otro modo y comprobar el reinicio. Verificar flechas, OK y Atrás desde el mando del televisor y probar encendido y suspensión solo con consentimiento. Repetir con otro televisor y con reconexión HDMI. Mantener disponible un teclado USB. Ver también el [laboratorio multimedia](../media-lab/README.md).

## Color y HDR

Al pulsar **Volver a detectar**, la sección **Color y HDR · Compatibilidad** muestra tres fuentes independientes.

- Las propiedades del controlador Rockchip indican los formatos RGB y YCbCr y las profundidades que detectó. Cada combinación depende de la resolución y la frecuencia.
- Los bloques CTA del EDID del televisor indican PQ, HLG, metadatos estáticos de tipo 1 y BT.2020. Solo se transmiten indicadores a Ajustes. Un EDID truncado o con suma incorrecta se muestra como «sin datos».
- Android informa qué formatos HDR ofrece a las aplicaciones a través de Display.HdrCapabilities.

La consulta conserva la configuración de color del kernel. Una capacidad anunciada no confirma la señal activa. Para validar HDR10 hay que probar una fuente HDR10 con un decodificador compatible, comprobar que la cadena gráfica conserve los datos y verificar en el televisor la entrada HDR. La ruta RGB565 de los clips SDR pierde precisión y queda fuera de esa prueba.

## Memoria en la placa de 1 GiB

En Ajustes → Memoria elegí 256 MiB (predeterminado), 512 MiB, 1 GiB, 2 GiB o Desactivada y reiniciá. La capacidad indica el tamaño lógico de intercambio. Los datos comprimidos usan parte de la RAM física. No hay intercambio en microSD ni eMMC. Para volver al perfil inicial, seleccioná 256 MiB y reiniciá.

El arranque lee la selección persistente una sola vez. Solo /dev/block/zram0 recibe la etiqueta swap_block_device prevista por Pie para init y mkswap. El registro del kernel debe indicar Adding 262140k, 524284k, 1048572k o 2097148k swap on /dev/block/zram0. Verificá también /proc/swaps cuando esté disponible. Un menú con el valor guardado por sí solo no confirma la activación.

El inicio prioriza los iconos y la navegación local. Tras presentar las apps espera 1,5 segundos antes de consultar la cuenta y las recomendaciones. La descarga de imágenes tiene prioridad de fondo. Al salir de inicio se descartan las tareas pendientes de recomendaciones. Los servicios esenciales de Android, audio, DRM, red y entrada conservan su orden. No se modifica el inicio de las aplicaciones de terceros.


Los perfiles de 1 y 2 GiB son experimentales. El kernel 4.4 virtual aceptó los cuatro tamaños con 1 GiB de RAM. Esa prueba comprueba la activación al arrancar. No mide la capacidad efectiva para datos poco compresibles ni la fluidez. Evitá elegir un tamaño en función del espacio en disco. Para medir resultados usá la misma carga de apps después de cada reinicio y registrá el intercambio utilizado, la presión de memoria y los tiempos de cuadro.

[Cómo medir memoria, CPU y fluidez en la placa](../docs/RENDIMIENTO.md)
